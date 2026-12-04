"""Where things are on the screen.

Positions are numbered 1-16 counterclockwise from 6 o'clock, as in the 2022 task; position 1
is 11.25 deg right of straight down, so no position lies on a meridian (1-8 right hemifield,
9-16 left).
Coordinates: x to the right, y up, (0, 0) = fixation (PsychoPy convention), in degrees.
"""
import math
import random

import config


def position_xy(p):
    """Center of position p (1-16)."""
    # angle counterclockwise from 3 o'clock; 6 o'clock is -90 deg
    # each position takes 360/16 = 22.5 deg; (p - 0.5) puts position 1 half a step
    # (11.25 deg) past 6 o'clock, so no position lies exactly on a meridian
    angle = math.radians(-90 + (p - 0.5) * 360 / config.N_POSITIONS)
    return config.RADIUS * math.cos(angle), config.RADIUS * math.sin(angle)


def mask_rects(p):
    """The four mask rectangles around position p as (x, y, width, height):
    left, right, below, above. The long side faces the target."""
    x, y = position_xy(p)
    # distance from the target center to the center of each rectangle:
    # gap to the rectangle's inner edge + half its depth
    off = config.MASK_GAP + config.MASK_SHORT / 2
    long_, short = config.MASK_LONG, config.MASK_SHORT
    # left and right rectangles are tall (short x long), those below and above are wide
    return [(x - off, y, short, long_),
            (x + off, y, short, long_),
            (x, y - off, long_, short),
            (x, y + off, long_, short)]


def random_start(rng=random):
    """A random cursor start position: anywhere inside the ring of placeholders (uniform over
    the area), but at least START_MIN_DISTANCE from every placeholder center."""
    placeholders = [position_xy(p) for p in range(1, config.N_POSITIONS + 1)]
    while True:
        # a uniform point in the circle of radius RADIUS (sqrt: otherwise points would
        # cluster near the center)
        r = config.RADIUS * math.sqrt(rng.random())
        angle = rng.uniform(0, 2 * math.pi)
        x, y = r * math.cos(angle), r * math.sin(angle)
        if all(math.dist((x, y), p) >= config.START_MIN_DISTANCE for p in placeholders):
            return x, y


def nearest_position(x, y):
    """The position (1-16) whose center is closest to (x, y), and the distance to it (deg)."""
    distances = {p: math.dist((x, y), position_xy(p)) for p in range(1, config.N_POSITIONS + 1)}
    nearest = min(distances, key=distances.get)
    return nearest, distances[nearest]
