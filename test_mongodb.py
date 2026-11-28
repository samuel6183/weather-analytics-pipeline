from pymongo import MongoClient
from weather_pipeline import MONGO_URL
client = MongoClient(
    MONGO_URL,
    serverSelectionTimeoutMS=5000
)
try:
    client.admin.command("ping")
    print("MongoDB connection successful!")
    print("Databases:", client.list_database_names())
finally:
    client.close()
