"""Obtiene los últimos videos públicos de un perfil de TikTok (vía yt-dlp)."""

from datetime import datetime, timezone

import yt_dlp

from .modelos import Video


def obtener_videos(perfil: str, limite: int) -> list[Video]:
    """
    Devuelve los últimos `limite` videos del perfil. Si TikTok bloquea la
    petición o el perfil falla, devuelve [] para no tumbar toda la corrida.
    """
    opciones = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "playlistend": limite,
        "ignoreerrors": True,
    }
    url_perfil = f"https://www.tiktok.com/@{perfil}"

    try:
        with yt_dlp.YoutubeDL(opciones) as ydl:
            info = ydl.extract_info(url_perfil, download=False)
    except yt_dlp.utils.DownloadError as error:
        print(f"⚠️  No se pudo leer @{perfil}: {error}")
        return []

    videos = []
    for entrada in (info or {}).get("entries") or []:
        video = _entrada_a_video(perfil, entrada)
        if video:
            videos.append(video)
    return videos


def _entrada_a_video(perfil: str, entrada: dict | None) -> Video | None:
    if not entrada or not entrada.get("id") or not entrada.get("timestamp"):
        return None

    return Video(
        id=str(entrada["id"]),
        perfil=perfil,
        url=entrada.get("webpage_url") or f"https://www.tiktok.com/@{perfil}/video/{entrada['id']}",
        descripcion=(entrada.get("description") or entrada.get("title") or "").strip(),
        vistas=entrada.get("view_count") or 0,
        likes=entrada.get("like_count") or 0,
        fecha_publicacion=datetime.fromtimestamp(entrada["timestamp"], tz=timezone.utc),
    )
