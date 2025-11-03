from datetime import datetime, timedelta
from typing import List, Tuple

from sqlmodel import select, Session

from back.api.models.common import Measurement
from back.api.repository.common_rep import get_session


def average_weight_last_30_days(cow_id: int, ref_date: datetime) -> float:
    """
    Calcula el peso medio de los últimos 30 días (incluido ref_date).
    Si no hay datos, devuelve 0.0.
    """
    start = ref_date - timedelta(days=30)
    with get_session() as s:
        stmt = (
            select(Measurement.value)
            .where(
                Measurement.cow_id == cow_id,
                Measurement.sensor_type == "weight",
                Measurement.ts >= start,
                Measurement.ts <= ref_date,
                )
        )
        values = s.exec(stmt).all()
        if not values:
            return 0.0
        return sum(values) / len(values)


def possible_illness(cow_id: int, ref_date: datetime) -> bool:
    """
    Regla simple de detección:
    - Si el peso actual es < 85 % del promedio de los últimos 30 días → posible enfermedad.
    - O si la producción de leche del día es < 30 % del promedio de los últimos 30 días.
    """
    with get_session() as s:
        # peso actual
        latest_weight = (
            s.exec(
                select(Measurement.value)
                .where(
                    Measurement.cow_id == cow_id,
                    Measurement.sensor_type == "weight",
                    )
                .order_by(Measurement.ts.desc())
                .limit(1)
            )
        ).first()

        # leche actual del día (última medición del día)
        start_day = datetime(ref_date.year, ref_date.month, ref_date.day)
        end_day = start_day + timedelta(days=1)

        latest_milk = (
            s.exec(
                select(Measurement.value)
                .where(
                    Measurement.cow_id == cow_id,
                    Measurement.sensor_type == "milk",
                    Measurement.ts >= start_day,
                    Measurement.ts < end_day,
                    )
                .order_by(Measurement.ts.desc())
                .limit(1)
            )
        ).first()

        # promedios de 30 días
        avg_weight = average_weight_last_30_days(cow_id, ref_date)

        # promedio de leche (30 días)
        start_30 = ref_date - timedelta(days=30)
        milk_vals = s.exec(
            select(Measurement.value)
            .where(
                Measurement.cow_id == cow_id,
                Measurement.sensor_type == "milk",
                Measurement.ts >= start_30,
                Measurement.ts <= ref_date,
                )
        ).all()
        avg_milk = sum(milk_vals) / len(milk_vals) if milk_vals else 0.0

        # reglas
        weight_flag = (
                latest_weight is not None
                and avg_weight > 0
                and latest_weight < 0.85 * avg_weight
        )
        milk_flag = (
                latest_milk is not None
                and avg_milk > 0
                and latest_milk < 0.30 * avg_milk
        )
        return weight_flag or milk_flag
