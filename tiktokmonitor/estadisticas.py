"""Lógica pura de análisis (sin red ni base de datos, fácil de testear)."""

from datetime import datetime
from statistics import mean

from . import config
from .modelos import EstadisticasPerfil, Video


def videos_nuevos(videos: list[Video], ahora: datetime) -> list[Video]:
    return [v for v in videos if v.antiguedad_horas(ahora) <= config.VENTANA_RECIENTE_HORAS]


def calcular_estadisticas(videos: list[Video], ahora: datetime) -> EstadisticasPerfil | None:
    """
    Promedio de vistas y likes usando solo videos con edad suficiente, porque un
    video recién subido aún no acumuló sus números y bajaría el promedio.

    Se prueba con la edad más exigente primero (EDADES_BASE_HORAS) y, si no hay
    suficientes videos, se relaja. Así los perfiles que suben mucho contenido
    siguen teniendo un promedio. Devuelve None solo si ni así alcanzan.
    """
    for edad_minima in config.EDADES_BASE_HORAS:
        base = [v for v in videos if v.antiguedad_horas(ahora) > edad_minima]
        if len(base) >= config.MIN_VIDEOS_BASE:
            return EstadisticasPerfil(
                promedio_vistas=mean(v.vistas for v in base),
                promedio_likes=mean(v.likes for v in base),
                videos_analizados=len(base),
            )
    return None


def multiplos(video: Video, stats: EstadisticasPerfil) -> tuple[float, float]:
    """Cuántas veces supera el video el promedio del perfil: (vistas, likes)."""
    vistas_x = video.vistas / stats.promedio_vistas if stats.promedio_vistas else 0.0
    likes_x = video.likes / stats.promedio_likes if stats.promedio_likes else 0.0
    return vistas_x, likes_x


def es_relevante(video: Video, stats: EstadisticasPerfil) -> bool:
    return max(multiplos(video, stats)) >= config.FACTOR_RELEVANTE
