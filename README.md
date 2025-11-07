# Movie Recommendation & Streaming Analytics (MongoDB + Python)

This demo shows a simple movie recommendation system with simulated streaming ratings and a Streamlit dashboard.

## What you'll find

- `app.py` - Streamlit dashboard showing recommendations and streaming analytics
- `db/mongo_connection.py` - MongoDB connection helper
- `models/recommender.py` - Simple user-based collaborative filtering using cosine similarity
- `stream/stream_simulator.py` - Simulates live rating events (insert into MongoDB)
- `analytics/stream_analysis.py` - Aggregation queries for trending movies and activity
- `data/` - sample CSVs (`movies.csv`, `users.csv`, `ratings.csv`)
- `data_loader.py` - script to load CSVs into MongoDB
- `requirements.txt` - Python dependencies

## Setup

1. Start MongoDB locally (default: `mongodb://localhost:27017`) or set `MONGO_URI` env var. You can place a `.env` file at the project root with a line like:

```cd 'C:\Users\Roshan\Downloads\allAboutCoding\movie recomdation system\movie_recommendation'
. .\.venv\Scripts\Activate.ps1
.\.venv\Scripts\python.exe .\debug_db.py
MONGO_URI=mongodb+srv://username:password@cluster0..../
```
(The repository includes `.env` in `.gitignore` so you don't accidentally commit credentials.)
2. Create a virtualenv and install dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

3. Load sample data into MongoDB:

```powershell
python data_loader.py
```

4. Run the stream simulator in a separate terminal to insert live rating events:

```powershell
python stream\stream_simulator.py
```

5. Start the Streamlit dashboard:

```powershell
streamlit run app.py
```

Open the browser URL printed by Streamlit. Use the sidebar to select a user and click "Get Recommendations". Refresh to see analytics update after new events arrive from the simulator.

## Notes & Next steps

- The recommender is a small demo (user-based CF). For production, consider matrix factorization (Surprise, LightFM) and online/updating models.
- The stream simulator is basic; you can extend it to use Kafka or change event rates.
- The dashboard uses manual refresh; you can wire an auto-refresh mechanism or use websockets for push updates.

### MongoDB URI / credentials

By default this project reads the connection string from the `MONGO_URI` environment variable. If `MONGO_URI` is not set, the code currently falls back to a provided MongoDB Atlas URI (for your convenience). For security in real projects you should NOT commit credentials into source control; instead set `MONGO_URI` in your shell, CI/CD secrets, or a secrets manager.

Example (PowerShell):

```powershell
$env:MONGO_URI = '[your://connection_string](mongodb+srv://roshangawade160_db_user:Ni4INNj98hTqgXIt@cluster0.rpt9maw.mongodb.net/)'
```

Then run the loader/app as shown above.

## License

MIT

---

## Deploying to Render

This repository includes a `render.yaml` that defines two services:

- `movie-recommendation-web` — the Streamlit web app (uses `streamlit run app.py` and binds to `$PORT`).
- `movie-simulator-worker` — an optional background worker that runs the simulator (`python -m stream.stream_simulator --pause 3`).

Before deploying:

- Make sure `requirements.txt` includes all dependencies (this repo includes `dnspython` for MongoDB SRV support).
- Do NOT commit credentials; instead set `MONGO_URI` and `MONGO_DB` in Render's Environment → Environment Variables for each service.

Quick deploy steps:

1. Push this repo to GitHub.
2. In Render: New → Import from GitHub → select this repository.
3. Render will detect `render.yaml` and create the two services or you can create a Web Service and a Background Worker manually and point them at the same repo/branch.
4. Add the following environment variables on each service (in Render dashboard):
	- `MONGO_URI` = mongodb+srv://<USER>:<ENCODED_PASSWORD>@... (URL-encode password)
	- `MONGO_DB` = movie_recommendation
5. Deploy. After the web service is up, open the web URL, then start the worker (or run the simulator locally) to produce live rating events.

Security note: For demos it's acceptable to allow Atlas access from anywhere (0.0.0.0/0) temporarily; for production use a private endpoint or whitelist Render's outbound IPs if available.
