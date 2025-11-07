import random
import time
from datetime import datetime
from db.mongo_connection import get_collection


def stream_generator(user_ids, movie_ids, pause=3):
    """Yield a random rating event every `pause` seconds."""
    while True:
        yield {
            "userId": random.choice(user_ids),
            "movieId": random.choice(movie_ids),
            "rating": round(random.uniform(1, 5), 1),
            "timestamp": datetime.utcnow()
        }
        time.sleep(pause)


def start_stream(pause=3):
    users = [u['userId'] for u in get_collection('users').find({}, {'userId': 1})]
    movies = [m['movieId'] for m in get_collection('movies').find({}, {'movieId': 1})]
    if not users or not movies:
        print("No users or movies found in DB. Load data first.")
        import random
        import time
        import argparse
        from datetime import datetime
        from db.mongo_connection import get_collection


        def stream_generator(user_ids, movie_ids, pause=3, count=None):
            """Yield a random rating event every `pause` seconds. If `count` is set, generate that many events."""
            produced = 0
            while True:
                event = {
                    "userId": random.choice(user_ids),
                    "movieId": random.choice(movie_ids),
                    "rating": round(random.uniform(1, 5), 1),
                    "timestamp": datetime.utcnow()
                }
                yield event
                produced += 1
                if count is not None and produced >= count:
                    break
                time.sleep(pause)


        def start_stream(pause=3, count=None):
            users = [u['userId'] for u in get_collection('users').find({}, {'userId': 1})]
            movies = [m['movieId'] for m in get_collection('movies').find({}, {'movieId': 1})]
            if not users or not movies:
                print("No users or movies found in DB. Load data first.")
                return

            gen = stream_generator(users, movies, pause=pause, count=count)
            for event in gen:
                # ensure timestamp is a python datetime (it already is), then insert
                get_collection('ratings').insert_one(event)
                print(f"Inserted event: {event}")


        def parse_args():
            parser = argparse.ArgumentParser(description='Stream simulator for movie ratings')
            parser.add_argument('--pause', type=float, default=3.0, help='Seconds between events')
            parser.add_argument('--count', type=int, default=None, help='Number of events to produce (default: infinite)')
            return parser.parse_args()


        if __name__ == '__main__':
            args = parse_args()
            try:
                start_stream(pause=args.pause, count=args.count)
            except KeyboardInterrupt:
                print('Stream simulator stopped by user')
