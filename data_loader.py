import pandas as pd
from db.mongo_connection import get_collection
from datetime import datetime


def load_csvs(movies_path='data/movies.csv', users_path='data/users.csv', ratings_path='data/ratings.csv'):
    movies = pd.read_csv(movies_path)
    users = pd.read_csv(users_path)
    ratings = pd.read_csv(ratings_path)

    # transform genres into lists
    if 'genre' in movies.columns:
        movies['genre'] = movies['genre'].fillna('').apply(lambda s: s.split('|') if s else [])

    # convert timestamp to python datetimes
    if 'timestamp' in ratings.columns:
        ratings['timestamp'] = pd.to_datetime(ratings['timestamp'])
        # convert pandas Timestamp to python datetime for pymongo compatibility
        ratings['timestamp'] = ratings['timestamp'].apply(lambda ts: ts.to_pydatetime() if hasattr(ts, 'to_pydatetime') else ts)
    else:
        ratings['timestamp'] = datetime.utcnow()

    # drop existing collections to avoid duplicates (optional)
    get_collection('movies').delete_many({})
    get_collection('users').delete_many({})
    get_collection('ratings').delete_many({})

    # insert
    get_collection('movies').insert_many(movies.to_dict('records'))
    get_collection('users').insert_many(users.to_dict('records'))
    # ratings need timestamp as python datetime
    ratings_records = ratings.to_dict('records')
    # ensure any remaining Timestamp-like objects are converted
    for r in ratings_records:
        ts = r.get('timestamp')
        if hasattr(ts, 'to_pydatetime'):
            r['timestamp'] = ts.to_pydatetime()
    get_collection('ratings').insert_many(ratings_records)

    print('Loaded sample data into MongoDB')


if __name__ == '__main__':
    load_csvs()
