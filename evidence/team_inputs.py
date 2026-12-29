"""The two inputs of PHercParis4 that some fits take from the team's spiral data set: its machine-traced fibers and its winding model.

fibers(out, low, high) writes out/fibers, one JSON file for every piece of a fiber in the slices low to high, the form that fit_spiral.py reads. The team keeps all
fibers in one SQLite file of 11 GB: curves in blocks of up to 257 points, and an R-tree over the blocks. We walk the R-tree to the blocks that touch the slices and
ask only for their pages, about 1 GB for our slices. The format is described at https://www.sqlite.org/fileformat2.html and https://www.sqlite.org/rtree.html; only
what is needed here is read.

winding_inference(out) copies the folder of that name to out/winding_inference, 0.2 GB."""

import http.client
import json
import pathlib
import shutil
import struct
import sys
import time
import xml.etree.ElementTree
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from volumes import TRIES, connection, fetch, hang_up  # noqa: E402

OPEN = "https://vesuvius-challenge-open-data.s3.amazonaws.com"
TEAMS = "PHercParis4/representations/spiral/20260411134726-spiral-dataset-20261019084150"
FINER = 4  # the fiber file counts in voxels of 2.4 um, we in voxels of 9.6 um
GAP = 16  # pages: two wanted pages this close are fetched in one piece
MOST = 512  # pages in one piece
AT_ONCE = 24  # pieces or files fetched side by side: the way to the server and back takes longer than the bytes
SPACE = 8  # voxels between the points that we write; the fit itself thins them to its pcl_fiber_min_point_spacing
SHORT = 80  # voxels: shorter pieces say nothing about turns


def ranges(url):
    """A function (start, length) -> those bytes of a file on a web server. A dropped connection is tried again."""
    parts = urlsplit(url)

    def read(start, length):
        for attempt in range(TRIES):
            try:
                line = connection(parts.netloc)
                line.request("GET", parts.path, headers={"Range": f"bytes={start}-{start + length - 1}"})
                answer = line.getresponse()
                if answer.status != 206:  # do not read: a server that ignores the range would send all 11 GB
                    raise OSError(f"{answer.status} {answer.reason}: {url}")
                data = answer.read()
                if len(data) != length:
                    raise OSError(f"{len(data)} of {length} bytes: {url}")
                return data
            except (OSError, http.client.HTTPException):
                hang_up(parts.netloc)
                if attempt == TRIES - 1:
                    raise
                time.sleep(2**attempt - 1)

    return read


class Pages:
    """Pages of an SQLite file, fetched in batches and kept while they are needed."""

    def __init__(self, read):
        self.read, self.kept, self.bytes = read, {}, 0
        self.pool = ThreadPoolExecutor(AT_ONCE)  # its threads live on, and their connections with them
        head = read(0, 100)
        self.size = struct.unpack(">H", head[16:18])[0]
        if head[:16] != b"SQLite format 3\0" or head[20] != 0 or not 512 <= self.size <= 32768:
            raise SystemExit("The fibers are not in an SQLite file as expected")

    def want(self, numbers):
        """Fetches the pages that are not here yet, neighbors in one piece."""
        pieces = []
        for number in sorted(set(numbers) - self.kept.keys()):
            if pieces and number - pieces[-1][1] <= GAP and number - pieces[-1][0] < MOST:
                pieces[-1][1] = number
            else:
                pieces.append([number, number])

        def one(piece):
            first, last = piece
            return first, self.read((first - 1) * self.size, (last - first + 1) * self.size)

        for first, data in self.pool.map(one, pieces):
            self.bytes += len(data)
            for k in range(len(data) // self.size):
                self.kept[first + k] = data[k * self.size : (k + 1) * self.size]

    def __getitem__(self, number):
        self.want([number])
        return self.kept[number]


def varint(data, at):
    """(value, place after it) of an SQLite integer of one to nine bytes."""
    value = 0
    for k in range(8):
        value = value << 7 | data[at + k] & 127
        if data[at + k] < 128:
            return value, at + k + 1
    return value << 8 | data[at + 8], at + 9


def cells(pages, number):
    """(page, is it an inner page, places of its cells, rightmost child of an inner page) of a page of a table."""
    page, at = pages[number], 100 if number == 1 else 0  # the first page starts with the head of the file
    kind, count = page[at], struct.unpack(">H", page[at + 3 : at + 5])[0]
    if kind not in (5, 13):
        raise SystemExit(f"Page {number} of the fiber file is of kind {kind}, not of a table")
    start = at + (12 if kind == 5 else 8)
    right = struct.unpack(">I", page[at + 8 : at + 12])[0] if kind == 5 else None
    return page, kind == 5, struct.unpack(f">{count}H", page[start : start + 2 * count]), right


def children(pages, number):
    """[(largest row number below, page)] of an inner page of a table; the last one has no largest number."""
    page, _, places, right = cells(pages, number)
    return [(varint(page, at + 4)[0], struct.unpack(">I", page[at : at + 4])[0]) for at in places] + [(None, right)]


def rows(pages, number):
    """{row number: (length of the record, the part of it on this page, first page of the rest or 0)} of a leaf."""
    page, _, places, _ = cells(pages, number)
    most, least, found = pages.size - 35, (pages.size - 12) * 32 // 255 - 23, {}
    for at in places:
        length, at = varint(page, at)
        key, at = varint(page, at)
        here = length
        if length > most:
            here = least + (length - least) % (pages.size - 4)
            here = here if here <= most else least
        rest = struct.unpack(">I", page[at + here : at + here + 4])[0] if here < length else 0
        found[key] = length, page[at : at + here], rest
    return found


def record(data):
    """The values of one row."""
    end, at = varint(data, 0)
    kinds = []
    while at < end:
        kind, at = varint(data, at)
        kinds.append(kind)
    values = []
    for kind in kinds:
        size = (0, 1, 2, 3, 4, 6, 8, 8, 0, 0)[kind] if kind < 10 else (kind - 12) // 2
        part, at = data[at : at + size], at + size
        if kind == 0:
            values.append(None)
        elif kind == 7:
            values.append(struct.unpack(">d", part)[0])
        elif kind in (8, 9):
            values.append(kind - 8)
        elif kind < 7:
            values.append(int.from_bytes(part, "big", signed=True))
        else:
            values.append(part.decode() if kind % 2 else part)
    return values


def lookup(pages, root, keys):
    """{key: values} of the wanted rows of a table, all levels of the tree in batches."""
    todo, leaves = {root: sorted(keys)}, {}
    while todo:
        pages.want(todo)
        following = {}
        for number, wanted in todo.items():
            if not cells(pages, number)[1]:
                leaves[number] = wanted
                continue
            k = 0
            for largest, child in children(pages, number):
                mine = []
                while k < len(wanted) and (largest is None or wanted[k] <= largest):
                    mine.append(wanted[k])
                    k += 1
                if mine:
                    following[child] = mine
        todo = following
    found = {}
    for number, wanted in leaves.items():
        here = rows(pages, number)
        found |= {key: here[key] for key in wanted if key in here}
    data = {key: bytearray(start) for key, (_, start, _) in found.items()}
    rest = {key: page for key, (_, _, page) in found.items() if page}
    while rest:  # what does not fit on a page goes on in a chain of others
        pages.want(rest.values())
        for key, number in list(rest.items()):
            page = pages[number]
            data[key] += page[4:]
            rest[key] = struct.unpack(">I", page[:4])[0]
            if not rest[key]:
                del rest[key]
    return {key: record(bytes(value[: found[key][0]])) for key, value in data.items()}


def tables(pages):
    """{name: first page} of all tables."""
    found, todo = {}, [1]  # the table of all tables starts on the first page
    while todo:
        number = todo.pop()
        if cells(pages, number)[1]:
            todo += [child for _, child in children(pages, number)]
            continue
        for values in lookup(pages, 1, rows(pages, number)).values():
            if values[0] == "table":
                found[values[1]] = values[3]
    return found


def touching(pages, root, low, high):
    """Row numbers of all boxes of the R-tree that reach into the box low to high (x, y, z)."""
    level, depth = [1], None
    while True:
        nodes = lookup(pages, root, level)
        following = []
        for key in level:
            data = nodes[key][1]
            if depth is None:  # only the root says how deep the tree is
                depth = struct.unpack(">H", data[:2])[0]
            count = struct.unpack(">H", data[2:4])[0]
            box = np.frombuffer(data, np.dtype([("id", ">i8"), ("box", ">f4", (3, 2))]), count, 4)
            meets = (box["box"][:, :, 0] <= high).all(1) & (box["box"][:, :, 1] >= low).all(1)
            following += box["id"][meets].tolist()
        if depth == 0:
            return following
        level, depth = following, depth - 1


def curves(read, low, high):
    """{fiber: (family, [stretches of points x y z])}: whole blocks that touch the box, joined where one follows the other."""
    pages = Pages(read)
    where = tables(pages)
    wanted = sorted(touching(pages, where["block_bounds_node"], np.array(low, float), np.array(high, float)))
    print(f"fibers: {len(wanted)} blocks of points reach into the slices, {round(pages.bytes / 1e6)} MB so far", flush=True)
    parts, start = {}, time.time()
    for first in range(0, len(wanted), 4000):
        pages.kept = {n: p for n, p in pages.kept.items() if n == 1 or p[0] in (2, 5)}  # inner pages are needed again
        for _, fiber, segment, points in lookup(pages, where["blocks"], wanted[first : first + 4000]).values():
            parts.setdefault(fiber, []).append((segment, np.frombuffer(points, "<f8").reshape(-1, 3)))
        print(f"fibers: {min(first + 4000, len(wanted))} blocks, {round(pages.bytes / 1e6)} MB after {round(time.time() - start)} s", flush=True)
    families = {key: values[2] for key, values in lookup(pages, where["fibers"], parts).items()}
    found = {}
    for fiber, blocks in parts.items():
        stretches, end = [], None
        for segment, points in sorted(blocks, key=lambda b: b[0]):
            if segment == end:
                stretches[-1].append(points[1:])  # the first point of a block is the last one of the block before
            else:
                stretches.append([points])
            end = segment + len(points) - 1
        found[fiber] = families[fiber], [np.concatenate(s) for s in stretches]
    return found


def inside(found, low, high):
    """(family, points z y x in our voxels) of every run of two or more points in the slices low to high, by fiber and along it."""
    for _, (family, stretches) in sorted(found.items()):
        for stretch in stretches:
            line = stretch[:, ::-1] / FINER
            here = (line[:, 0] >= low) & (line[:, 0] < high)
            cuts = np.flatnonzero(np.diff(np.r_[0, here.astype(int), 0]))
            for a, b in zip(cuts[::2], cuts[1::2]):
                if b - a > 1:
                    yield family, line[a:b].astype(np.float32).astype(float)  # our fits got the points in single precision


def fibers(out, low, high, read=None):
    """One JSON file per piece of SHORT voxels or more in out/fibers, in the oldest form that VC3D wrote: x y z in voxels of 2.4 um, marks at both ends and a line between
    them. A folder that is there is complete. read: see ranges; by default from the team's file."""
    folder, half = out / "fibers", out / "fibers.half"
    if folder.exists():
        return
    far = 1e9
    found = curves(read or ranges(f"{OPEN}/{TEAMS}/fibers.afv"), (-far, -far, low * FINER), (far, far, high * FINER))
    if half.exists():
        shutil.rmtree(half)
    half.mkdir(parents=True)
    count = 0
    for k, (family, points) in enumerate(inside(found, low, high)):  # short pieces keep their numbers
        way = np.r_[0, np.linalg.norm(np.diff(points, axis=0), axis=1).cumsum()]
        if way[-1] < SHORT:
            continue
        at = np.linspace(0, way[-1], int(way[-1] // SPACE) + 1)
        line = np.column_stack([np.interp(at, way, points[:, axis]) for axis in (2, 1, 0)]) * FINER
        (half / f"{k:06}.json").write_text(json.dumps({
            "type": "vc3d_fiber", "version": 1, "control_points": line[[0, -1]].round(3).tolist(), "line_points": line.round(3).tolist(),
            "hv_classification": {"automatic_tag": family, "automatic_certainty": 1.0, "manual_tag": ""}}))
        count += 1
    half.rename(folder)
    print(f"fibers: {count} pieces written", flush=True)


def winding_inference(out):
    """The team's winding model in out/winding_inference. Files that are there already are not fetched again."""
    prefix = f"{TEAMS}/winding_inference/"
    listing = xml.etree.ElementTree.fromstring(fetch(f"{OPEN}/?list-type=2&prefix={prefix}"))
    space = {"s3": "http://s3.amazonaws.com/doc/2006-03-01/"}
    if listing.findtext("s3:IsTruncated", namespaces=space) != "false":
        raise SystemExit(f"The listing of {prefix} is not complete")
    names = [key.text.removeprefix(prefix) for key in listing.iterfind("s3:Contents/s3:Key", space)]
    names = [name for name in names if not name.startswith("filter_audit/")]  # a record of what the team filtered out; the fitter does not read it

    def one(name):
        file = out / "winding_inference" / name
        if file.exists():
            return
        data = fetch(f"{OPEN}/{prefix}{name}")
        if data is None:
            raise SystemExit(f"There is no file at {OPEN}/{prefix}{name}")
        file.parent.mkdir(parents=True, exist_ok=True)
        half = file.with_name(f"{file.name}.half")
        half.write_bytes(data)
        half.rename(file)

    with ThreadPoolExecutor(AT_ONCE) as pool:
        list(pool.map(one, names))
    print(f"winding_inference: {len(names)} files", flush=True)
