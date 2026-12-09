"""Conversión de fechas a la hora local configurada."""

from datetime import datetime, timedelta, timezone

from . import config


def a_hora_local(fecha: datetime) -> datetime:
    return fecha.astimezone(timezone(timedelta(hours=config.ZONA_HORARIA_HORAS)))
