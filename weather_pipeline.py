from datetime import datetime, timezone
from os import environ
from pymongo import MongoClient
from cassandra.cluster import Cluster
from weather_api import HOURLY_VARIABLES, get_forecast

# =========================================================
# 1. DATABASE CONFIGURATION
# =========================================================
MONGO_URL = environ.get("MONGO_URL", "mongodb://localhost:27019/")
CASSANDRA_HOST = environ.get("CASSANDRA_HOST", "127.0.0.1")
CASSANDRA_PORT = int(environ.get("CASSANDRA_PORT", "9044"))
KEYSPACE = "weather_monitoring"
TABLE = "historical_weather"

# =========================================================
# 2. MAIN PIPELINE FUNCTION
# =========================================================
def retrieve_weather(
    location_name,
    latitude,
    longitude,
    past_days=30
):
    mongo_client = None
    cluster = None
    session = None
    try:
        # -------------------------------------------------
        # A. VALIDATE INPUT
        # -------------------------------------------------
        location_name = location_name.strip()
        latitude = float(latitude)
        longitude = float(longitude)
        past_days = int(past_days)
        if not location_name:
            raise ValueError("Location name cannot be empty.")
        if not -90 <= latitude <= 90:
            raise ValueError("Latitude must be between -90 and 90.")
        if not -180 <= longitude <= 180:
            raise ValueError("Longitude must be between -180 and 180.")
        if not 1 <= past_days <= 30:
            raise ValueError("Historical period must be between 1 and 30 days.")
        location_id = (
            f"Lat_{latitude:.6f}_Lon_{longitude:.6f}"
        )
        print("\nLocation:", location_name)
        print("Location ID:", location_id)
        # -------------------------------------------------
        # B. RETRIEVE DATA FROM OPEN-METEO
        # -------------------------------------------------
        print("\nRetrieving weather data from Open-Meteo...")
        params = {
            "latitude": latitude,
            "longitude": longitude,
            "past_days": past_days,
            "forecast_days": 0,
            "hourly": ",".join(HOURLY_VARIABLES)
        }
        response = get_forecast(params)
        response.raise_for_status()
        weather_data = response.json()
        hourly = weather_data["hourly"]
        times = hourly["time"]
        temperatures = hourly["temperature_2m"]
        humidities = hourly["relative_humidity_2m"]
        wind_speeds = hourly["wind_speed_10m"]
        if not (
            len(times) ==
            len(temperatures) ==
            len(humidities) ==
            len(wind_speeds)
        ):
            raise ValueError("Weather arrays have different lengths.")
        if not times:
            raise ValueError("The API returned no hourly observations.")
        print("API retrieval successful!")
        print("Observations retrieved:", len(times))
        # -------------------------------------------------
        # C. STORE RAW DATA IN MONGODB
        # -------------------------------------------------
        print("\nConnecting to MongoDB...")
        mongo_client = MongoClient(
            MONGO_URL,
            serverSelectionTimeoutMS=5000
        )
        mongo_client.admin.command("ping")
        database = mongo_client["weather_db"]
        collection = database["historical_responses"]
        document = {
            "location_name": location_name,
            "location": location_id,
            "latitude": latitude,
            "longitude": longitude,
            "requested_days": past_days,
            "source": "Open-Meteo API",
            "ingestion_time": datetime.now(timezone.utc),
            "raw_response": weather_data
        }
        collection.update_one(
            {
                "location": location_id,
                "requested_days": past_days
            },
            {
                "$set": document
            },
            upsert=True
        )
        print("Raw API response stored in MongoDB!")
        # -------------------------------------------------
        # D. TRANSFORM THE HOURLY DATA
        # -------------------------------------------------
        print("\nTransforming hourly observations...")
        records = []
        for i in range(len(times)):
            record = {
                "location": location_id,
                "observation_time": datetime.fromisoformat(
                    times[i]
                ),
                "temperature": temperatures[i],
                "humidity": humidities[i],
                "wind_speed": wind_speeds[i]
            }
            records.append(record)
        print("Transformation successful!")
        print("Transformed records:", len(records))
        # -------------------------------------------------
        # E. CONNECT TO CASSANDRA
        # -------------------------------------------------
        print("\nConnecting to Cassandra...")
        cluster = Cluster(
            [CASSANDRA_HOST],
            port=CASSANDRA_PORT
        )
        session = cluster.connect(KEYSPACE)
        print("Cassandra connection successful!")
        # -------------------------------------------------
        # F. LOAD DATA INTO CASSANDRA
        # -------------------------------------------------
        print("\nLoading records into Cassandra...")
        insert_query = f"""
        INSERT INTO {TABLE}
        (
            location,
            observation_time,
            temperature,
            humidity,
            wind_speed
        )
        VALUES (?, ?, ?, ?, ?)
        """
        prepared_statement = session.prepare(insert_query)
        for record in records:
            session.execute(
                prepared_statement,
                (
                    record["location"],
                    record["observation_time"],
                    record["temperature"],
                    record["humidity"],
                    record["wind_speed"]
                )
            )
        print("Cassandra loading completed!")
        # -------------------------------------------------
        # G. VERIFY THE STORED RECORDS
        # -------------------------------------------------
        verification_query = """
        SELECT COUNT(*)
        FROM historical_weather
        WHERE location = %s
        """
        result = session.execute(
            verification_query,
            (location_id,)
        )
        total_records = result.one().count
        print("\nLocation verification completed!")
        print("Location:", location_name)
        print("Records submitted:", len(records))
        print("Total records for location:", total_records)
        return {
            "success": True,
            "location_name": location_name,
            "location_id": location_id,
            "latitude": latitude,
            "longitude": longitude,
            "requested_days": past_days,
            "records_submitted": len(records),
            "total_records": total_records,
            "first_observation": times[0],
            "last_observation": times[-1]
        }
    except Exception as e:
        print("\nWEATHER PIPELINE FAILED!")
        print("Error:", e)
        raise
    finally:
        if session is not None:
            session.shutdown()
        if cluster is not None:
            cluster.shutdown()
        if mongo_client is not None:
            mongo_client.close()

# =========================================================
# 3. OPTIONAL STANDALONE TEST
# =========================================================
if __name__ == "__main__":
    print("\nWEATHER PIPELINE STANDALONE TEST")
    name = input("Enter location name: ")
    latitude = input("Enter latitude: ")
    longitude = input("Enter longitude: ")
    days = input("Enter historical period (1-30 days): ")
    result = retrieve_weather(
        name,
        latitude,
        longitude,
        days
    )
    print("\nPIPELINE RESULT")
    print(result)
