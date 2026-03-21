import logging
import os

import psycopg2
from psycopg2.extras import execute_values

logger = logging.getLogger(__name__)

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS market_data (
    id SERIAL PRIMARY KEY,
    instrument_id VARCHAR(20) NOT NULL,
    price DOUBLE PRECISION NOT NULL,
    volume DOUBLE PRECISION NOT NULL,
    timestamp TIMESTAMPTZ NOT NULL,
    vwap DOUBLE PRECISION,
    is_outlier BOOLEAN DEFAULT FALSE,
    UNIQUE (instrument_id, timestamp)
);
"""

INSERT_SQL = """
INSERT INTO market_data (instrument_id, price, volume, timestamp, vwap, is_outlier)
VALUES %s
ON CONFLICT (instrument_id, timestamp) DO NOTHING
"""


def get_connection():
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "postgres"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME", "marketfeed"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", "postgres"),
    )


def init_db():
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(CREATE_TABLE_SQL)
        conn.commit()
        logger.info("Database initialized")
    finally:
        conn.close()


def load_records(records: list[dict]) -> int:
    if not records:
        return 0

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            values = [
                (
                    r["instrument_id"],
                    r["price"],
                    r["volume"],
                    r["timestamp"],
                    r["vwap"],
                    r["is_outlier"],
                )
                for r in records
            ]
            execute_values(cur, INSERT_SQL, values)
        conn.commit()
        return len(values)
    except psycopg2.IntegrityError:
        conn.rollback()
        logger.warning("Duplicate records skipped")
        return 0
    finally:
        conn.close()
