"""Pixel-based comparison of a detection mask with a reference mask.

All masks are boolean numpy arrays on the same grid. `valid` marks the pixels
that are evaluated at all (inside the AOI, data present, not marked "unsicher").
"""
from dataclasses import dataclass, asdict
import numpy as np


@dataclass
class Scores:
    tp_m2: float          # detected and in the reference
    fp_m2: float          # detected, but not in the reference (false alarm)
    fn_m2: float          # in the reference, but missed
    tn_m2: float
    iou: float            # tp / (tp + fp + fn)
    precision: float      # tp / (tp + fp): how much of the detection is right
    recall: float         # tp / (tp + fn): how much of the reference is found
    f1: float
    area_ref_m2: float
    area_det_m2: float

    def as_dict(self, ndigits=4):
        return {k: (round(v, ndigits) if isinstance(v, float) else v) for k, v in asdict(self).items()}


def _ratio(a, b):
    return float(a / b) if b > 0 else float('nan')


def score(detected: np.ndarray, reference: np.ndarray, valid: np.ndarray, pixel_area_m2: float = 1.0) -> Scores:
    if not (detected.shape == reference.shape == valid.shape):
        raise ValueError(f'shape mismatch: {detected.shape} {reference.shape} {valid.shape}')
    d = detected.astype(bool) & valid
    r = reference.astype(bool) & valid
    tp = np.count_nonzero(d & r)
    fp = np.count_nonzero(d & ~r)
    fn = np.count_nonzero(~d & r)
    tn = np.count_nonzero(valid) - tp - fp - fn
    p, rc = _ratio(tp, tp + fp), _ratio(tp, tp + fn)
    f1 = _ratio(2 * tp, 2 * tp + fp + fn)
    a = pixel_area_m2
    return Scores(tp * a, fp * a, fn * a, tn * a, _ratio(tp, tp + fp + fn), p, rc, f1, (tp + fn) * a, (tp + fp) * a)
