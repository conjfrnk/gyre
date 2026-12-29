"""One smooth map for a whole cube: a layer number for every place, so all sheets are found together.

Seen along the mean normal of its sheets, a cube is a bundle of columns. Every column crosses the
same stack of layers, only shifted, squeezed or stretched a little against its neighbors. The map
stores the height at which each column crosses each level. Heights rise from level to level in
every column, so levels can never cross.

  1. straighten   First the slope of the layers, from the gradients of the raw CT and of the surface
                  prediction, turns steep sheets roughly flat. Then neighboring columns vote: by how
                  much must this one slide, at this depth, to look like that one? Several layers are
                  compared at once, in the CT and in the prediction. One robust least-squares fit
                  turns all votes into a smooth correction of the map. Two rounds of each make the
                  stack flat.
  2. pick_layers  In the flat stack, the evidence for a written face is averaged over whole levels.
                  Dynamic programming picks the levels that are faces, all at once, with a price for
                  an unusual spacing. This is the whole-number step: layer 7 is layer 7 in every
                  column.
  3. settle       Each layer moves to the evidence near it, by up to a few voxels. Its neighbors
                  along the sheet and in the stack hold it where there is no evidence.

sheets() runs all three for the lab (autolab/method.py, finder "map") and gives the layers as
height maps. It works on the CPU, in about 5 seconds a cube, and reads no file. How it was built
and measured: experiments/2026-12-22_18_sheet-map/field."""

import collections

import numpy as np
import torch
import torch.nn.functional as F
from scipy.ndimage import gaussian_filter

CENTER = 127.5  # of a cube with 256 voxels a side
COLUMNS = 48  # columns along each side of the plane; 384 voxels hold a tilted cube
CELL = 8  # voxels between columns
RAYS = 2  # rays per column and direction, so rays are 4 voxels apart
SIDE = COLUMNS * RAYS  # rays along each side of the plane: the grid of the finished layers
RAY_STEP = CELL / RAYS
BIN = 4  # voxels per bin of depth, the grid on which the map is corrected
BINS = 108  # 432 voxels: the diagonal of the cube
THREADS = 2  # always, whatever the caller uses: sums over many numbers round differently with another
# count, now and then by enough to move a layer by a third of a voxel. So a stored sheet stays equal
# to a fresh one

Frame = collections.namedtuple("Frame", "into up across")
Frame.__doc__ = "Unit vectors (z, y, x): into the papyrus, along the sheet nearest to +z, across."

Field = collections.namedtuple("Field", "frame height support")
Field.__doc__ = """The finished map. height: (SIDE, SIDE, layers), voxels along `into` from the
center of the cube. support: same shape, 0 to 1, how much evidence for a face lies on the layer
around this place. A Field without layers says that there is no map."""

Vote = collections.namedtuple("Vote", "axis gap lag weight")
Vote.__doc__ = """Column x + gap along `axis` should slide by `lag` voxels more than column x.
axis None: the column itself should slide by `lag`."""

DEFAULT = dict(
    ct_weight=0.5,  # of the raw CT beside the surface prediction (1) when columns are compared
    climbs=2,  # rounds of `straighten` with the slope of the layers, before columns are compared
    reaches=(6, 4),  # farthest slide that columns try in each round of comparing, voxels
    windows=(12, 12),  # depth over which columns are compared in each round (spread), voxels
    usual=14.0,  # first guess of the spacing of layers, voxels; then measured in the cube
    price=0.10,  # of a spacing e times the usual one, in units of the evidence of a clear face
    step_weight=0.25,  # of the CT's step from gap to papyrus beside the prediction (1), as evidence
    pulls=(3, 2),  # farthest move of a layer to its evidence in each round of `settle`, voxels
    least_gap=5.0,  # layers never come closer than this, voxels
    least_support=0.0,  # places of a layer with less support than this are not read
)


# ---------------------------------------------------------------- small helpers on tensors


def tensor(array):
    """A float32 tensor with its own memory."""
    return torch.from_numpy(np.array(array, dtype=np.float32))


def blur(x, sigma, axis):
    """Gaussian mean along one axis; places beyond the ends count as 0."""
    reach = int(np.ceil(2.5 * sigma))
    offsets = torch.arange(-reach, reach + 1, dtype=torch.float32)
    kernel = torch.exp(-0.5 * (offsets / sigma) ** 2)
    kernel = kernel / kernel.sum()
    moved = x.movedim(axis, -1)
    flat = moved.reshape(-1, 1, moved.shape[-1])
    done = F.conv1d(F.pad(flat, (reach, reach)), kernel[None, None])
    return done.reshape(moved.shape).movedim(-1, axis)


def bins(x):
    """Means over the levels of each bin, along the last axis."""
    return x.reshape(*x.shape[:-1], BINS, -1).mean(-1)


def slide(x, steps):
    """x(place + steps) along the last axis, 0 beyond the ends. steps may be a fraction."""
    whole = int(np.floor(steps))
    share = steps - whole
    if share > 0:
        return (1 - share) * slide(x, whole) + share * slide(x, whole + 1)
    out = torch.zeros_like(x)
    kept = x.shape[-1] - abs(whole)
    out.narrow(-1, max(-whole, 0), kept).copy_(x.narrow(-1, max(whole, 0), kept))
    return out


def sample(volumes, points):
    """Volumes (channel, z, y, x) between their voxels, at points (..., 3) in voxels; 0 outside."""
    shape = points.shape[:-1]
    grid = (points / CENTER - 1).flip(-1).reshape(1, 1, -1, shape[-1], 3)
    looked_up = F.grid_sample(volumes[None], grid, align_corners=True, padding_mode="zeros")
    return looked_up[0].reshape(volumes.shape[0], *shape)


# ---------------------------------------------------------------- the stack seen through the map


def bin_centers():
    """Level at the center of every bin, in voxels; level 0 lies at the center of the cube."""
    return (np.arange(BINS) - BINS / 2 + 0.5) * BIN


def ray_positions():
    """Distance of every ray from the center, in voxels, along `up` or `across`."""
    return (np.arange(SIDE) - SIDE / 2 + 0.5) * RAY_STEP


def on_rays(height):
    """A map on columns (COLUMNS, COLUMNS, k) as a map on rays (SIDE, SIDE, k), linear between."""
    stacked = height.permute(2, 0, 1)[None]
    wide = F.interpolate(stacked, size=(SIDE, SIDE), mode="bilinear", align_corners=False)
    return wide[0].permute(1, 2, 0)


def on_levels(height, per_bin):
    """A map on bins (..., BINS) at `per_bin` levels in every bin, linear, also beyond the ends."""
    place = (torch.arange(BINS * per_bin, dtype=torch.float32) + 0.5) / per_bin - 0.5
    below = place.floor().clamp(0, BINS - 2).long()
    share = place - below
    return height[..., below] * (1 - share) + height[..., below + 1] * share


def points_at(frame, height):
    """Points (SIDE, SIDE, k, 3) in voxels where the rays reach these heights (SIDE, SIDE, k)."""
    along = tensor(ray_positions())
    into, up, across = (tensor(axis) for axis in frame)
    base = CENTER + along[:, None, None] * up + along[None, :, None] * across
    return base[:, :, None] + height[..., None] * into


def in_cube(points):
    """1 where a point lies in the cube, else 0."""
    return ((points >= 0) & (points <= 2 * CENTER)).all(-1).float()


def column_means(values):
    """Means over the rays around every column, which cover about 16 voxels:
    (channel, SIDE, SIDE, k) -> (channel, COLUMNS, COLUMNS, k)."""
    offsets = torch.arange(-5.5, 6.0)
    kernel = torch.exp(-0.5 * (offsets / 1.7) ** 2)
    kernel = kernel / kernel.sum()
    channels, _, _, depth = values.shape
    x = values.permute(0, 3, 1, 2).reshape(channels * depth, 1, SIDE, SIDE)
    x = F.conv2d(F.pad(x, (5, 5, 0, 0)), kernel[None, None, None], stride=(1, RAYS))
    x = F.conv2d(F.pad(x, (0, 0, 5, 5)), kernel[None, None, :, None], stride=(RAYS, 1))
    return x.reshape(channels, depth, COLUMNS, COLUMNS).permute(0, 2, 3, 1)


def seen_by_rays(volumes, frame, height, per_bin):
    """The volumes seen through the map, on every ray and level, 0 outside the cube:
    (channel, SIDE, SIDE, BINS * per_bin), and 1 where the level lies in the cube."""
    points = points_at(frame, on_levels(on_rays(height), per_bin))
    known = in_cube(points)
    return sample(volumes, points) * known, known


def flat_stack(volumes, frame, height, per_bin):
    """The volumes seen through the map: means around every column on every level,
    (channel, COLUMNS, COLUMNS, BINS * per_bin), and 1 where these are known."""
    values, known = seen_by_rays(volumes, frame, height, per_bin)
    means = column_means(torch.cat([values, known[None]]))
    share = means[-1]
    return means[:-1] / share.clamp(min=1e-3), (share > 0.5).float()


# ---------------------------------------------------------------- votes


def contrast(stack, known):
    """The stack without its slow changes along the depth, each channel with a mean square of 1."""
    width = 18 * stack.shape[-1] / (BINS * BIN)  # 18 voxels: a little more than one layer
    share = blur(known, width, -1).clamp(min=1e-3)
    sharp = (stack - blur(stack * known, width, -1) / share) * known
    size = torch.sqrt((sharp**2).mean((1, 2, 3), keepdim=True))
    return sharp / size.clamp(min=1e-6)


def likeness(first, second, lags, window, mix):
    """Correlation of `first` with `second` slid by every lag (voxels), in a window of depth around
    every bin: (..., BINS, lags). mix: weights of the channels."""
    share = tensor(mix)[:, None, None, None] / sum(mix)
    per_voxel = first.shape[-1] / (BINS * BIN)
    power_first = blur(bins(first**2), window / BIN, -1)
    power_second = blur(bins(second**2), window / BIN, -1)
    curves = []
    for lag in lags:
        both = blur(bins(first * slide(second, lag * per_voxel)), window / BIN, -1)
        power = power_first * slide(power_second, lag / BIN)
        curves.append((share * both / torch.sqrt(power).clamp(min=1e-3)).sum(0))
    return torch.stack(curves, -1)


def best_lag(curves, lags):
    """Lag (voxels) with the highest value on every curve, to a fraction of a step, and its weight
    as a vote. The weight is high if the value is near 1 and no lag 3 or more voxels away does
    nearly as well: a stack of layers looks like itself after a slide by one whole layer."""
    top = curves.argmax(-1)
    inner = top.clamp(1, len(lags) - 2)
    before, at, after = (
        curves.gather(-1, (inner + step)[..., None])[..., 0] for step in (-1, 0, 1)
    )
    bend = (before - 2 * at + after).clamp(max=-1e-6)
    shift = (0.5 * (before - after) / bend).clamp(-0.5, 0.5)
    lag = tensor(lags)[inner] + shift * float(lags[1] - lags[0])
    far = (tensor(lags) - lag[..., None]).abs() >= 3
    rival = torch.where(far, curves, torch.tensor(-1.0)).amax(-1)
    clear = ((at - rival) / 0.2).clamp(0.05, 1)
    return lag, at.clamp(0, 1) ** 2 * clear * (top == inner)


def slopes(volumes, frame, height, mix):
    """How steeply the layers still climb in the stack seen through the map: voxels up per voxel
    along `up` and `across`, (2, COLUMNS, COLUMNS, BINS), and how clear that is, 0 to 1.
    From the main direction of all gradients around a place (the structure tensor)."""
    values, known = seen_by_rays(volumes, frame, height, per_bin=2)
    inner = known[1:-1, 1:-1, 1:-1]
    along = values[:, 2:, 1:-1, 1:-1] - values[:, :-2, 1:-1, 1:-1]
    aside = values[:, 1:-1, 2:, 1:-1] - values[:, 1:-1, :-2, 1:-1]
    upward = (values[:, 1:-1, 1:-1, 2:] - values[:, 1:-1, 1:-1, :-2]) * RAY_STEP / (BIN / 2)
    for step in (known[2:, 1:-1, 1:-1], known[:-2, 1:-1, 1:-1], known[1:-1, 2:, 1:-1]):
        inner = inner * step
    inner = inner * known[1:-1, :-2, 1:-1] * known[1:-1, 1:-1, 2:] * known[1:-1, 1:-1, :-2]
    size = (along**2 + aside**2 + upward**2).mul(inner).mean((1, 2, 3)).clamp(min=1e-6)
    weight = tensor(mix)[:, None, None, None] / size[:, None, None, None] * inner
    pairs = [(along, along), (along, aside), (along, upward)]
    pairs += [(aside, aside), (aside, upward), (upward, upward)]
    products = torch.stack([(weight * a * b).sum(0) for a, b in pairs])
    means = blur(bins(column_means(F.pad(products, (1, 1, 1, 1, 1, 1)))), 1.5, -1)
    tensors = means[torch.tensor([[0, 1, 2], [1, 3, 4], [2, 4, 5]])].permute(2, 3, 4, 0, 1)
    main = torch.tensor([0.0, 0.0, 1.0]).expand(*tensors.shape[:3], 3)[..., None]
    for _ in range(12):  # power iteration: turns towards the main axis
        main = tensors @ main
        main = main / main.norm(dim=-2, keepdim=True).clamp(min=1e-12)
    power = (main * (tensors @ main)).sum((-1, -2))
    share = power / tensors.diagonal(dim1=-2, dim2=-1).sum(-1).clamp(min=1e-12)
    main = main[..., 0]
    upright = main[..., 2:].abs()
    climb = -main[..., :2] * torch.where(main[..., 2:] < 0, -1.0, 1.0) / upright.clamp(min=0.3)
    clear = (1.5 * share - 0.5).clamp(0, 1) ** 2 * (upright[..., 0] > 0.3)
    return climb.movedim(-1, 0), clear


def slope_votes(volumes, frame, height, mix):
    """What every column asks of the next one, 8 voxels away, if layers go on as they climb."""
    climb, clear = slopes(volumes, frame, height, mix)
    votes = []
    for axis in (0, 1):
        first, second = (climb[axis].narrow(axis, k, COLUMNS - 1) for k in (0, 1))
        weight = clear.narrow(axis, 0, COLUMNS - 1) * clear.narrow(axis, 1, COLUMNS - 1)
        votes.append(Vote(axis, 1, (first + second) / 2 * CELL, weight.sqrt()))
    return votes


def neighbor_votes(stack, known, reach, window, mix, gaps):
    """What every column asks of the ones `gaps` columns away, along both directions."""
    sharp = contrast(stack, known)
    seen = bins(known)
    lags = np.arange(-reach, reach + 1, BINS * BIN // stack.shape[-1])
    votes = []
    for axis in (0, 1):
        for gap in gaps:
            near = COLUMNS - gap
            first, second = sharp.narrow(axis + 1, 0, near), sharp.narrow(axis + 1, gap, near)
            lag, weight = best_lag(likeness(first, second, lags, window, mix), lags)
            weight = weight * seen.narrow(axis, 0, near) * seen.narrow(axis, gap, near)
            votes.append(Vote(axis, gap, lag, weight))
    return votes


# ---------------------------------------------------------------- the least-squares fit


def difference(vote, x):
    """What the vote speaks about: x itself, or how much x grows over the vote's gap."""
    if vote.axis is None:
        return x
    near = x.shape[vote.axis] - vote.gap
    return x.narrow(vote.axis, vote.gap, near) - x.narrow(vote.axis, 0, near)


def give_back(vote, value, shape, sign=-1):
    """The transpose of difference(): `value` is added at the far end of every pair, and `sign`
    times `value` at the near end."""
    if vote.axis is None:
        return value
    out = torch.zeros(shape)
    near = shape[vote.axis] - vote.gap
    out.narrow(vote.axis, vote.gap, near).add_(value)
    out.narrow(vote.axis, 0, near).add_(value, alpha=sign)
    return out


def fit(votes, shape, stiff, rounds=5, steps=20, scale=1.5):
    """Slides x that satisfy the votes best while neighbors differ little. stiff: price of a
    difference of 1 voxel between neighbors along each axis. Votes that stay off by more than
    `scale` voxels lose weight from round to round (Cauchy), so a minority that sits on the wrong
    layer cannot drag the map along."""
    ties = []
    for axis, price in enumerate(stiff):
        pairs = [size - (k == axis) for k, size in enumerate(shape)]
        ties.append(Vote(axis, 1, torch.zeros(pairs), torch.full(pairs, float(price))))
    x = torch.zeros(shape)
    weights = [vote.weight for vote in votes]
    for _ in range(rounds):
        terms = [vote._replace(weight=w) for vote, w in zip(votes, weights)] + ties
        x = solve(terms, x, steps)
        misses = [difference(vote, x) - vote.lag for vote in votes]
        weights = [vote.weight / (1 + (m / scale) ** 2) for vote, m in zip(votes, misses)]
    return x


def solve(terms, x, steps, hold=1e-4):
    """Weighted least squares by conjugate gradients, from x on. hold: a tiny pull to 0, for places
    that nothing speaks about."""

    def apply(y):
        forces = (give_back(t, t.weight * difference(t, y), y.shape) for t in terms)
        return hold * y + sum(forces)

    size = hold + sum(give_back(t, t.weight, x.shape, sign=1) for t in terms)
    rest = sum(give_back(t, t.weight * t.lag, x.shape) for t in terms) - apply(x)
    ready = rest / size
    way = ready
    product = float((rest * ready).sum())
    for _ in range(steps):
        moved = apply(way)
        length = product / max(float((way * moved).sum()), 1e-12)
        x = x + length * way
        rest = rest - length * moved
        ready = rest / size
        before, product = product, float((rest * ready).sum())
        way = ready + product / max(before, 1e-12) * way
    return x


# ---------------------------------------------------------------- 1. straighten


def corrected(height, slides, known):
    """The map after the columns slid: level u now lies where level u + slide lay. Levels keep
    their mean height, and never fold: neighbors keep at least a quarter of their distance."""
    weight = known.sum((0, 1)).clamp(min=1)
    slides = slides - (slides * known).sum((0, 1)) / weight
    least = 0.25 * torch.arange(BINS)
    place = torch.arange(BINS) + slides / BIN
    place = torch.cummax(place - least, -1).values + least
    below = place.floor().clamp(0, BINS - 2).long()
    share = place - below
    return height.gather(-1, below) * (1 - share) + height.gather(-1, below + 1) * share


def straighten(volumes, frame, mix, reaches, windows, climbs, stiff=0.02, gaps=(1, 2), per_bin=2):
    """The map (COLUMNS, COLUMNS, BINS) in which the stack is flat, from flat planes on.
    First a few rounds with the slope of the layers, which also turn steep sheets flat, then the
    more exact rounds in which columns compare their layers."""
    height = tensor(bin_centers()).expand(COLUMNS, COLUMNS, BINS).clone()
    for _ in range(climbs):
        votes = slope_votes(volumes, frame, height, mix)
        slides = fit(votes, height.shape, stiff=(stiff,) * 3)
        height = corrected(height, slides, torch.ones(height.shape))
    for reach, window in zip(reaches, windows, strict=True):
        stack, known = flat_stack(volumes, frame, height, per_bin)
        votes = neighbor_votes(stack, known, reach, window, mix, gaps)
        slides = fit(votes, height.shape, stiff=(stiff,) * 3)
        height = corrected(height, slides, bins(known))
    return height


# ---------------------------------------------------------------- evidence for a written face


def step_up(ct):
    """The rise of the CT along the last axis, from gap to papyrus, over about 5 voxels; 1 is a
    typical step. It is read 1.5 voxels before each place: the prediction marks the papyrus just
    behind its face."""
    offsets = torch.arange(-8.0, 9.0)
    kernel = (offsets + 1.5) * torch.exp(-0.5 * ((offsets + 1.5) / 2.0) ** 2)
    flat = ct.reshape(-1, 1, ct.shape[-1])
    rise = F.conv1d(F.pad(flat, (8, 8), mode="replicate"), kernel[None, None]).reshape(ct.shape)
    return rise / rise.square().mean().sqrt().clamp(min=1e-6)


def face_evidence(stack, step_weight):
    """How much every place looks like a written face: the prediction (0 to 1) and the CT's step.
    stack: prediction and CT, one voxel a step along the last axis."""
    prediction, ct = stack
    return prediction / 255 + step_weight * step_up(ct).clamp(-1.5, 1.5)


# ---------------------------------------------------------------- 2. pick_layers


def level_profile(evidence, known):
    """Mean evidence of every level over all columns, without slow changes, in units of its own
    spread; -9 for levels that hardly touch the cube."""
    weight = known.sum((0, 1))
    trusted = (weight > 0.03 * COLUMNS**2).float()
    mean = (evidence * known).sum((0, 1)) / weight.clamp(min=1) * trusted
    slow = blur(mean, 18.0, -1) / blur(trusted, 18.0, -1).clamp(min=1e-3)
    sharp = (mean - slow).numpy()
    inside = trusted.numpy() > 0
    return np.where(inside, sharp / max(sharp[inside].std(), 1e-6), -9.0)


def best_chain(profile, usual, price, shortest=6, longest=40):
    """Levels with the largest sum of evidence minus the price of their spacings. The price is
    price * log(spacing / usual)^2, so half and double the usual spacing cost the same."""
    spacings = np.arange(shortest, longest + 1)
    cost = price * np.log(spacings / usual) ** 2
    value = profile.astype(float).copy()
    source = np.full(len(profile), -1)
    for level in range(shortest, len(profile)):
        reach = spacings[spacings <= level]
        options = value[level - reach] - cost[: len(reach)]
        best = options.argmax()
        if options[best] > 0:
            value[level] += options[best]
            source[level] = level - reach[best]
    chain = [int(value.argmax())]
    while source[chain[-1]] >= 0:
        chain.append(int(source[chain[-1]]))
    return np.array(chain[::-1])


def pick_layers(evidence, known, usual, price):
    """Levels, counted in voxels from the lowest one, that are written faces."""
    profile = level_profile(evidence, known)
    for _ in range(3):
        chain = best_chain(profile, usual, price)
        if len(chain) < 4:
            break
        usual = float(np.median(np.diff(chain)))
    return chain


# ---------------------------------------------------------------- 3. settle


def apart(height, least_gap):
    """Heights with at least `least_gap` between neighbors, half of the push up and half of it down.
    This keeps the largest move of a single layer as small as possible. It is not the nearest answer
    by the sum of squared moves: for 0, 2, 7 and a gap of 5 it gives -1.5, 3.5, 8.5, and the nearest
    is -2, 3, 8."""
    room = least_gap * torch.arange(height.shape[-1], dtype=torch.float32)
    free = height - room
    pushed_up = torch.cummax(free, -1).values
    pushed_down = -torch.cummax(-free.flip(-1), -1).values.flip(-1)
    return (pushed_up + pushed_down) / 2 + room


def evidence_near(volumes, frame, height, reach, step_weight):
    """Evidence for a face at -reach .. reach voxels from every layer, averaged over about 12 voxels
    along it: (SIDE, SIDE, layers, 2 reach + 1), and 1 where the layer lies in the cube."""
    room = 8  # voxels that the CT's step needs on both sides
    offsets = torch.arange(-reach - room, reach + room + 1, dtype=torch.float32)
    points = points_at(frame, height)
    known = in_cube(points)
    around = points[..., None, :] + offsets[:, None] * tensor(frame.into)
    evidence = face_evidence(sample(volumes, around), step_weight)[..., room:-room]
    evidence = evidence * known[..., None]
    for axis in (0, 1):
        evidence = blur(evidence, 1.5, axis)
    return evidence, known


def settle(volumes, frame, height, pulls, step_weight, least_gap, stiff=(0.5, 0.5, 0.05)):
    """Moves every layer to the evidence near it. Returns its heights and support (see Field)."""
    for reach in pulls:
        evidence, known = evidence_near(volumes, frame, height, reach, step_weight)
        lag, weight = best_lag(evidence, np.arange(-reach, reach + 1))
        weight = weight * known
        moves = fit([Vote(None, 0, lag, weight)], height.shape, stiff)
        height = apart(height + moves, least_gap)
    agreeing = weight * ((lag - moves).abs() < 2)
    share = blur(blur(known, 8.0, 0), 8.0, 1).clamp(min=1e-3)
    return height, blur(blur(agreeing, 8.0, 0), 8.0, 1) / share


# ---------------------------------------------------------------- all of it


def soft_volumes(cube, surface):
    """The surface prediction and the CT, slightly blurred, as channels. The CT is cut at 30 and
    190: empty space and mineral grains would otherwise outweigh the papyrus."""
    prediction = gaussian_filter(surface.astype(np.float32), 1.0)
    ct = gaussian_filter(np.clip(cube.astype(np.float32), 30, 190), 0.7)
    return torch.from_numpy(np.stack([prediction, ct]))


def no_map(frame):
    """A Field without layers."""
    nothing = np.empty((SIDE, SIDE, 0), np.float32)
    return Field(frame, nothing, nothing)


def build(cube, surface, frame, settings=DEFAULT):
    """The Field of a cube. cube, surface: uint8 (256, 256, 256), z y x; frame: a Frame.
    With fewer than two layers there is no spacing and no layer number, so there is no map. That is
    rare: a cube without any sheet gets about 20 layers too, all with a support of 0."""
    p = settings
    volumes = soft_volumes(cube, surface)
    with torch.no_grad():
        mix = (1.0, p["ct_weight"])
        height = straighten(volumes, frame, mix, p["reaches"], p["windows"], p["climbs"])
        stack, known = flat_stack(volumes, frame, height, per_bin=BIN)
        chain = pick_layers(face_evidence(stack, p["step_weight"]), known, p["usual"], p["price"])
        if len(chain) < 2:
            return no_map(frame)
        layers = on_levels(on_rays(height), per_bin=BIN)[..., torch.from_numpy(chain)]
        layers, support = settle(
            volumes, frame, layers, p["pulls"], p["step_weight"], p["least_gap"]
        )
    return Field(frame, layers.numpy(), support.numpy())


def sheets(cube, surf, n, r, c, settings=DEFAULT):
    """Every layer as (height, valid) on the grid of ink3d.flatten, like ink3d.sheets. cube, surf:
    uint8, z y x, 256 voxels a side. n, r, c: the axes of ink3d.frame, n into the papyrus.
    An empty list if there is no map."""
    if cube.shape != (2 * CENTER + 1,) * 3:
        raise ValueError(f"the map needs cubes with 256 voxels a side, not {cube.shape}")
    callers = torch.get_num_threads()
    torch.set_num_threads(THREADS)
    try:
        found = build(cube, surf, Frame(n, r, c), settings)
    finally:
        torch.set_num_threads(callers)
    read = found.support >= settings["least_support"]
    return [(found.height[..., k], read[..., k]) for k in range(found.height.shape[-1])]
