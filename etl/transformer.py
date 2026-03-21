import logging
from collections import defaultdict

from models import MarketRecord

logger = logging.getLogger(__name__)

OUTLIER_THRESHOLD = 0.15


def validate_records(raw_data: list[dict]) -> tuple[list[MarketRecord], int]:
    valid = []
    dropped = 0
    for item in raw_data:
        try:
            record = MarketRecord(**item)
            valid.append(record)
        except Exception as e:
            logger.warning("Validation failed for %s: %s", item, e)
            dropped += 1
    return valid, dropped


def compute_vwap(records: list[MarketRecord]) -> dict[str, float]:
    pv_sum: dict[str, float] = defaultdict(float)
    v_sum: dict[str, float] = defaultdict(float)

    for r in records:
        pv_sum[r.instrument_id] += r.price * r.volume
        v_sum[r.instrument_id] += r.volume

    return {
        iid: round(pv_sum[iid] / v_sum[iid], 4)
        for iid in pv_sum
        if v_sum[iid] > 0
    }


def detect_outliers(records: list[MarketRecord]) -> list[MarketRecord]:
    avg_prices: dict[str, float] = defaultdict(float)
    counts: dict[str, int] = defaultdict(int)

    for r in records:
        avg_prices[r.instrument_id] += r.price
        counts[r.instrument_id] += 1

    for iid in avg_prices:
        avg_prices[iid] /= counts[iid]

    outliers = []
    for r in records:
        avg = avg_prices[r.instrument_id]
        if avg > 0 and abs(r.price - avg) / avg > OUTLIER_THRESHOLD:
            outliers.append(r)

    return outliers
