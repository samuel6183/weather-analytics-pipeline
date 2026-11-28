# Architecture

```mermaid
flowchart LR
    U[Browser] --> S[Streamlit dashboard]
    S -->|Submit location and duration| P[Python ingestion pipeline]
    P -->|Verified HTTPS| A[Open-Meteo Forecast API]
    A -->|Hourly JSON arrays| P
    P -->|Raw response and request metadata| M[(MongoDB)]
    P -->|One structured record per hour| C[(Apache Cassandra)]
    M -->|Location name and coordinates| S
    C -->|Location observations| S
    S -->|Metrics, Plotly charts, table, CSV| U
```

## Data flow

1. `dashboard.py` or the interactive entry point in `weather_pipeline.py` calls `retrieve_weather` with a location name, coordinates, and requested duration.
2. `weather_api.py` sends the request with Python Requests. The API returns parallel timestamp, temperature, humidity, and wind-speed arrays. The pipeline checks that the arrays have the same length and that observations exist.
3. MongoDB stores the parsed payload under `raw_response` in `weather_db.historical_responses`. A separate set of fields records the requested coordinates, display name, duration, source, and ingestion time. The API grid coordinates may differ from the requested coordinates.
4. The pipeline pairs corresponding array values and converts each timestamp into a datetime. A prepared CQL statement writes each observation to `weather_monitoring.historical_weather`.
5. Streamlit reads Cassandra for weather data and uses MongoDB to resolve names and coordinates. Pandas filters and groups the rows, Plotly renders the charts, and the table exports the same filtered observations to CSV.

## Record identity and reruns

| Store | Identity used by the pipeline | Effect of a repeated request |
|---|---|---|
| MongoDB | Location ID and requested day count in the update filter | A matching document is updated with the latest response for that duration. A different duration can create a separate document. |
| Cassandra | `location` partition key and `observation_time` clustering column | The same location and timestamp address the same row. Overlapping requests update existing rows and add any new timestamps. The table sorts timestamps newest first within a location. |

The location ID is derived from the requested coordinates rounded to six decimal places. Cassandra's **records submitted** is a per-run count. **Total records for location** counts the unique timestamps retained across runs. MongoDB and Cassandra writes are separate operations, so an interruption can leave a raw MongoDB document and an incomplete Cassandra load. Repeating the request can fill missing rows for the returned timestamps. MongoDB currently uses an upsert filter without a unique compound index, so concurrent first writes for the same location and duration are outside the tested behavior.

Streamlit caches location discovery, location metadata, and observations for 60 seconds. A successful ingestion clears the cache and updates the browser session's selected location.
