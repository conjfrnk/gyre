"""Turns in their order, as a rule and not as a price.

Every turn has one distance from the center line at each angle and height. So two turns do not cross
on a ray if the outer one lies further out there. On RAYS rays in every turn that is a set of
inequalities, and the nearest distances that keep them are found exactly, ray by ray (isotonic
regression). The mean of two shapes that keep them keeps them too, so blocks of height can be
blended. That holds for the distances found on these rays. Bringing them back to the grid can leave
a small reversal. Whether the finished surfaces cross is tested triangle by triangle
(touching.py)."""

import numpy as np
from scipy.optimize import isotonic_regression

RAYS = 2048  # in a turn, denser than the columns of the outermost turn
SLACK = 0.02  # voxels by which the least distance may be missed; more rounds follow until then
ROUNDS = 6


class Rays:
    """The same rays through all turns, for one set of columns."""

    def __init__(self, along):
        """along: of the columns, from one whole turn to another."""
        first, last = round(along[0]), round(along[-1])
        self.turns = last - first
        at = first + np.arange(self.turns * RAYS) / RAYS
        self.low = np.minimum(np.searchsorted(along, at, "right") - 1, len(along) - 2)
        self.part = (at - along[self.low]) / (along[self.low + 1] - along[self.low])
        back = np.minimum((along - first) * RAYS, len(at) - 1)
        self.back = np.minimum(back.astype(int), len(at) - 2)
        self.rest = back - self.back

    def seen(self, values):
        """rows x turns x RAYS: values of the columns (rows x places) on the rays."""
        found = values[:, self.low] * (1 - self.part) + values[:, self.low + 1] * self.part
        return found.reshape(len(values), self.turns, RAYS)

    def brought_back(self, found):
        """rows x places: values on the rays at the columns."""
        flat = found.reshape(len(found), -1)
        return flat[:, self.back] * (1 - self.rest) + flat[:, self.back + 1] * self.rest

    def too_close(self, radius, least):
        """rows x turns - 1 x RAYS: by how much a turn and the next one are closer than allowed."""
        gap = self.seen(least)
        return (gap[:, 1:] + gap[:, :-1]) / 2 - np.diff(self.seen(radius), axis=1)

    def in_order(self, radius, least, weight):
        """The distances (rows x places) nearest to these at which every turn lies at least so far
        outside the one before it, least along the ray. Places of more weight move less."""
        for _ in range(ROUNDS):
            row, ray = np.nonzero((self.too_close(radius, least) > SLACK).any(1))
            if not len(row):
                break
            now, gap, heavy = (self.seen(of)[row, :, ray] for of in (radius, least, weight))
            before = np.zeros_like(gap)
            before[:, 1:] = np.cumsum((gap[:, 1:] + gap[:, :-1]) / 2, axis=1)
            moved = np.zeros((len(radius), self.turns, RAYS))
            for one, (values, weights) in enumerate(zip(now - before, heavy)):
                level = isotonic_regression(values, weights=weights).x
                moved[row[one], :, ray[one]] = level - values
            radius = radius + self.brought_back(moved)
        return radius
