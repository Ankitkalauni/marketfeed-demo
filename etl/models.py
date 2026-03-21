from datetime import datetime

from pydantic import BaseModel, field_validator


class MarketRecord(BaseModel):
    instrument_id: str
    price: float
    volume: float
    timestamp: datetime

    @field_validator("price", "volume")
    @classmethod
    def must_be_positive(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("must be positive")
        return v
