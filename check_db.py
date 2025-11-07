from db import mongo_connection
from pprint import pprint

client = mongo_connection.client
db = mongo_connection.get_db()

print("Client server info:", client.server_info().get('version'))
print("DB name:", db.name)
print("Collections:", db.list_collection_names())

for c in ['movies', 'users', 'ratings']:
    if c in db.list_collection_names():
        cnt = db[c].count_documents({})
        print(f"{c}: {cnt}")
        if cnt > 0:
            print(" Sample doc:")
            pprint(db[c].find_one())
    else:
        print(f"{c}: (missing)")
