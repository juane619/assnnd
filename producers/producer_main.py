from datetime import datetime

import httpx
import pandas as pd
import sqlite3
from pathlib import Path

from httpx import HTTPStatusError

DB_PATH = Path(__file__).resolve().parents[1] / "farm.sqlite"

def get_conn():
    """Devuelve una conexión SQLite (autocommit = True)."""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row   # para acceder a columnas por nombre
    return conn

BASE_URL = "http://127.0.0.1:8000"


def _post(url: str, payload: dict):
    resp = httpx.post(url, json=payload, timeout=10.0)
    resp.raise_for_status()
    return resp.json()


def run():
    # with open(Path(__file__).resolve().parents[0] / "dwh_schema.sql", "r") as f:
    #     get_conn().executescript(f.read())

    raw_dir = Path(__file__).resolve().parents[1] / "resources" / "cows"

    # Load sensors
    # sensors = pd.read_parquet(raw_dir / "sensors.parquet")
    # for row in sensors.itertuples(index=False):
    #     payload = {"id": str(row.id), "unit": str(row.unit)}
    #     _post(f"{BASE_URL}/sensors/{payload['id']}", payload)
    #
    # # Load cows
    # cows = pd.read_parquet(raw_dir / "cows.parquet")
    # for row in cows.itertuples(index=False):
    #     payload = {
    #         "cow_id": str(row.id),
    #         "name": str(row.name),
    #         "birthdate": str(row.birthdate)[:10],   # YYYY‑MM‑DD
    #     }
    #     _post(f"{BASE_URL}/cows/{payload['cow_id']}", payload)

    # Enviar mediciones (una petición por fila)
    meas = pd.read_parquet(raw_dir / "measurements.parquet")
    for row in meas.itertuples(index=False):
        ts_iso = datetime.fromtimestamp(row.timestamp).strftime("%Y-%m-%dT%H:%M:%S")

        payload = {
            "sensor_id": str(row.sensor_id),
            "cow_id": str(row.cow_id),
            "ts": ts_iso,   # ISO‑8601
            "value": row.value,
        }
        try:
            print(f"value: {payload["value"]}")
            if str(payload["value"]).lower() == 'nan':
                payload["value"] = 'nan'
                print("ERROR HERE 2")
            _post(f"{BASE_URL}/cows/{payload['cow_id']}/sensor", payload)
        except HTTPStatusError:
            print("ERROR HERE")

    print("✅  Simulación completada – todos los registros enviados a la API")


if __name__ == "__main__":
    run()