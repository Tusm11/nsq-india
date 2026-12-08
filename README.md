# nsq-india

Open Data API for India's drug quality (NSQ) alerts, aggregated from CDSCO publications.

CDSCO publishes drug batches that failed quality tests - "Not of Standard Quality." Historically these came as monthly PDFs; in 2025 they migrated to a filterable HTML interface at a separate subdomain. This project scrapes both sources and serves them as a filterable REST API.

**Live API:** https://nsq-india.onrender.com

**Interactive docs:** https://nsq-india.onrender.com/swagger-ui.html

...

## What's in it

- **10,300 alerts** across March 2013 – Dec 2026 (and ongoing, updated monthly)
- Sources: CDSCO PDF archives (pre-2019) + new HTML endpoint (2019–present)
- Filterable by year, state, product, brand, manufacturer, batch, defect, reporting lab, reporting source (CDSCO lab(central lab)/state lab)
- Links back to the original CDSCO source on every record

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

# 3. Run locally 
docker exec -i nsq-postgres psql -U nsq -d nsq < sql/006_html_scraper_fields.sql

# 4. Ingest from CDSCO (~20 min for full backfill) 
python -m venv .venv
.venv\Scripts\activate       # Windows
# source .venv/bin/activate   # Mac/Linux
pip install -r requirements.txt

# Full run (HTML scraper + legacy PDF pipeline)
python scraper/run_pipeline.py --mode all

# HTML only (monthly re-runs; PDF source is frozen)
python scraper/run_pipeline.py --mode html

# PDF only (backfill pre-2019 or recover from CDSCO regression)
python scraper/run_pipeline.py --mode pdf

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
- 2019–2024 has overlap between PDF and HTML sources; filter by source_type to pick one
- Some pre-2019 PDFs fail to parse due to format drift (tracked as Issue)
- State DCA websites (Telangana, Kerala, Karnataka, etc.) not yet scraped
- No OCR, no entity resolution beyond lab aliases

## Data + attribution

Aggregated from [CDSCO's alerts archive](https://cdsco.gov.in/opencms/opencms/en/Latest-Alerts/) and [CDSCO's NSQ drugs interface](https://cdsco.gov.in/opencms/opencms/en/Notifications/nsq-drugs/). Independent project, not affiliated with CDSCO. Every API record includes source_url linking to the original source.

## If you use this

MIT means you can use this commercially, modify it, and ship it without asking. If you do use it in production or build on it (an app, dashboard, research paper, internal tool), a link back or a mention would mean a lot — it's how I'd find out people are getting value from it.

- **Credit format:** "Drug alerts via [nsq-india](https://github.com/Tusm11/nsq-india) by Abhiram" or similar
- **Issues, bugs, or missing data:** open an issue on the repo
- **Using it at scale?** Let me know (open an issue tagged `in-use`) - helps me prioritize uptime and rate limits

## License

MIT.
