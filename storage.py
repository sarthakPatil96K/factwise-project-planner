import json, os, threading
from pathlib import Path
BASE_DIR = Path(__file__).resolve().parent
DB_DIR = BASE_DIR / 'db'
DB_FILE = DB_DIR / 'data.json'
_LOCK = threading.RLock()
EMPTY = {'users': {}, 'teams': {}, 'boards': {}, 'tasks': {}}
def read_data():
    with _LOCK:
        DB_DIR.mkdir(parents=True, exist_ok=True)
        if not DB_FILE.exists(): return json.loads(json.dumps(EMPTY))
        with DB_FILE.open(encoding='utf-8') as f: data = json.load(f)
        for k in EMPTY: data.setdefault(k, {})
        return data
def write_data(data):
    with _LOCK:
        DB_DIR.mkdir(parents=True, exist_ok=True); tmp = DB_FILE.with_suffix('.tmp')
        with tmp.open('w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False); f.flush(); os.fsync(f.fileno())
        os.replace(tmp, DB_FILE)
