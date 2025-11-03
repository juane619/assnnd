from contextlib import contextmanager
from typing import Generator, List, Optional
from sqlmodel import Session, select, create_engine

from back.api.models.common import Cow, Measurement, Sensor, DimDate, SensorType
from db.db import DB_FILE

# ----------------------------------------------------------------------
# DATABASE CONFIG
# ----------------------------------------------------------------------
# Using SQLite. Testing purpose

DATABASE_URL = f"sqlite:///{DB_FILE}"
engine = create_engine(DATABASE_URL, echo=False)



@contextmanager
def get_session() -> Generator[Session, None, None]:
    """Context manager open/close session automatically."""
    with Session(engine) as session:
        yield session


# ----------------------------------------------------------------------
# CRUD
# ----------------------------------------------------------------------
def create_cow(cow: Cow) -> Cow:
    with get_session() as s:
        s.add(cow)
        s.commit()
        s.refresh(cow)
        return cow


def get_cow_by_external_id(cow_id: str) -> Optional[Cow]:
    with get_session() as s:
        stmt = select(Cow).where(Cow.cow_id == cow_id)
        return s.exec(stmt).first()


def get_cow(cow_id: str) -> Optional[Cow]:
    with get_session() as s:
        return s.get(Cow, cow_id)

# ----------------------------------------------------------------------
# CRUD para Sensor (sin cambios, sensor_id sigue siendo string)
# ----------------------------------------------------------------------
def create_sensor(sensor_id: str, unit: str) -> Sensor:
    sensor_type = "weight" if unit == "kg" else "milk"
    with get_session() as s:
        sensor = Sensor(sensor_id=sensor_id, unit=unit, sensor_type=sensor_type)
        s.add(sensor)
        s.commit()
        s.refresh(sensor)
        return sensor


def get_sensor(sensor_id: str) -> Optional[Sensor]:
    with get_session() as s:
        return s.get(Sensor, sensor_id)


# ----------------------------------------------------------------------
# Inserción de mediciones (FactMeasurements)
# ----------------------------------------------------------------------
def add_measurement(
        sensor_id: str,
        cow_id: str,
        ts: str,
        value: float,
) -> Measurement:

    with get_session() as s:
        cow = s.exec(select(Cow).where(Cow.cow_id == cow_id)).first()
        if not cow:
            raise ValueError(f"Cow {cow_id} not found")
        sensor = s.get(Sensor, sensor_id)
        if not sensor:
            raise ValueError(f"Sensor {sensor_id} not found")

        date_str = ts.split("T")[0]  # YYYY‑MM‑DD
        date_row = s.exec(select(DimDate).where(DimDate.date == date_str)).first()
        from datetime import datetime

        if not date_row:

            d = datetime.fromisoformat(ts)
            date_row = DimDate(
                date=date_str,
                year=d.year,
                month=d.month,
                day=d.day,
                day_of_week=d.isoweekday(),
                is_weekend=1 if d.isoweekday() in (6, 7) else 0,
            )
            s.add(date_row)
            s.commit()
            s.refresh(date_row)

        meas = Measurement(
            cow_id=cow.cow_id,
            sensor_id=sensor.sensor_id,
            date_key=date_row.date_key,
            timestamp=datetime.fromisoformat(ts.replace("T", " ")),
            value=value,
        )
        s.add(meas)
        s.commit()
        s.refresh(meas)
        return meas


def get_latest_measurements(cow_id: int) -> List[Measurement]:
    """
    Devuelve la última medición de cada tipo (milk / weight) para la vaca.
    """
    with get_session() as s:
        stmt = (
            select(Measurement)
            .where(Measurement.cow_id == cow_id)
            .order_by(Measurement.ts.desc())
        )
        rows = s.exec(stmt).all()

        latest_by_type: dict[SensorType, Measurement] = {}
        for m in rows:
            sensor = s.get(Sensor, m.sensor_id)
            sensor_type: SensorType = "milk" if sensor.unit == "L" else "weight"
            if sensor_type not in latest_by_type:
                latest_by_type[sensor_type] = m
        return list(latest_by_type.values())