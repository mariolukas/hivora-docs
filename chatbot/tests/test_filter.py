import numpy as np

from pipeline.filter import mehrdeutig


def unit(*v):
    v = np.array(v, dtype=np.float32)
    return v / np.linalg.norm(v)


def test_row_closer_to_another_entry_is_ambiguous():
    vecs = np.stack([unit(1, 0, 0), unit(1, 0.1, 0), unit(1, -0.1, 0),       # a
                     unit(0, 1, 0), unit(0.1, 1, 0), unit(0.95, 0.1, 0)])     # b, last sits in a
    ids = ["a", "a", "a", "b", "b", "b"]
    out = mehrdeutig(vecs, ids, k=2)
    assert out == [False, False, False, False, False, True]


def test_protected_rows_are_never_dropped():
    vecs = np.stack([unit(1, 0), unit(1, 0.1), unit(0, 1), unit(0.7, 0.7)])
    ids = ["a", "a", "b", "b"]
    assert mehrdeutig(vecs, ids, k=1) == [False, False, False, True]
    assert mehrdeutig(vecs, ids, k=1, geschuetzt=[False, False, False, True]) == [False] * 4


def test_unknown_rows_dropped_only_when_very_close_to_an_entry():
    vecs = np.stack([unit(1, 0, 0), unit(1, 0.05, 0), unit(0, 0, 1), unit(1, 0.02, 0.01)])
    ids = ["a", "a", "unbekannt", "unbekannt"]
    assert mehrdeutig(vecs, ids, k=1, unbekannt_max=0.95) == [False, False, False, True]
