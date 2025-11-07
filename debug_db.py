"""Simple DB debug helper to run from PowerShell.

Usage (PowerShell):
  . .\.venv\Scripts\Activate.ps1
  # Set $env:MONGO_URI and $env:MONGO_DB in this shell (or create .env)
  .\.venv\Scripts\python.exe .\debug_db.py

The script prints server version, connected DB name, collection counts,
and connection host(s). It catches auth errors and prints a friendly message.
"""
from pprint import pprint
from pymongo.errors import OperationFailure, ConfigurationError

try:
    from db import mongo_connection
except Exception as e:
    print("Failed to import db.mongo_connection:", repr(e))
    raise

def run_check():
    try:
        client = mongo_connection.client
        # Trigger server info (this will raise on auth errors)
        ver = client.server_info().get('version')
        print("MongoDB server version:", ver)

        db = mongo_connection.get_db()
        print("Connected DB name:", db.name)

        names = db.list_collection_names()
        print("Collections:", names)
        for c in ['movies', 'users', 'ratings']:
            if c in names:
                print(f"  {c}:", db[c].count_documents({}))
            else:
                print(f"  {c}: (missing)")

        # Print client hosts/nodes for clarity
        try:
            nodes = getattr(client, 'nodes', None)
            if nodes:
                print('Client nodes:', nodes)
            else:
                # fallback: show topology description hosts if available
                desc = getattr(client, 'address', None)
                print('Client address:', desc)
        except Exception:
            pass

    except OperationFailure as e:
        print('AUTH ERROR:', e)
    except ConfigurationError as e:
        print('CONFIG ERROR:', e)
    except Exception as e:
        print('OTHER ERROR:', repr(e))

if __name__ == '__main__':
    run_check()
