from datetime import datetime

from pydantic import BaseModel, Field, validator, field_validator

from back.api.models.common import Cow, Measurement, Sensor
from fastapi import APIRouter, HTTPException, status
from typing import Optional

from back.api.repository.common_rep import (
    create_cow,
    get_cow,
    add_measurement,
    create_sensor, get_sensor, get_cow_by_external_id, get_latest_measurements,
)
from back.api.service.common_serv import possible_illness

router = APIRouter()


@router.post(
    "/cows/{cow_id}",
    response_model=Cow,
    status_code=status.HTTP_201_CREATED,
)
def create_cow_endpoint(cow_id: str, payload: Cow):
    """A POST request to /cows/{id} should create a new cow in your backend"""
    if cow_id != payload.cow_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El ID de la URL y el del cuerpo deben ser iguales",
        )
    return create_cow(payload)


@router.get("/cows/{cow_id}", response_model=Cow)
def get_cow_endpoint(cow_id: str):
    """A GET request to /cows/{id} should fetch the cow’s details and the latest sensor data record"""
    cow = get_cow(cow_id)
    if not cow:
        raise HTTPException(status_code=404, detail="Cow not found")
    # Añadimos información extra (últimas mediciones y flag de enfermedad)
    latest = get_latest_measurements(cow_id)
    cow_dict = cow.dict()
    cow_dict["latest_measurements"] = [m.dict() for m in latest]
    cow_dict["possible_ill"] = possible_illness(cow_id, datetime.utcnow())
    return cow_dict


@router.post(
    "/sensors/{sensor_id}",
    status_code=status.HTTP_201_CREATED,
    response_model=dict,
)
def post_sensor(sensor_id: str, payload: dict):
    """
    payload = {"id": "<uuid>", "unit": "kg" | "L"}
    """
    if sensor_id != payload.get("id"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El ID de la URL y el del cuerpo deben coincidir",
        )
    sensor = create_sensor(sensor_id=payload["id"], unit=payload["unit"])
    return {"sensor_id": sensor.sensor_id, "unit": sensor.unit}

import math
class MeasurementCreate(BaseModel):
    sensor_id: str = Field(..., description="UUID del sensor")
    cow_id: str = Field(..., description="ID externo de la vaca")
    ts: datetime = Field(..., description="Marca temporal (ISO-8601)")
    value: float = Field(..., description="Valor medido (float > 0)")

    @field_validator("sensor_id", "cow_id")
    def not_blank(cls, v: str, field):
        if not v or not v.strip():
            raise ValueError(f"{field.name} cannot be empty or blank")
        return v.strip()

    @field_validator("value")
    def value_must_be_valid(cls, v):
        if v is None:
            raise ValueError("value cannot be null or None")

        if not isinstance(v, (int, float)):
            raise ValueError(f"value must be a number, got {type(v).__name__}")

        if math.isnan(v):
            raise ValueError("value cannot be NaN (Not a Number)")

        if math.isinf(v):
            raise ValueError("value cannot be infinite")

        # if v <= 0:
        #     raise ValueError("value must be greater than 0")

        return float(v)



@router.post(
    "/cows/{cow_id}/sensor",
    status_code=status.HTTP_201_CREATED,
    response_model=dict,
)
def post_measurement(cow_id: str, payload: MeasurementCreate):
    """
    payload = {
        "sensor_id": "<uuid>",
        "cow_id": "<string>",          # debe coincidir con la URL
        "ts": "2025-10-29T08:00:00",   # ISO‑8601
        "value": 550.08
    }
    """
    if payload.cow_id != cow_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="cow_id del payload no coincide con la URL",
        )
    # Validamos existencia de la vaca y del sensor
    if not get_cow_by_external_id(cow_id):
        raise HTTPException(status_code=404, detail="Cow not found")
    if not get_sensor(payload.sensor_id):
        raise HTTPException(status_code=404, detail="Sensor not found")

    try:
        meas = add_measurement(
            sensor_id=payload.sensor_id,
            cow_id=cow_id,
            ts=payload.ts.isoformat(sep="T"),  # datetime → ISO-8601 string
            value=float(payload.value),         # garantizado > 0 por Pydantic
        )
        return {
            "measurement_id": meas.fact_key,
            "value": meas.value,
            "ts": meas.timestamp.isoformat(sep="T"),
            "cow_id": cow_id,
            "sensor_id": payload.sensor_id,
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))



@router.get("/cows/{cow_id}", response_model=dict)
def get_cow_details(cow_id: str, date: Optional[str] = None):
    """
    - Si se pasa `date=YYYY‑MM‑DD` devuelve los datos de esa fecha.
    - Si no se pasa `date` devuelve la última información disponible.
    """
    cow = get_cow_by_external_id(cow_id)
    if not cow:
        raise HTTPException(status_code=404, detail="Cow not found")

    # --------------------------------------------------------------
    # Consultas a las vistas (las vistas usan cow_key internamente)
    # --------------------------------------------------------------
    from back.core.db import get_conn
    conn = get_conn()
    cur = conn.cursor()

    if date:
        # datos de una fecha concreta
        cur.execute(
            """
            SELECT
                md.milk_liters,
                wl.weight_current,
                wa.weight_30d_avg,
                ill.possible_ill
            FROM DimCows c
                     LEFT JOIN V_MilkDaily md   ON c.cow_id = md.cow_id   AND md.date = ?
                     LEFT JOIN V_WeightLatest wl ON c.cow_id = wl.cow_id
                     LEFT JOIN V_Weight30dAvg wa ON c.cow_id = wa.cow_id AND wa.date = ?
                     LEFT JOIN V_PossibleIll ill ON c.cow_id = ill.cow_id AND ill.date = ?
            WHERE c.cow_id = ?
            """,
            (date, date, date, cow_id),
        )
    else:
        # última información disponible (último día con datos)
        cur.execute(
            """
            SELECT
                md.milk_liters,
                wl.weight_current,
                wa.weight_30d_avg,
                ill.possible_ill
            FROM DimCows c
                     LEFT JOIN V_MilkDaily md   ON c.cow_id = md.cow_id
                     LEFT JOIN V_WeightLatest wl ON c.cow_id = wl.cow_id
                     LEFT JOIN V_Weight30dAvg wa ON c.cow_id = wa.cow_id
                     LEFT JOIN V_PossibleIll ill ON c.cow_id = ill.cow_id
            WHERE c.cow_id = ?
            ORDER BY md.date DESC, wl.timestamp DESC
                LIMIT 1
            """,
            (cow_id,),
        )
    row = cur.fetchone()
    conn.close()

    response = {
        "cow": {
            "cow_id": cow.cow_id,
            "name": cow.name,
            "birthdate": cow.birthdate,
        },
        "latest_measurements": {
            "milk_total_liters": row["milk_liters"] if row else None,
            "weight_current_kg": row["weight_current"] if row else None,
            "weight_30d_avg_kg": row["weight_30d_avg"] if row else None,
        },
        "possible_ill": bool(row["possible_ill"]) if row else False,
    }
    return response