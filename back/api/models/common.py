from datetime import datetime
from typing import Literal, Optional

from sqlmodel import Field, SQLModel

SensorType = Literal["milk", "weight"]


class Cow(SQLModel, table=True):
    """Cow entity."""

    __tablename__ = "DimCows"

    cow_id: str = Field(primary_key=True)
    name: str = Field(index=True)
    birthdate: str = Field(index=False)


class Sensor(SQLModel, table=True):
    """Tabla `sensor` (id UUID, unit)."""

    __tablename__ = "DimSensors"

    sensor_id: str = Field(
        primary_key=True,
        max_length=52,
    )
    unit: str = Field(
        max_length=2,
    )
    sensor_type: str = Field()


class Measurement(SQLModel, table=True):
    """
    Tabla `measurements` (sensor_id, cow_id, timestamp, value).
    El tipo de sensor (milk/weight) se infiere a partir de `sensor.unit`.
    """

    __tablename__ = "FactMeasurements"

    fact_key: Optional[int] = Field(default=None, primary_key=True)
    sensor_id: str = Field(
        foreign_key="DimSensors.sensor_id",
        index=True
    )
    date_key: int = Field()
    cow_id: int = Field(
        foreign_key="DimCows.cow_id",
        index=True
    )
    timestamp: datetime = Field(default_factory=datetime.utcnow, index=True)
    value: float = Field()



class DimDate(SQLModel, table=True):
    """
    DimDate – tabla de fechas para permitir particionado y
    consultas analíticas (year, month, day, weekday, weekend).
    """
    date_key: Optional[int] = Field(
        default=None, primary_key=True
    )
    date: str = Field(
        index=True, unique=True
    )
    year: int = Field()
    month: int = Field()
    day: int = Field()
    day_of_week: int = Field(

    )
    is_weekend: int = Field(

    )