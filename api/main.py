import random
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException

app = FastAPI(title="Market Data API")

INSTRUMENTS = ["AAPL", "GOOGL", "MSFT", "AMZN", "BTC-USD", "ETH-USD", "TSLA", "NFLX"]

BASE_PRICES = {
    "AAPL": 175.0,
    "GOOGL": 140.0,
    "MSFT": 380.0,
    "AMZN": 180.0,
    "BTC-USD": 62000.0,
    "ETH-USD": 3400.0,
    "TSLA": 250.0,
    "NFLX": 600.0,
}

FAULT_RATE = 0.05


def generate_record(instrument_id: str) -> dict:
    base = BASE_PRICES[instrument_id]
    price = round(base * random.uniform(0.90, 1.10), 2)
    volume = round(random.uniform(100, 100000), 2)
    timestamp = datetime.now(timezone.utc).isoformat()
    return {
        "instrument_id": instrument_id,
        "price": price,
        "volume": volume,
        "timestamp": timestamp,
    }


def generate_malformed_record(instrument_id: str) -> dict:
    record = generate_record(instrument_id)
    defect = random.choice(["bad_price", "bad_volume", "missing_field"])
    if defect == "bad_price":
        record["price"] = "NOT_A_NUMBER"
    elif defect == "bad_volume":
        record["volume"] = None
    else:
        del record["timestamp"]
    return record


@app.get("/v1/market-data")
def get_market_data():
    if random.random() < FAULT_RATE:
        if random.random() < 0.5:
            raise HTTPException(status_code=500, detail="Internal Server Error (simulated)")
        else:
            batch = [generate_malformed_record(i) for i in random.sample(INSTRUMENTS, k=random.randint(3, 6))]
            return batch

    batch = [generate_record(i) for i in random.sample(INSTRUMENTS, k=random.randint(3, 6))]
    return batch
