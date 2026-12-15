"""Obtiene las últimas publicaciones públicas de un perfil de TikTok (vía yt-dlp)."""

from datetime import datetime, timezone

import yt_dlp

from .modelos import Video


def obtener_videos(perfil: str, limite: int) -> list[Video]:
    """
    Devuelve las últimas `limite` publicaciones del perfil (videos y también
    publicaciones de fotos). Si TikTok bloquea la petición o el perfil falla,
    devuelve [] para no tumbar toda la corrida.

    Usa `extract_flat`: el listado del perfil ya trae la fecha, las vistas y los
    likes de cada publicación, así que no hace falta abrir cada una por separado.
    Es una sola llamada a la API por perfil (más rápida y mucho menos propensa a
    bloqueos) y no se pierden las publicaciones de fotos, que fallan al abrirlas
    una por una.
    """
    opciones = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "extract_flat": "in_playlist",
        "playlistend": limite,
        "extractor_retries": 5,
    }
    url_perfil = f"https://www.tiktok.com/@{perfil}"

    try:
        with yt_dlp.YoutubeDL(opciones) as ydl:
            info = ydl.extract_info(url_perfil, download=False)
    except yt_dlp.utils.DownloadError as error:
        print(f"⚠️  No se pudo leer @{perfil}: {error}")
        return []

    entradas = (info or {}).get("entries") or []
    if not entradas:
        print(f"⚠️  @{perfil}: TikTok no devolvió ninguna publicación.")

    videos = []
    for entrada in entradas:
        video = _entrada_a_video(perfil, entrada)
        if video:
            videos.append(video)
    return videos


def _timestamp_desde_id(video_id: str) -> int | None:
    """Los IDs de TikTok llevan la fecha de creación en sus bits altos (segundos Unix)."""
    try:
        segundos = int(video_id) >> 32
    except ValueError:
        return None
    ahora = datetime.now(timezone.utc).timestamp()
    return segundos if 1_451_606_400 < segundos < ahora + 86_400 else None  # entre 2016 y mañana


def _entrada_a_video(perfil: str, entrada: dict | None) -> Video | None:
    if not entrada or not entrada.get("id"):
        return None

    video_id = str(entrada["id"])
    timestamp = entrada.get("timestamp") or _timestamp_desde_id(video_id)
    if not timestamp:
        return None

    url = entrada.get("webpage_url") or entrada.get("url") or ""
    if not url.startswith("http"):
        url = f"https://www.tiktok.com/@{perfil}/video/{video_id}"

    return Video(
        id=video_id,
        perfil=perfil,
        url=url,
        descripcion=(entrada.get("description") or entrada.get("title") or "").strip(),
        vistas=entrada.get("view_count") or 0,
        likes=entrada.get("like_count") or 0,
        fecha_publicacion=datetime.fromtimestamp(timestamp, tz=timezone.utc),
    )
