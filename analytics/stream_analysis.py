from db.mongo_connection import get_collection
from datetime import datetime, timedelta
import pandas as pd


def top_n_by_avg_rating(n=5, minutes: int = None):
    """Return top-n movies by average rating. If `minutes` is provided, restrict to last `minutes` minutes."""
    col = get_collection('ratings')
    query = {}
    if minutes is not None:
        query['timestamp'] = {'$gte': datetime.utcnow() - timedelta(minutes=minutes)}

    pipeline = [
        {'$match': query} if query else {'$match': {}},
        {'$group': {'_id': '$movieId', 'avgRating': {'$avg': '$rating'}, 'count': {'$sum': 1}}},
        {'$sort': {'avgRating': -1, 'count': -1}},
        {'$limit': n}
    ]
    return list(col.aggregate(pipeline))


def most_active_users(minutes: int = 10, n: int = 5):
    since = datetime.utcnow() - timedelta(minutes=minutes)
    pipeline = [
        {'$match': {'timestamp': {'$gte': since}}},
        {'$group': {'_id': '$userId', 'count': {'$sum': 1}}},
        {'$sort': {'count': -1}},
        {'$limit': n}
    ]
    return list(get_collection('ratings').aggregate(pipeline))


def rating_counts_over_time(window_minutes: int = 10, interval_seconds: int = 30):
    """Return a pandas Series indexed by time-bin for the last `window_minutes` minutes.

    This function pulls recent events into memory and resamples them.
    """
    since = datetime.utcnow() - timedelta(minutes=window_minutes)
    docs = list(get_collection('ratings').find({'timestamp': {'$gte': since}}, {'timestamp': 1}))

    if not docs:
        return pd.Series(dtype=int)

    # Build DataFrame robustly: some documents may omit `timestamp` or have different shapes
    df = pd.DataFrame(docs)
    if 'timestamp' not in df.columns:
        # try to extract timestamp-like values from docs
        timestamps = [d.get('timestamp') or d.get('time') or d.get('created_at') for d in docs]
        if not any(timestamps):
            return pd.Series(dtype=int)
        df = pd.DataFrame({'timestamp': timestamps})

    # Convert to pandas datetime (handles python datetime, ISO strings, or bson types)
    try:
        df['timestamp'] = pd.to_datetime(df['timestamp'])
    except Exception:
        # fallback: coerce errors to NaT and drop
        df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
        df = df.dropna(subset=['timestamp'])

    if df.empty:
        return pd.Series(dtype=int)

    df.set_index('timestamp', inplace=True)
    # resample
    rule = f"{interval_seconds}s"
    try:
        counts = df['timestamp'].resample(rule).count()
    except Exception:
        # if resample fails for any reason, return empty series
        return pd.Series(dtype=int)
    return counts


if __name__ == '__main__':
    print('Analytics module loaded')
