"""Envío de mensajes de texto al grupo de Telegram."""

import html

import requests

from . import config
from .modelos import EstadisticasPerfil, EstadoPerfil, ResultadoPerfil, Video
from .tiempo import a_hora_local

LIMITE_TRANSCRIPCION = 3000   # caracteres por mensaje (Telegram admite 4096 en total)


def _armar_texto(video: Video, stats: EstadisticasPerfil | None) -> str:
    """Con `stats` (modo "solo relevantes") compara contra el promedio del perfil; sin ellas, muestra los números tal cual."""
    descripcion = html.escape(video.descripcion)
    if len(descripcion) > 300:
        descripcion = descripcion[:297] + "..."

    if stats is None:
        titulo = "🆕 <b>Nuevo video de @{}</b>".format(html.escape(video.perfil))
        metricas = f"👁 {video.vistas:,} vistas\n❤️ {video.likes:,} likes"
    else:
        vistas_x = video.vistas / stats.promedio_vistas if stats.promedio_vistas else 0
        likes_x = video.likes / stats.promedio_likes if stats.promedio_likes else 0
        titulo = "🔥 <b>Video relevante de @{}</b>".format(html.escape(video.perfil))
        metricas = (
            f"👁 {video.vistas:,} vistas ({vistas_x:.1f}x su promedio de {stats.promedio_vistas:,.0f})\n"
            f"❤️ {video.likes:,} likes ({likes_x:.1f}x su promedio de {stats.promedio_likes:,.0f})"
        )

    return (
        f"{titulo}\n"
        f"🗓 Publicado: {a_hora_local(video.fecha_publicacion):%d/%m/%Y %H:%M}\n\n"
        f"{descripcion}\n\n"
        f"{metricas}\n\n"
        f'<a href="{video.url}">Ver en TikTok</a>'
    )


def _dividir(texto: str, limite: int) -> list[str]:
    """Parte un texto largo en trozos de hasta `limite` caracteres, cortando en espacios."""
    trozos = []
    while len(texto) > limite:
        corte = texto.rfind(" ", 0, limite)
        if corte <= 0:
            corte = limite
        trozos.append(texto[:corte].strip())
        texto = texto[corte:].strip()
    if texto:
        trozos.append(texto)
    return trozos


def _armar_mensajes(video: Video, stats: EstadisticasPerfil | None, transcripcion: str | None) -> list[str]:
    """El primer mensaje lleva la alerta y el inicio de la transcripción; el resto, la continuación."""
    principal = _armar_texto(video, stats)
    if not transcripcion:
        return [principal]

    trozos = _dividir(transcripcion, LIMITE_TRANSCRIPCION)
    primero = f"{principal}\n\n📝 <b>Transcripción:</b>\n{html.escape(trozos[0])}"
    resto = [f"📝 <i>(continuación)</i>\n{html.escape(trozo)}" for trozo in trozos[1:]]
    return [primero, *resto]


def _describir(resultado: ResultadoPerfil) -> str:
    if resultado.estado is EstadoPerfil.ERROR:
        return "no se pudo leer TikTok"
    if resultado.estado is EstadoPerfil.SIN_VIDEOS_RECIENTES:
        return "sin videos recientes"
    if resultado.estado is EstadoPerfil.SIN_DATOS_SUFICIENTES:
        return "pocos videos para calcular su promedio"
    if resultado.nuevos_evaluados:
        if config.ENVIAR_SOLO_RELEVANTES:
            return f"{resultado.nuevos_evaluados} nuevos, ninguno superó su promedio"
        return f"{resultado.nuevos_evaluados} nuevos, pero no se pudieron enviar"
    return "sin videos nuevos"


def _armar_resumen(resultados: list[ResultadoPerfil], hora: str) -> str:
    lineas = "\n".join(
        f"• @{html.escape(r.perfil)}: {_describir(r)}" for r in resultados
    )
    calificativo = " relevantes" if config.ENVIAR_SOLO_RELEVANTES else ""
    return f"🕐 <b>Revisión de las {hora}</b>\nNo hay videos nuevos{calificativo}.\n\n{lineas}"


def _enviar_mensaje(token: str, chat_id: str, texto: str) -> None:
    """
    Envía un mensaje de texto. Si Telegram responde con error, lanza un
    RuntimeError con su descripción, sin incluir la URL (que contiene el token).
    """
    respuesta = requests.post(
        f"https://api.telegram.org/bot{token}/sendMessage",
        json={
            "chat_id": chat_id,
            "text": texto,
            "parse_mode": "HTML",
            "link_preview_options": {"is_disabled": True},
        },
        timeout=10,
    )
    if not respuesta.ok:
        try:
            detalle = respuesta.json().get("description", respuesta.text)
        except ValueError:
            detalle = respuesta.text
        raise RuntimeError(f"Telegram respondió {respuesta.status_code}: {detalle}")


def enviar_video(
    token: str,
    chat_id: str,
    video: Video,
    stats: EstadisticasPerfil | None,
    transcripcion: str | None = None,
) -> None:
    for mensaje in _armar_mensajes(video, stats, transcripcion):
        _enviar_mensaje(token, chat_id, mensaje)


def enviar_resumen(token: str, chat_id: str, resultados: list[ResultadoPerfil], hora: str) -> None:
    _enviar_mensaje(token, chat_id, _armar_resumen(resultados, hora))
