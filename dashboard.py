import streamlit as st
import pandas as pd
import plotly.express as px
from cassandra.cluster import Cluster
from pymongo import MongoClient
# Import reusable weather ingestion function
from weather_pipeline import (
    CASSANDRA_HOST,
    CASSANDRA_PORT,
    KEYSPACE,
    MONGO_URL,
    retrieve_weather,
)

# =========================================================
# 1. DASHBOARD CONFIGURATION
# =========================================================
st.set_page_config(
    page_title="Multi-Location Weather Analytics",
    page_icon="🌦️",
    layout="wide"
)

# =========================================================
# 2. DATABASE CONNECTION FUNCTIONS
# =========================================================
def get_cassandra_session():
    cluster = Cluster(
        [CASSANDRA_HOST],
        port=CASSANDRA_PORT
    )
    session = cluster.connect(KEYSPACE)
    return cluster, session

@st.cache_data(ttl=60)
def get_available_locations():
    cluster, session = get_cassandra_session()
    try:
        query = """
        SELECT DISTINCT location
        FROM historical_weather
        """
        rows = session.execute(query)
        locations = sorted([
            row.location for row in rows
        ])
        return locations
    finally:
        session.shutdown()
        cluster.shutdown()

@st.cache_data(ttl=60)
def get_location_metadata():
    client = MongoClient(
        MONGO_URL,
        serverSelectionTimeoutMS=5000
    )
    try:
        collection = client["weather_db"]["historical_responses"]
        metadata = {}
        for document in collection.find(
            {},
            {
                "location": 1,
                "location_name": 1,
                "latitude": 1,
                "longitude": 1,
                "ingestion_time": 1,
                "_id": 0
            }
        ).sort("ingestion_time", -1):
            location_id = document.get("location")
            if location_id and location_id not in metadata:
                metadata[location_id] = {
                    "name": document.get(
                        "location_name",
                        location_id
                    ),
                    "latitude": document.get("latitude"),
                    "longitude": document.get("longitude")
                }
        return metadata
    finally:
        client.close()

# =========================================================
# 3. RETRIEVE WEATHER DATA FOR SELECTED LOCATION
# =========================================================
@st.cache_data(ttl=60)
def load_weather_data(location):
    cluster, session = get_cassandra_session()
    try:
        query = """
        SELECT observation_time,
               temperature,
               humidity,
               wind_speed
        FROM historical_weather
        WHERE location = %s
        """
        rows = session.execute(query, (location,))
        records = []
        for row in rows:
            records.append({
                "observation_time": row.observation_time,
                "temperature": row.temperature,
                "humidity": row.humidity,
                "wind_speed": row.wind_speed
            })
        df = pd.DataFrame(records)
        if not df.empty:
            df["observation_time"] = pd.to_datetime(
                df["observation_time"],
                utc=True
            )
            df = df.dropna(
                subset=[
                    "observation_time",
                    "temperature",
                    "humidity",
                    "wind_speed"
                ]
            )
            df = df.sort_values("observation_time")
            df["date"] = df["observation_time"].dt.date
            df["hour"] = df["observation_time"].dt.hour
        return df
    finally:
        session.shutdown()
        cluster.shutdown()

# =========================================================
# 4. DASHBOARD HEADER
# =========================================================
st.title("🌦️ Multi-Location Weather Analytics")
st.markdown(
    """
    Compare stored hourly weather across locations using Open-Meteo,
    Python, MongoDB, Apache Cassandra and Streamlit.
    """
)
st.divider()

# =========================================================
# 5. NEW LOCATION INGESTION FORM
# =========================================================
st.sidebar.header("Add or Retrieve a Location")
with st.sidebar.form("location_ingestion_form"):
    st.markdown("### Enter Location Coordinates")
    new_location_name = st.text_input(
        "Location name",
        placeholder="e.g. Kajiado"
    )
    new_latitude = st.number_input(
        "Latitude",
        min_value=-90.0,
        max_value=90.0,
        value=0.0,
        step=0.0001,
        format="%.6f"
    )
    new_longitude = st.number_input(
        "Longitude",
        min_value=-180.0,
        max_value=180.0,
        value=0.0,
        step=0.0001,
        format="%.6f"
    )
    historical_days = st.selectbox(
        "Historical period",
        options=[1, 3, 7, 14, 30],
        index=3,
        format_func=lambda days: f"{days} days"
    )
    retrieve_button = st.form_submit_button(
        "Retrieve Weather Data",
        type="primary",
        use_container_width=True
    )

# =========================================================
# 6. EXECUTE WEATHER INGESTION
# =========================================================
if retrieve_button:
    if not new_location_name.strip():
        st.sidebar.error(
            "Please enter a location name."
        )
    else:
        try:
            with st.spinner(
                f"Retrieving weather data for {new_location_name}..."
            ):
                result = retrieve_weather(
                    location_name=new_location_name,
                    latitude=new_latitude,
                    longitude=new_longitude,
                    past_days=historical_days
                )
            # Clear cached database results
            st.cache_data.clear()
            # Automatically select the newly ingested location
            st.session_state["selected_location"] = result["location_id"]
            st.sidebar.success(
                f"Successfully stored "
                f"{result['records_submitted']:,} observations "
                f"for {result['location_name']}."
            )
            st.rerun()
        except Exception as error:
            st.sidebar.error(
                "Weather retrieval or ingestion failed."
            )
            st.sidebar.exception(error)

# =========================================================
# 7. DISCOVER AVAILABLE LOCATIONS
# =========================================================
try:
    locations = get_available_locations()
    location_metadata = get_location_metadata()
except Exception as e:
    st.error("Unable to retrieve available locations.")
    st.exception(e)
    st.stop()
if not locations:
    st.info(
        "No weather locations found. "
        "Enter a location in the sidebar and retrieve weather data."
    )
    st.stop()

# =========================================================
# 8. LOCATION SELECTION
# =========================================================
st.sidebar.markdown("---")
st.sidebar.header("View Stored Weather Data")
def location_label(location):
    metadata = location_metadata.get(location, {})
    name = metadata.get("name", location)
    return name
active_location = st.session_state.get(
    "selected_location"
)
if active_location in locations:
    default_index = locations.index(active_location)
else:
    default_index = 0
selected_location = st.sidebar.selectbox(
    "Select location",
    options=locations,
    index=default_index,
    format_func=location_label,
    key="selected_location"
)
selected_metadata = location_metadata.get(
    selected_location,
    {}
)
st.sidebar.markdown("---")
st.sidebar.markdown("### Location Details")
st.sidebar.write(
    "Location:",
    selected_metadata.get("name", selected_location)
)
if selected_metadata.get("latitude") is not None:
    st.sidebar.write(
        "Latitude:",
        selected_metadata["latitude"]
    )
if selected_metadata.get("longitude") is not None:
    st.sidebar.write(
        "Longitude:",
        selected_metadata["longitude"]
    )

# =========================================================
# 9. LOAD SELECTED LOCATION DATA
# =========================================================
try:
    with st.spinner("Loading weather records..."):
        weather_df = load_weather_data(selected_location)
except Exception as e:
    st.error("Unable to load weather data.")
    st.exception(e)
    st.stop()
if weather_df.empty:
    st.warning("No weather records found for this location.")
    st.stop()

# =========================================================
# 10. DATE FILTER
# =========================================================
st.sidebar.markdown("---")
st.sidebar.header("Date Filter")
minimum_date = weather_df["date"].min()
maximum_date = weather_df["date"].max()
selected_dates = st.sidebar.date_input(
    "Select observation period",
    value=(minimum_date, maximum_date),
    min_value=minimum_date,
    max_value=maximum_date
)
if isinstance(selected_dates, (tuple, list)):
    if len(selected_dates) == 2:
        start_date, end_date = selected_dates
    else:
        start_date = selected_dates[0]
        end_date = selected_dates[0]
else:
    start_date = selected_dates
    end_date = selected_dates
filtered_df = weather_df[
    (weather_df["date"] >= start_date) &
    (weather_df["date"] <= end_date)
].copy()
if filtered_df.empty:
    st.warning("No records found for the selected dates.")
    st.stop()

# =========================================================
# 11. LOCATION SUMMARY
# =========================================================
selected_name = selected_metadata.get(
    "name",
    selected_location
)
st.subheader(
    f"Weather Summary – {selected_name}"
)
total_observations = len(filtered_df)
average_temperature = filtered_df["temperature"].mean()
average_humidity = filtered_df["humidity"].mean()
average_wind_speed = filtered_df["wind_speed"].mean()
col1, col2, col3, col4 = st.columns(4)
col1.metric(
    "Average Temperature",
    f"{average_temperature:.1f} °C"
)
col2.metric(
    "Average Humidity",
    f"{average_humidity:.1f} %"
)
col3.metric(
    "Average Wind Speed",
    f"{average_wind_speed:.1f} km/h"
)
col4.metric(
    "Total Observations",
    f"{total_observations:,}"
)

# =========================================================
# 12. TEMPERATURE TREND
# =========================================================
st.divider()
st.subheader("Temperature Analysis")
fig_temperature = px.line(
    filtered_df,
    x="observation_time",
    y="temperature",
    title="Hourly Temperature Variation",
    labels={
        "observation_time": "Observation Time (UTC)",
        "temperature": "Temperature (°C)"
    }
)
fig_temperature.update_layout(
    hovermode="x unified"
)
st.plotly_chart(
    fig_temperature,
    use_container_width=True
)

# =========================================================
# 13. HUMIDITY TREND
# =========================================================
st.subheader("Humidity Analysis")
fig_humidity = px.line(
    filtered_df,
    x="observation_time",
    y="humidity",
    title="Hourly Relative Humidity",
    labels={
        "observation_time": "Observation Time (UTC)",
        "humidity": "Relative Humidity (%)"
    }
)
fig_humidity.update_layout(
    hovermode="x unified"
)
st.plotly_chart(
    fig_humidity,
    use_container_width=True
)

# =========================================================
# 14. WIND SPEED TREND
# =========================================================
st.subheader("Wind Speed Analysis")
fig_wind = px.line(
    filtered_df,
    x="observation_time",
    y="wind_speed",
    title="Hourly Wind Speed",
    labels={
        "observation_time": "Observation Time (UTC)",
        "wind_speed": "Wind Speed (km/h)"
    }
)
fig_wind.update_layout(
    hovermode="x unified"
)
st.plotly_chart(
    fig_wind,
    use_container_width=True
)

# =========================================================
# 15. DAILY WEATHER ANALYSIS
# =========================================================
st.divider()
st.subheader("Daily Weather Analysis")
daily_summary = (
    filtered_df
    .groupby("date")
    .agg(
        average_temperature=("temperature", "mean"),
        average_humidity=("humidity", "mean"),
        average_wind_speed=("wind_speed", "mean")
    )
    .reset_index()
)
fig_daily = px.bar(
    daily_summary,
    x="date",
    y="average_temperature",
    title="Daily Average Temperature",
    labels={
        "date": "Date",
        "average_temperature": "Temperature (°C)"
    }
)
st.plotly_chart(
    fig_daily,
    use_container_width=True
)

# =========================================================
# 16. HOURLY WEATHER PATTERNS
# =========================================================
st.subheader("Hourly Weather Patterns")
hourly_summary = (
    filtered_df
    .groupby("hour")
    .agg(
        average_temperature=("temperature", "mean"),
        average_humidity=("humidity", "mean")
    )
    .reset_index()
)
fig_hourly = px.line(
    hourly_summary,
    x="hour",
    y=[
        "average_temperature",
        "average_humidity"
    ],
    markers=True,
    title="Average Temperature and Humidity by Hour",
    labels={
        "hour": "Hour of Day (UTC)",
        "value": "Average Reading",
        "variable": "Weather Indicator"
    }
)
st.plotly_chart(
    fig_hourly,
    use_container_width=True
)

# =========================================================
# 17. HISTORICAL WEATHER RECORDS
# =========================================================
st.divider()
st.subheader("Historical Weather Records")
display_df = filtered_df[
    [
        "observation_time",
        "temperature",
        "humidity",
        "wind_speed"
    ]
].copy()
display_df.columns = [
    "Observation Time (UTC)",
    "Temperature (°C)",
    "Humidity (%)",
    "Wind Speed (km/h)"
]
st.dataframe(
    display_df,
    use_container_width=True,
    hide_index=True
)

# =========================================================
# 18. DOWNLOAD DATA
# =========================================================
csv_data = display_df.to_csv(
    index=False
).encode("utf-8")
safe_location_name = "".join(
    character if character.isalnum() or character in ("-", "_")
    else "_"
    for character in selected_name
)
st.download_button(
    label="Download Weather Data (CSV)",
    data=csv_data,
    file_name=f"{safe_location_name}_weather.csv",
    mime="text/csv"
)

# =========================================================
# 19. FOOTER
# =========================================================
st.divider()
st.caption(
    "Multi-Location Historical Weather Analytics"
)
st.caption(
    "Data Source: Open-Meteo API | "
    "Raw Storage: MongoDB | "
    "Structured Storage: Apache Cassandra | "
    "Visualization: Streamlit and Plotly"
)
