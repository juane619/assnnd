import json
from pathlib import Path
from typing import Literal

import pandas as pd
import httpx

BASE_URL = "http://127.0.0.1:8000"


def _post(url: str, payload: dict) -> dict:
    """Wrapper que lanza excepción si el request falla."""
    resp = httpx.post(url, json=payload, timeout=10.0)
    resp.raise_for_status()
    return resp.json()


def load_sensors(parquet_path: Path) -> None:
    """
    Crea los sensores en la API.
    El parquet tiene dos columnas:
        sensor_id (UUID string)   unit (kg | L)
    """
    df = pd.read_parquet(parquet_path)
    for row in df.itertuples(index=False):
        payload = {"id": int(row.id), "unit": str(row.unit)}
        _post(f"{BASE_URL}/sensors/{payload['id']}", payload)

def load_cows(parquet_path: Path) -> None:
    """Crea las vacas a partir de `cow.parquet`."""
    df = pd.read_parquet(parquet_path)
    for row in df.itertuples(index=False):
        payload = {
            "id": str(row.id),
            "name": str(row.name),
            "birthdate": str(row.birthdate),  # ISO‑8601
        }
        _post(f"{BASE_URL}/cows/{payload['id']}", payload)


def load_measurements(parquet_path: Path) -> None:
    """
    Envía cada registro a:
        POST /cows/{cow_id}/sensor
    El parquet tiene:
        sensor_id, cow_id, timestamp, value
    """
    df = pd.read_parquet(parquet_path)
    for row in df.itertuples(index=False):
        payload = {
            "sensor_id": str(row.sensor_id),
            "cow_id": int(row.cow_id),
            "ts": str(row.timestamp),   # ISO‑8601
            "value": float(row.value),
        }
        _post(f"{BASE_URL}/cows/{payload['cow_id']}/sensor", payload)


def run_all(data_dir: Path = Path("../resources/cows")) -> None:
    """Orden correcto: sensores → vacas → mediciones."""
    load_cows(data_dir / "cows.parquet")
    # load_sensors(data_dir / "sensors.parquet")
    # load_measurements(data_dir / "measurements.parquet")
    print("✅  Simulación completada")
