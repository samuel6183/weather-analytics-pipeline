# Weather Analytics Pipeline

## Learning notebook and production pathway

[Start here: context, theory, method selection and executed examples](notebooks/Project_Context_and_Methods.ipynb) · [Production readiness and release guide](docs/PRODUCTION_READINESS.md) · [Automated notebook checks](https://github.com/samuel6183/weather-analytics-pipeline/actions/workflows/learning-notebook.yml)

Open the notebook in GitHub or run it in Jupyter from the repository root. For code-only verification: `python -m pip install -r requirements-learning.txt` then `python scripts/check_learning_notebook.py`. Existing research, application code and deployment settings are preserved. The new notebook tests do not certify live production.

A multi-location weather data pipeline and Streamlit dashboard. Open-Meteo supplies hourly temperature, relative humidity, and wind speed. MongoDB stores the original API payload, and Apache Cassandra serves the hourly observations used by the dashboard.

## Portfolio overview

The project demonstrates an end-to-end ETL workflow with two storage models: original API responses in MongoDB and query-ready hourly records in Cassandra. Live validation covered 720 Kisumu observations, overlapping Naivasha loads, and dashboard metrics and exports checked against stored data.

## What it does

- Retrieves up to 30 days of hourly weather for a latitude and longitude using verified HTTPS.
- Stores one raw response per location and requested duration in MongoDB.
- Loads one observation per location and UTC timestamp into Cassandra.
- Displays summary metrics, weather trends, daily temperature averages, hour-of-day patterns, date filters, and CSV exports in Streamlit.

## Run locally

Prerequisites are Python 3.11, Docker with Compose, and internet access to Open-Meteo. Run these commands from the project root in a normal PowerShell terminal.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
docker compose up -d
docker compose ps
```

If you already have a working `.venv`, reuse it. The local Compose stack uses its own project and volumes. It maps MongoDB to `27019` and Cassandra to `9044`. Cassandra can take longer to become ready than the container takes to start. Wait until this read-only query succeeds:

```powershell
docker compose exec -T cassandra cqlsh -e "SELECT release_version FROM system.local;"
Get-Content -Raw cassandra_schema.cql | docker compose exec -T cassandra cqlsh
```

The schema uses `IF NOT EXISTS`, so it can be applied again without dropping the existing keyspace or table. Run the smoke tests and start Streamlit:

```powershell
.\.venv\Scripts\python.exe test_api.py
.\.venv\Scripts\python.exe test_mongodb.py
.\.venv\Scripts\python.exe test_cassandra.py
.\.venv\Scripts\python.exe -m streamlit run dashboard.py --server.address=127.0.0.1 --server.port=8502
```

Open [the local dashboard](http://127.0.0.1:8502). To load a sample location, enter **Kisumu**, latitude **-0.091702**, longitude **34.767956**, and select **30 days**. Click **Retrieve Weather Data**. This writes to both databases. Use **View Stored Weather Data** and **Date Filter** to explore an existing location without a new retrieval. The dashboard and CSV use UTC.

On macOS and Linux, create the environment with `python3.11 -m venv .venv` and use `.venv/bin/python`. On Windows, the Open-Meteo client uses Windows certificate trust. Run ingestion from a terminal that permits outbound HTTPS.

## Documentation

- [Architecture and data model](docs/architecture.md)
- [Deployment and cloud options](docs/deployment.md)
- [Recorded verification results](docs/test-results.md)
