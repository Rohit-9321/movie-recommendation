import os
from pymongo import MongoClient
from pathlib import Path
try:
    # optional: load environment variables from a .env file if present
    from dotenv import load_dotenv
    dotenv_path = Path(__file__).resolve().parent.parent / '.env'
    if dotenv_path.exists():
        load_dotenv(dotenv_path)
except Exception:
    # python-dotenv is optional; if not installed, environment vars must be set externally
    pass


# Read MONGO_URI from environment. Prefer to set this externally (do NOT commit secrets).
# If not provided, default to localhost for local development.
MONGO_URI = os.getenv("MONGO_URI", "mongodb+srv://roshangawade160_db_user:Ni4INNj98hTqgXIt@cluster0.rpt9maw.mongodb.net/")
DB_NAME = os.getenv("MONGO_DB", "movie_recommendation")

client = MongoClient(MONGO_URI)
db = client[DB_NAME]


def get_db():
    """Return the database instance."""
    return db


def get_collection(name: str):
    """Return a collection by name."""
    return db[name]


if __name__ == '__main__':
    print("Connected to MongoDB at", MONGO_URI)
    print("Using database:", DB_NAME)
