# Verification results

Verified on November 28, 2026 using Windows Python 3.11.9 and Docker Desktop. The recorded live checks used the original test environment and its host ports. The portfolio configuration uses different local ports and separate database volumes. The Python smoke tests are integration checks. They require live services and do not write weather records.

| Check | Observed result |
|---|---|
| `python test_api.py` | HTTP 200, JSON, and 720 consecutive hourly observations. HTTPS certificate verification was enabled. |
| `python test_mongodb.py` | MongoDB answered on host port 27018. The database list included `weather_db`. |
| `python test_cassandra.py` | Cassandra answered on host port 9043 and returned its cluster name. |
| `python -m pip check` | No broken requirements in the working virtual environment. |
| Python parsing and deployment settings | All six Python files parsed. The pipeline picked up the configured MongoDB endpoint and Cassandra host and port. |
| `docker compose config --quiet` | Both the local and deployment Compose files validated. |
| Docker registry manifests | Both deployment image tags, `mongo:9.0.8` and `cassandra:5.0.9`, resolved. |
| Linux dashboard image | Built successfully using an approved local CA bundle passed as a temporary BuildKit secret. In an isolated container, dependency checks passed and the non-root Streamlit server returned HTTP 200 from its health endpoint. |
| Kisumu ingestion and readback | 720 observations retrieved, 720 transformed, and 720 unique Cassandra rows. The MongoDB payload and Cassandra values agreed for every observation. |
| Naivasha overlap | The 7- and 14-day MongoDB documents contained 168 and 336 observations. All 168 overlapping hours had identical readings. Cassandra contained 336 unique rows, with no duplicates or missing values. |
| Existing data during publication preparation | Kisumu still had one MongoDB document and 720 Cassandra rows, with both baseline fingerprints unchanged. Naivasha still had its original two documents and 336 rows. |
| Dashboard and export | Chrome rendered Kisumu's 720 observations and five charts, and downloaded a 720-row CSV. Streamlit AppTest verified a three-day filter returned 72 rows and a single-day filter returned 24. The dashboard averages matched the Cassandra calculations. |

The ETL, overlap, and Chrome interaction results were recorded during end-to-end validation. The smoke tests, Streamlit AppTest assertions, and database preservation checks were rerun during preparation.

## Portfolio copy checks

- The live API smoke test returned HTTP 200 and 720 consecutive observations over verified HTTPS.
- Both Compose configurations validated, all Python files parsed, and the portfolio's local connection defaults were verified.
- A read-only Streamlit AppTest using the existing validation data found both locations and displayed 720 Kisumu observations and five charts.

The deployment Compose file was validated locally. The complete stack was not provisioned on a cloud host.
