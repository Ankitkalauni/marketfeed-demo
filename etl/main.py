import logging
import os
import time

from extractor import fetch_market_data
from transformer import validate_records, compute_vwap, detect_outliers
from loader import init_db, load_records

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("etl")

API_URL = os.getenv("API_URL", "http://api:8000/v1/market-data")
POLL_INTERVAL = int(os.getenv("POLL_INTERVAL", "10"))


def run_pipeline():
    start = time.time()

    raw_data = fetch_market_data(API_URL)
    if not raw_data:
        logger.info("No data fetched, skipping cycle")
        return

    valid_records, dropped = validate_records(raw_data)
    if not valid_records:
        logger.info("No valid records after validation (dropped=%d)", dropped)
        return

    vwap_map = compute_vwap(valid_records)
    outliers = detect_outliers(valid_records)
    outlier_keys = {(r.instrument_id, r.timestamp) for r in outliers}

    enriched = []
    for r in valid_records:
        enriched.append({
            "instrument_id": r.instrument_id,
            "price": r.price,
            "volume": r.volume,
            "timestamp": r.timestamp.isoformat(),
            "vwap": vwap_map.get(r.instrument_id),
            "is_outlier": (r.instrument_id, r.timestamp) in outlier_keys,
        })

    loaded = load_records(enriched)
    elapsed = round(time.time() - start, 3)

    logger.info(
        "Cycle complete | processed=%d | dropped=%d | loaded=%d | outliers=%d | elapsed=%.3fs",
        len(valid_records), dropped, loaded, len(outliers), elapsed,
    )


def main():
    logger.info("Starting ETL pipeline")
    init_db()

    while True:
        try:
            run_pipeline()
        except Exception as e:
            logger.error("Pipeline error: %s", e)
        time.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    main()
