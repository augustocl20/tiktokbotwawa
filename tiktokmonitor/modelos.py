"""Estructuras de datos compartidas por todos los módulos."""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum


@dataclass(frozen=True)
class Video:
    id: str
    perfil: str
    url: str
    descripcion: str
    vistas: int
    likes: int
    fecha_publicacion: datetime

    def antiguedad_horas(self, ahora: datetime) -> float:
        return (ahora - self.fecha_publicacion).total_seconds() / 3600


@dataclass(frozen=True)
class EstadisticasPerfil:
    promedio_vistas: float
    promedio_likes: float
    videos_analizados: int


class EstadoPerfil(Enum):
    ERROR = "error"                          # TikTok falló o no devolvió datos
    SIN_VIDEOS_RECIENTES = "sin_recientes"   # ningún video dentro de la ventana
    SIN_DATOS_SUFICIENTES = "sin_datos"      # pocos videos para calcular el promedio
    REVISADO = "revisado"                    # se evaluaron sus videos nuevos


@dataclass(frozen=True)
class ResultadoPerfil:
    perfil: str
    estado: EstadoPerfil
    nuevos_evaluados: int = 0   # videos nuevos que aún no se habían notificado
    notificados: int = 0        # alertas enviadas con éxito en esta corrida
