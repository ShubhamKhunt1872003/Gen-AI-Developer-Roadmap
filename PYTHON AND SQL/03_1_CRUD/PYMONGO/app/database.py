import os
from typing import Annotated

from dotenv import load_dotenv
from fastapi import Depends
from pymongo import MongoClient
from pymongo.collection import Collection

load_dotenv()  # reads the .env file

MONGODB_URI = os.getenv("MONGODB_URI")
if not MONGODB_URI:
    raise RuntimeError("MONGODB_URI is missing. Copy .env.example to .env and fill it in.")

# One client for the whole app: it manages its own pool of connections.
client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=5000)
db = client[os.getenv("MONGODB_DB", "jobs_db")]


def get_jobs_collection() -> Collection:
    return db["jobs"]


JobsDep = Annotated[Collection, Depends(get_jobs_collection)]


# Test the connection with: python -m app.database
if __name__ == "__main__":
    client.admin.command("ping")
    print("Connected to MongoDB, database:", db.name)
