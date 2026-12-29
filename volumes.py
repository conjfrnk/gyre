"""Reads boxes of a scan or a prediction, from a local folder or a public HTTPS address.

Volume(path, level) opens one level of an OME-Zarr (version 2) with 8-bit voxels. volume.box(corner)
returns a cube without loading anything else. With keep, a folder, every block that was read stays
there and is not fetched again. center_line(path) reads an umbilicus JSON."""

import http.client
import json
import os
import pathlib
import ssl
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit

import numcodecs
import numpy as np

TRIES = 7
OPENING = 4  # seconds to wait for a new connection; on a busy line some never come about
ANSWERING = 60  # seconds to wait for an answer
LINES = 6  # blocks of a cube that are fetched side by side
COMPRESSORS = ("blosc", "zstd", "zlib", "gzip", "lz4", "bz2", "lzma")
SECURE = ssl.create_default_context()
OWN = threading.local()  # every thread keeps its connections open


def connection(host):
    """This thread's open connection to a host."""
    lines = OWN.__dict__.setdefault("lines", {})
    if host not in lines:
        line = http.client.HTTPSConnection(host, timeout=OPENING, context=SECURE)
        line.connect()
        line.sock.settimeout(ANSWERING)
        lines[host] = line
    return lines[host]


def hang_up(host):
    """Closes this thread's connection to a host, if there is one."""
    line = OWN.__dict__.setdefault("lines", {}).pop(host, None)
    if line is not None:
        line.close()


def fetch(url):
    """The bytes at an address, or None if there is nothing. A dropped connection is tried again."""
    parts = urlsplit(url)
    target = parts.path or "/"
    if parts.query:
        target += "?" + parts.query
    for attempt in range(TRIES):
        try:
            line = connection(parts.netloc)
            line.request("GET", target)
            answer = line.getresponse()
            data = answer.read()
            if answer.status == 404:
                return None
            if answer.status == 200:
                return data
            raise OSError(f"{answer.status} {answer.reason}: {url}")
        except (OSError, http.client.HTTPException):
            hang_up(parts.netloc)
            if attempt == TRIES - 1:
                raise
            time.sleep(2**attempt - 1)  # at once the first time: quiet connections get closed


def read(path):
    """The bytes of a file or an address, or None if it does not exist."""
    if str(path).startswith("https://"):
        return fetch(str(path))
    file = pathlib.Path(path)
    return file.read_bytes() if file.is_file() else None


def child(path, name):
    """Append a store name before any query in an HTTPS address."""
    path = str(path)
    if path.startswith("https://"):
        parts = urlsplit(path)
        return parts._replace(path=f"{parts.path.rstrip('/')}/{name}").geturl()
    return f"{path.rstrip('/')}/{name}"


class Volume:
    """One level of an OME-Zarr."""

    def __init__(self, path, level, keep=None, window=None):
        """Open the array only if its layout and compression are supported. window: first and last
        y, first and last x (not included) of the blocks to read; all others count as empty."""
        self.path, self.keep, self.window = child(path, level), keep, window
        found = read(child(self.path, ".zarray"))
        if found is None:
            raise SystemExit(f"There is no Zarr array (version 2) at {self.path}")
        about = json.loads(found)
        if about.get("filters") or len(about["shape"]) != 3:
            raise SystemExit(f"{self.path} must have three axes (z, y, x) and no filters")
        self.about = about
        self.grid = grid(path, level)
        if np.dtype(about["dtype"]) != np.uint8 or about.get("order", "C") != "C":
            raise SystemExit(f"{self.path} must hold 8-bit voxels in C order")
        self.shape = tuple(about["shape"])
        self.chunks = np.array(about["chunks"])
        self.mark = about.get("dimension_separator", ".")
        if self.mark not in (".", "/"):
            raise SystemExit(f"Invalid dimension_separator at {self.path}: {self.mark!r}")
        packed = about.get("compressor")
        if packed is not None:
            name = packed.get("id") if isinstance(packed, dict) else None
            if name not in COMPRESSORS:
                raise SystemExit(f"Unsupported compressor {name!r} at {self.path}")
        self.codec = numcodecs.get_codec(packed) if packed else None
        self.empty = about.get("fill_value") or 0
        self.lines = None

    def __getstate__(self):
        """What another process gets: everything but the threads."""
        return self.__dict__ | {"lines": None}

    def decoded(self, data):
        """The bytes of a block as an array. Fails if some are missing."""
        values = np.frombuffer(self.codec.decode(data) if self.codec else data, np.uint8)
        return values.reshape(self.chunks)

    def stored(self, name):
        """A block as an array, or None if the store has none. A kept block without any bytes is one
        that the store does not have."""
        file = self.keep / name if self.keep is not None else None
        if file is not None and file.exists():
            data = file.read_bytes()
            return self.decoded(data) if data else None
        source = child(self.path, name)
        data = read(source)
        if data == b"":
            raise SystemExit(f"Chunk {source} has zero bytes")
        block = None if data is None else self.decoded(data)  # before it is kept
        if file is not None:
            file.parent.mkdir(parents=True, exist_ok=True)
            half = file.with_name(f"{file.name}.{os.getpid()}-{threading.get_ident()}")
            half.write_bytes(b"" if data is None else data)
            half.replace(file)  # another process may have been faster, with the same bytes
        return block

    def block(self, number):
        """One block as an array, or None if the store left it out because it is empty."""
        if self.window is not None:
            y, x = np.array(number[1:]) * self.chunks[1:]
            top, bottom, left, right = self.window
            if not (top <= y < bottom and left <= x < right):
                return None
        return self.stored(self.mark.join(map(str, number)))

    def slices(self, heights, around=0):
        """{z: whole slice}, for several heights in one pass: every block is read once. A slice is
        the sum of itself and so many slices above and below, as far as the volume has them."""
        kind = np.uint16 if around else np.uint8
        found = {z: np.zeros(self.shape[1:], kind) for z in heights}
        depth, *sides = self.chunks
        rows = {}
        for z in found:
            first, last = max(z - around, 0), min(z + around + 1, self.shape[0])
            for row in range(first // depth, (last - 1) // depth + 1):
                cut = slice(max(first - row * depth, 0), last - row * depth)
                rows.setdefault(row, []).append((z, cut))
        counts = [-(-width // side) for width, side in zip(self.shape[1:], sides)]
        numbers = [(row, *place) for row in rows for place in np.ndindex(*counts)]
        if self.lines is None:
            self.lines = ThreadPoolExecutor(LINES)

        def copy(number):
            """Every thread copies its own part."""
            values = self.block(number)
            if values is None and not self.empty:
                return
            here = tuple(slice(k * side, (k + 1) * side) for k, side in zip(number[1:], sides))
            for z, cut in rows[number[0]]:
                part = found[z][here]
                if values is None:
                    part += kind(self.empty * len(range(depth)[cut]))
                else:
                    part += values[cut, : part.shape[0], : part.shape[1]].sum(0, dtype=kind)

        for layer in rows:  # one after the other, so that no two threads add to the same part
            for _ in self.lines.map(copy, [number for number in numbers if number[0] == layer]):
                pass  # map passes errors on only to someone who asks for the results
        return found

    def box(self, corner, size):
        """Voxels from a corner on; size is one number or three. Outside the volume they are 0."""
        corner = np.array(corner)
        size = np.broadcast_to(size, 3)
        whole = np.full(size, self.empty, np.uint8)
        last = np.minimum(corner + size, self.shape) - 1
        first = np.maximum(corner, 0)
        if (last < first).any():
            return np.zeros(size, np.uint8)
        counts = last // self.chunks - first // self.chunks + 1
        numbers = [first // self.chunks + step for step in np.ndindex(*counts)]
        if self.lines is None:
            self.lines = ThreadPoolExecutor(LINES)

        def copy(number):
            """Every thread copies its own part, so that no more than LINES blocks are in memory."""
            values = self.block(number)
            if values is not None:
                start = number * self.chunks - corner
                low = np.maximum(start, 0)
                high = np.minimum(start + self.chunks, size)
                here = tuple(map(slice, low, high))
                whole[here] = values[tuple(map(slice, low - start, high - start))]

        for _ in self.lines.map(copy, numbers):
            pass  # map passes errors on only to someone who asks for the results
        for axis in range(3):  # blocks at the end of a store reach beyond the volume
            beyond = np.arange(size[axis]) + corner[axis]
            outside = (beyond < 0) | (beyond >= self.shape[axis])
            whole[(slice(None),) * axis + (outside,)] = 0
        return whole


def grid(path, level):
    """What the OME metadata say about a level: units of the axes, width of a voxel and place of the
    first one. None if they say nothing."""
    about = json.loads(read(child(path, ".zattrs")) or b"{}")
    for scales in about.get("multiscales", []):
        axes = scales.get("axes", [])
        axes = [axis if isinstance(axis, dict) else {"name": axis} for axis in axes]
        if axes and [axis["name"] for axis in axes] != ["z", "y", "x"]:
            raise SystemExit(f"The axes of {path} must be z, y, x")
        for stored in scales["datasets"]:
            steps = stored.get("coordinateTransformations", [])
            if stored["path"] != str(level) or not steps:
                continue
            width, start = None, np.zeros(3)
            for step in steps + scales.get("coordinateTransformations", []):
                if step["type"] == "scale":
                    if width is None:
                        width = np.ones(3)
                    width, start = width * step["scale"], start * step["scale"]
                elif step["type"] == "translation":
                    start = start + step["translation"]
            sizes = width.tolist() if width is not None else None
            return [axis.get("unit") for axis in axes], sizes, start.tolist()
    return None


def check_pair(scan, surface, same_level=True):
    """Stops unless the scan and the prediction have the same voxels, as far as they say. Scales
    count from the first level of a store, so between other levels they say nothing."""
    if scan.shape != surface.shape:
        raise SystemExit(f"{scan.path} has {scan.shape} voxels, {surface.path} {surface.shape}")
    if same_level and scan.grid != surface.grid:
        print(f"Warning: the metadata of {scan.path} and {surface.path} give different scales or "
              "origins. The numbers are only right if both have the same voxels.", flush=True)


def center_line(path):
    """The center of the scroll as rows z, y, x in increasing z, from an umbilicus JSON."""
    found = read(path)
    if found is None:
        raise SystemExit(f"There is no file at {path}")
    try:
        points = json.loads(found)["control_points"]
        line = np.array(sorted(tuple(float(p[k]) for k in "zyx") for p in points))
    except (KeyError, TypeError, ValueError) as error:
        raise SystemExit(f"{path} must hold control_points with numbers x, y and z") from error
    if len(line) < 2 or not np.isfinite(line).all() or (np.diff(line[:, 0]) <= 0).any():
        raise SystemExit(f"{path} must hold two or more finite points at different heights")
    return line
