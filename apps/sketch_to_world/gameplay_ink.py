"""Opt-in recognition of the three documented gameplay marks on a rectified sketch."""
import math

import cv2
import numpy as np


INK = {'start': (89, 100), 'checkpoint': (137, 153), 'collectible': (24, 31)}


def scan_gameplay_ink(image, world_size):
    """Find a cyan circle, violet square and golden diamond as reviewable proposals."""
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    height, width = image.shape[:2]
    result = []
    for kind, (lo, hi) in INK.items():
        mask = cv2.inRange(hsv, (lo, 180, 135), (hi, 255, 255))
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for contour in contours:
            x, y, w, h = cv2.boundingRect(contour)
            sides = (w * world_size[0] / width, h * world_size[1] / height)
            if not all(.28 <= side <= 2.65 for side in sides) or not .75 <= w / h <= 1.33:
                continue
            perimeter = cv2.arcLength(contour, True)
            if perimeter < 15:
                continue
            shape = cv2.approxPolyDP(contour, .035 * perimeter, True).reshape(-1, 2)
            if not cv2.isContourConvex(shape):
                continue
            if kind == 'start':
                if len(shape) < 6 or 4 * math.pi * cv2.contourArea(contour) / perimeter**2 < .78:
                    continue
            else:
                if len(shape) != 4:
                    continue
                edges = np.abs(shape - np.roll(shape, 1, axis=0))
                lengths = np.linalg.norm(edges, axis=1)
                if not lengths.min() or lengths.max() / lengths.min() > 1.42:
                    continue
                slopes = edges.min(axis=1) / edges.max(axis=1)
                if (kind == 'checkpoint' and slopes.max() > .28) or (kind == 'collectible' and slopes.min() < .52):
                    continue
            center = ((x + w / 2) / width, (y + h / 2) / height)
            result.append({'kind': kind, 'u': round(center[0], 6), 'v': round(center[1], 6)})
    return sorted(result, key=lambda mark: (mark['kind'], mark['u'], mark['v']))[:32]
