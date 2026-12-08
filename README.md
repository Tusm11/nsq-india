# nsq-india

Open Data API for India's drug quality (NSQ) alerts, aggregated from CDSCO publications.

CDSCO publishes monthly PDFs listing drug batches that failed quality tests — "Not of Standard Quality." This project scrapes those PDFs, extracts the rows, and serves them as a filterable REST API.

**Live API:** https://nsq-india.onrender.com
**Interactive docs:** https://nsq-india.onrender.com/swagger-ui.html

...

## What's in it

- **3,080 alerts** across March 2013 – June 2025
- Scraped from CDSCO central + state lab reports
- Filterable by year, state, product, manufacturer, batch, defect, lab
- Links back to the original CDSCO PDF on every record

## Quick use

```bash
# all alerts since 2024
curl http://localhost:8080/alerts?since=2024-01-01&size=5

# by state (based on testing lab location)
curl http://localhost:8080/alerts?state=telangana

# by manufacturer and year
curl http://localhost:8080/alerts?manufacturer=sun&year=2023

# a specific batch
curl http://localhost:8080/alerts?batch=P24L220
```

## Endpoints

- `GET /alerts` — list with filters + pagination
- `GET /alerts/{id}` — single alert
- `GET /alerts/stats` — totals + date range
- `GET /actuator/health` — liveness

## Run locally

Requirements: Docker, Java 21, Python 3.11+.

```bash
# 1. Start Postgres + API together
docker compose up -d --build

# 2. Apply schema and migrations (in order)
docker exec -i nsq-postgres psql -U nsq -d nsq < sql/schema.sql
docker exec -i nsq-postgres psql -U nsq -d nsq < sql/002_source_documents.sql
docker exec -i nsq-postgres psql -U nsq -d nsq < sql/004_normalize_labs.sql
# 003 and 005 are backfills that run AFTER ingestion, see step 3

# 3. Ingest from CDSCO (~20 min for full backfill)
python -m venv .venv
.venv\Scripts\activate       # Windows
# source .venv/bin/activate   # Mac/Linux
pip install -r requirements.txt
python scraper/run_pipeline.py

# Then backfill the source_url column and the long-tail lab alias
docker exec -i nsq-postgres psql -U nsq -d nsq < sql/003_backfill_source_url.sql
docker exec -i nsq-postgres psql -U nsq -d nsq < sql/005_alias_followups.sql
```

The API is now live at `http://localhost:8080`. For development with hot reload run it locally instead:

```bash
mvnw spring-boot:run
```

## Known limits

- Historical coverage starts March 2013 (CDSCO's own archive)
- 11 PDFs failed to parse (format drift - tracked as Issue #4)
- State DCA websites (Telangana, Kerala, Karnataka, etc.) not yet scraped — see Issue #3
- No OCR, no entity resolution

## Data + attribution

Aggregated from [CDSCO's public alerts](https://cdsco.gov.in/opencms/opencms/en/Alerts/). Independent project, not affiliated with CDSCO. Every API record includes `source_url` linking to the original PDF.

## License

MIT.
