"""Random non-event dates for the placebo test."""
import numpy as np

from src.config import EST_START, MASK_WINDOW, PLACEBO_MARGIN


def eligible_positions(n_days, event_positions, margin=PLACEBO_MARGIN, est_start=EST_START, mask=MASK_WINDOW):
    """Day 0 positions that can serve as a placebo date.

    A date needs a full estimation window before it and a full event window after
    it. Its window (days -1 to +5) must stay at least `margin` trading days away
    from the window of every real event.
    """
    first = -est_start
    last = n_days - 1 - mask[1]
    keep = []
    for p in range(first, last + 1):
        far = all(
            p + mask[0] >= q + mask[1] + margin or p + mask[1] <= q + mask[0] - margin
            for q in event_positions
        )
        if far:
            keep.append(p)
    return np.array(keep)


def draw_placebo_positions(n_days, event_positions, n, seed):
    """Draw n distinct placebo positions with a fixed seed."""
    pool = eligible_positions(n_days, event_positions)
    if len(pool) < n:
        raise ValueError(f"only {len(pool)} eligible dates for {n} placebos")
    rng = np.random.default_rng(seed)
    return np.sort(rng.choice(pool, size=n, replace=False))


def placebo_p(actual, placebo):
    """Share of placebo values at least as large in size as the actual value."""
    placebo = np.asarray(placebo, dtype=float)
    placebo = placebo[~np.isnan(placebo)]
    return float((np.abs(placebo) >= abs(actual)).mean())
