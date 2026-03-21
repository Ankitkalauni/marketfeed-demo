# MarketFeed Data Pipeline

An end-to-end data pipeline that ingests synthetic market data from a FastAPI source, validates/transforms it, and loads it into PostgreSQL.

## Architecture

```
┌──────────────┐       ┌──────────────┐       ┌──────────────┐
│   FastAPI     │──────▶│  ETL Pipeline │──────▶│  PostgreSQL  │
│  (Source)     │ HTTP  │  (Transform)  │  SQL  │   (Sink)     │
└──────────────┘       └──────────────┘       └──────────────┘
```

**API** — Generates synthetic market data with 5% fault injection (500 errors / malformed payloads).

**ETL** — Polls the API, validates with Pydantic, computes VWAP, flags outliers (>15% deviation), and loads into Postgres with deduplication.

**PostgreSQL** — Stores enriched market records with a unique constraint on `(instrument_id, timestamp)`.

## Quick Start

```bash
# 1. Clone the repo
git clone <repo-url> && cd marketfeed-demo

# 2. Configure environment
cp .env.example .env   # or use the provided .env

# 3. Run everything
docker-compose up --build
```

The API is available at `http://localhost:8000/v1/market-data`. The ETL polls every 10 seconds (configurable via `POLL_INTERVAL` in `.env`).

## Project Structure

```
├── api/
│   ├── main.py            # FastAPI server with fault injection
│   ├── requirements.txt
│   └── Dockerfile
├── etl/
│   ├── main.py            # Pipeline orchestrator (poll loop)
│   ├── extractor.py       # HTTP client with error handling
│   ├── transformer.py     # Validation, VWAP, outlier detection
│   ├── loader.py          # PostgreSQL writer with upsert
│   ├── models.py          # Pydantic schemas
│   ├── requirements.txt
│   └── Dockerfile
├── docker-compose.yml
├── .env
└── README.md
```

## Configuration

All config is via environment variables in `.env`:

| Variable | Default | Description |
|---|---|---|
| `DB_HOST` | `postgres` | Database host |
| `DB_PORT` | `5432` | Database port |
| `DB_NAME` | `marketfeed` | Database name |
| `DB_USER` | `postgres` | Database user |
| `DB_PASSWORD` | `changeme_secret` | Database password |
| `API_URL` | `http://api:8000/v1/market-data` | Source API URL |
| `POLL_INTERVAL` | `10` | Seconds between ETL cycles |

---

## System Design Questions

### 1. Scaling to 1 Billion Events/Day

- **Ingestion**: Replace HTTP polling with Apache Kafka. The API publishes events to a Kafka topic; consumer groups handle parallel ingestion.
- **Processing**: Use Apache Spark or Flink for distributed VWAP computation and outlier detection across partitioned streams.
- **Storage**: Partition the PostgreSQL table by date or switch to a columnar store like ClickHouse / TimescaleDB for time-series workloads.
- **Infrastructure**: Deploy on Kubernetes with horizontal pod autoscaling for both producers and consumers.

### 2. Monitoring & Health Checks

- **Application-level**: Expose a `/health` endpoint on the API. The ETL can expose metrics (records processed, errors, latency) via Prometheus client.
- **Infrastructure-level**: Use Docker health checks (already in compose for Postgres). In production, use liveness/readiness probes in Kubernetes.
- **Alerting**: Grafana dashboards on Prometheus metrics with alerts on error rate spikes, lag, or pipeline stalls.
- **Logging**: Structured JSON logs shipped to ELK or Loki for centralized search and alerting.

### 3. Idempotency & Recovery

- **Database-level**: The `UNIQUE(instrument_id, timestamp)` constraint with `ON CONFLICT DO NOTHING` ensures duplicate writes are safe.
- **Checkpointing**: For large batches, track the last successfully processed offset/timestamp. On restart, resume from the checkpoint rather than reprocessing everything.
- **Transactional writes**: Wrap batch inserts in a single database transaction — either the full batch commits or nothing does, preventing partial writes.
- **Dead-letter queue**: Failed records go to a DLQ (a separate table or Kafka topic) for inspection and replay without blocking the main pipeline.
