"""Frame A gradient thresholds on the common 488 x 320 overlap."""
import cv2 as cv
import numpy as np


def gradients(rgb):
    gray = cv.cvtColor(rgb, cv.COLOR_RGB2GRAY).astype(np.float32)
    gx = cv.Sobel(gray, cv.CV_32F, 1, 0, ksize=3) / 8.0
    gy = cv.Sobel(gray, cv.CV_32F, 0, 1, ksize=3) / 8.0
    return gx, gy, np.hypot(gx, gy)


def thresholds(magnitude):
    """Include tied pixels at each cutoff, skip both groups if cutoffs coincide."""
    q25, q75 = map(float, np.percentile(magnitude, [25, 75]))
    info = dict(gradient_q25=q25, gradient_q75=q75, low_pixels=None, high_pixels=None)
    if q25 == q75:
        return info, None, None
    low, high = magnitude <= q25, magnitude >= q75
    info.update(low_pixels=int(low.sum()), high_pixels=int(high.sum()))
    return info, low, high
