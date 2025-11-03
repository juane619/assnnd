from pathlib import Path
import sqlite3

BASE_DIR = Path(__file__).resolve().parents[3]          # proyecto raíz
DB_FILE = BASE_DIR / "farm.sqlite"   # <-- archivo que usarás siempre

def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_FILE))
    conn.row_factory = sqlite3.Row
    return conn