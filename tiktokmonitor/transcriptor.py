"""Descarga el audio de un video de TikTok y lo transcribe localmente con faster-whisper."""

import os
import tempfile
from pathlib import Path

import yt_dlp

from . import config

TEXTO_SIN_VOZ = "(no se detectó voz en el video)"
TEXTO_ERROR = "(no se pudo transcribir este video)"


def _descargar_audio(url_video: str, carpeta: Path) -> Path | None:
    opciones = {
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,   # sin la barra de progreso de descarga (ensucia el log)
        "format": "bestaudio/best",
        "outtmpl": str(carpeta / "audio.%(ext)s"),
        # Los videos más largos que el límite se saltan sin descargarse.
        "match_filter": yt_dlp.utils.match_filter_func(
            f"duration <= {config.MAX_DURACION_TRANSCRIPCION_SEG}"
        ),
    }
    try:
        with yt_dlp.YoutubeDL(opciones) as ydl:
            ydl.download([url_video])
    except yt_dlp.utils.DownloadError as error:
        print(f"⚠️  No se pudo descargar el audio de {url_video}: {error}")
        return None

    archivos = list(carpeta.glob("audio.*"))
    return archivos[0] if archivos else None


class Transcriptor:
    """El modelo se carga una sola vez, y solo si hay algún video que transcribir."""

    def __init__(self) -> None:
        self._modelo = None

    def _cargar_modelo(self):
        if self._modelo is None:
            # En Windows sin modo desarrollador, huggingface avisa de que no puede usar symlinks (es inofensivo).
            os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
            from faster_whisper import WhisperModel  # import perezoso: es una librería pesada

            print(f"⏳ Cargando modelo de transcripción '{config.WHISPER_MODELO}'...")
            self._modelo = WhisperModel(
                config.WHISPER_MODELO,
                device=config.WHISPER_DISPOSITIVO,
                compute_type=config.WHISPER_TIPO_COMPUTO,
            )
        return self._modelo

    def transcribir(self, url_video: str) -> str:
        """Siempre devuelve un texto: la transcripción o un aviso entre paréntesis."""
        with tempfile.TemporaryDirectory() as carpeta:
            ruta_audio = _descargar_audio(url_video, Path(carpeta))
            if ruta_audio is None:
                return TEXTO_ERROR

            try:
                segmentos, _ = self._cargar_modelo().transcribe(
                    str(ruta_audio), language=config.WHISPER_IDIOMA, vad_filter=True
                )
                texto = " ".join(s.text.strip() for s in segmentos).strip()
            except Exception as error:
                print(f"⚠️  Falló la transcripción de {url_video}: {error}")
                return TEXTO_ERROR

        return texto or TEXTO_SIN_VOZ
