import numpy as np

from pipeline.leakcheck import naechste_paare


def test_nearest_pairs_sorted_and_flagged():
    train = np.array([[1, 0], [0, 1], [0.6, 0.8]], dtype=np.float32)
    test = np.array([[1, 0], [0.8, 0.6]], dtype=np.float32)
    pairs = naechste_paare(train, test, schwelle=0.97)
    assert [p["zeile"] for p in pairs] == [0, 2, 1]
    assert pairs[0]["test"] == 0 and pairs[0]["cos"] == 1.0 and pairs[0]["zu_nah"]
    assert pairs[1]["test"] == 1 and not pairs[1]["zu_nah"]
