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
VENTANA_RECIENTE_HORAS = 48   # un video es "nuevo" si tiene menos horas que esto
MIN_VIDEOS_BASE = 5          # mínimo de videos con edad suficiente para calcular el promedio
EDADES_BASE_HORAS = (48, 24, 12)  # edad mínima de los videos del promedio: prueba 48 h; si no alcanzan, 24 h; luego 12 h
FACTOR_RELEVANTE = 0.5        # relevante = vistas o likes >= 1.5x el promedio del perfil

PAUSA_ENTRE_PERFILES_SEG = 3

# --- Resumen de cada revisión ---
AVISAR_SIN_NOVEDADES = True   # si en una corrida no se envía ningún video, manda un resumen con la hora
ZONA_HORARIA_HORAS = -5       # Perú (UTC-5, sin horario de verano)

# --- Transcripción de videos relevantes (faster-whisper, corre en tu PC) ---
TRANSCRIBIR_VIDEOS = True
WHISPER_MODELO = "medium"          # tiny / base / small / medium: más grande = más preciso y más lento
WHISPER_DISPOSITIVO = "cpu"       # "cuda" si tienes la GPU configurada con CUDA
WHISPER_TIPO_COMPUTO = "int8"     # "int8" para cpu; "float16" para cuda
WHISPER_IDIOMA = "es"             # None = detectar automáticamente
MAX_DURACION_TRANSCRIPCION_SEG = 600   # no transcribe videos más largos que esto
