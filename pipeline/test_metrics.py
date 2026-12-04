import math
import numpy as np
from metrics import score


def test_perfect_match():
    r = np.zeros((10, 10), bool); r[2:5, 2:5] = True
    s = score(r, r, np.ones_like(r))
    assert s.iou == s.precision == s.recall == s.f1 == 1.0
    assert s.area_ref_m2 == s.area_det_m2 == 9


def test_half_overlap_and_pixel_area():
    ref = np.zeros((4, 4), bool); ref[:, :2] = True      # 8 px
    det = np.zeros((4, 4), bool); det[:, 1:3] = True     # 8 px, 4 overlap
    s = score(det, ref, np.ones_like(ref), pixel_area_m2=0.25)
    assert (s.tp_m2, s.fp_m2, s.fn_m2, s.tn_m2) == (1.0, 1.0, 1.0, 1.0)
    assert math.isclose(s.iou, 4 / 12)
    assert s.precision == s.recall == 0.5


def test_invalid_pixels_are_ignored():
    ref = np.zeros((4, 4), bool); ref[0, 0] = True
    det = np.zeros((4, 4), bool); det[0, 0] = det[3, 3] = True
    valid = np.ones_like(ref); valid[3, 3] = False         # e.g. marked "unsicher"
    s = score(det, ref, valid)
    assert s.precision == 1.0 and s.fp_m2 == 0


def test_empty_detection_gives_nan_precision():
    ref = np.zeros((3, 3), bool); ref[1, 1] = True
    s = score(np.zeros_like(ref), ref, np.ones_like(ref))
    assert math.isnan(s.precision) and s.recall == 0 and s.iou == 0
