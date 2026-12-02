"""Train/test split that keeps whole arrays together."""
from __future__ import annotations

import numpy as np
from sklearn.model_selection import GroupShuffleSplit

TEST_FRACTION = 0.30  # train gets the rest. 1 - 0.70 is not exactly 0.30 in floating point


def train_mask(array_ids, seed: int) -> np.ndarray:
    """True for train rows. 70/30 split of arrays, random_state = data seed."""
    array_ids = np.asarray(array_ids)
    splitter = GroupShuffleSplit(n_splits=1, test_size=TEST_FRACTION, random_state=seed)
    train, test = next(splitter.split(array_ids, groups=array_ids))
    check_split(array_ids, train, test)
    mask = np.zeros(len(array_ids), dtype=bool)
    mask[train] = True
    return mask


def check_split(array_ids, train, test) -> None:
    array_ids = np.asarray(array_ids)
    shared = set(array_ids[train]) & set(array_ids[test])
    if shared:
        raise AssertionError(f"arrays in both train and test: {sorted(shared)}")
    if len(train) + len(test) != len(array_ids):
        raise AssertionError("the split lost some channels")
