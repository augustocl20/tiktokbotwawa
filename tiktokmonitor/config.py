"""Configuración central: credenciales, perfiles a vigilar y umbrales."""

import os

from dotenv import load_dotenv

load_dotenv()

# --- Credenciales (vienen del .env o de GitHub Secrets) ---
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_SERVICE_KEY")
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")

# --- Perfiles a vigilar (solo el usuario, sin @) ---
PERFILES = [
    "farandula.lorcha",
    "riclatorrez",
    "eegoficial",
    "carlos_eduardo_espina",
    "josepastord"
]

# --- Parámetros de análisis ---
VIDEOS_POR_PERFIL = 20        # cuántos videos recientes se leen por perfil
VENTANA_RECIENTE_HORAS = 3    # un video es "nuevo" si se publicó hace menos horas que esto (margen por si falla alguna revisión)
MIN_VIDEOS_BASE = 5          # mínimo de videos con edad suficiente para calcular el promedio
EDADES_BASE_HORAS = (48, 24, 12)  # edad mínima de los videos del promedio: prueba 48 h; si no alcanzan, 24 h; luego 12 h
# Si es False, se envía CADA video nuevo. Si es True, solo los que superan el promedio del perfil.
ENVIAR_SOLO_RELEVANTES = False
FACTOR_RELEVANTE = 0.5        # (solo con ENVIAR_SOLO_RELEVANTES) relevante = vistas o likes >= este factor x el promedio del perfil

PAUSA_ENTRE_PERFILES_SEG = 3
PAUSA_ENTRE_ENVIOS_SEG = 2     # pausa entre mensajes para no chocar con los límites de Telegram

# --- Resumen cuando no hay novedades ---
AVISAR_SIN_NOVEDADES = True   # si en una revisión no se envía ningún video, manda un resumen con la hora
INTERVALO_REVISION_MIN = 15   # cada cuántos minutos lo dispara cron-job.org
RESUMEN_CADA_HORAS = 1        # el resumen sale solo en la 1ª revisión de cada bloque de horas (1 = una vez por hora)
ZONA_HORARIA_HORAS = -5       # Perú (UTC-5, sin horario de verano)

# --- Transcripción de videos relevantes (faster-whisper, corre en tu PC) ---
TRANSCRIBIR_VIDEOS = True
WHISPER_MODELO = os.environ.get("WHISPER_MODELO", "medium")   # tiny / base / small / medium. GitHub Actions lo sobrescribe con "base"
WHISPER_DISPOSITIVO = "cpu"       # "cuda" si tienes la GPU configurada con CUDA
WHISPER_TIPO_COMPUTO = "int8"     # "int8" para cpu; "float16" para cuda
WHISPER_IDIOMA = "es"             # None = detectar automáticamente
MAX_DURACION_TRANSCRIPCION_SEG = 600   # no transcribe videos más largos que esto
