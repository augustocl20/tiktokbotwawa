# Monitor de TikTok → Telegram

![Estado del monitor](https://github.com/TU_USUARIO/TU_REPO/actions/workflows/tiktok.yml/badge.svg)

Bot que vigila perfiles de TikTok, calcula cuánto rinde normalmente cada uno y avisa por Telegram solo de los videos nuevos que destacan, con su **transcripción** incluida. Si en una revisión no hay nada relevante, manda un resumen con la hora para saber que el bot sigue vivo.

## Capturas

<!--
Agrega aquí 2-3 capturas reales del bot funcionando:
1. Una alerta en Telegram (video relevante + transcripción).
2. El resumen "Revisión de las HH:MM" cuando no hay novedades.
3. La pestaña Actions de GitHub con una corrida exitosa.

![Alerta de video relevante](ruta/a/captura1.png)
-->

## Cómo funciona

1. Lee los últimos videos de cada perfil configurado (vistas, likes, fecha, descripción).
2. Calcula el **promedio de vistas y likes** del perfil, usando solo videos con suficiente edad para que sus números ya sean representativos.
3. Toma los videos **nuevos** (menos de 48 h) que todavía no se hayan notificado.
4. Un video es **relevante** si sus vistas *o* sus likes superan el promedio del perfil por el factor configurado (`FACTOR_RELEVANTE`).
5. Por cada video relevante: descarga el audio, lo **transcribe localmente** con Whisper y envía al grupo de Telegram un mensaje con fecha de publicación, métricas, link y transcripción (si es muy larga, se parte en varios mensajes).
6. Guarda el video en Supabase como notificado, para no repetirlo.
7. Si en toda la revisión no se envió ningún video, manda un resumen con la hora y el estado de cada perfil.

Los videos que aún no son relevantes se **reevalúan en cada corrida** mientras sigan siendo "nuevos": si despegan horas después de subirlos, igual llegan.

## Stack

- **Python 3.12+**
- **yt-dlp** — lectura de perfiles y descarga del audio de TikTok
- **faster-whisper** — transcripción local (sin APIs de pago)
- **Supabase (PostgreSQL)** — control de videos ya notificados
- **Telegram Bot API** (vía `requests`) — envío de mensajes
- **GitHub Actions** — ejecución programada (opcional)

## Estructura del proyecto

```
├── tiktokmonitor/
│   ├── main.py               # orquestador: recorre perfiles y envía alertas
│   ├── config.py             # credenciales, perfiles y umbrales
│   ├── modelos.py            # dataclasses: Video, EstadisticasPerfil, ResultadoPerfil
│   ├── tiktok_client.py      # lectura de perfiles (yt-dlp)
│   ├── estadisticas.py       # lógica pura: promedios y relevancia
│   ├── transcriptor.py       # descarga de audio + transcripción (faster-whisper)
│   ├── repositorio.py        # acceso a Supabase
│   ├── telegram_notifier.py  # armado y envío de mensajes
│   └── tiempo.py             # conversión a hora local
├── crear_tabla_videos_tiktok.sql  # crea la tabla y sus permisos en Supabase
├── requirements.txt
├── .env.example
└── .github/workflows/tiktok.yml   # ejecución cada hora
```

Cada módulo tiene una sola responsabilidad. `estadisticas.py` no hace red ni toca la base de datos, así que es fácil de probar.

## Configuración local

```bash
git clone <tu-repo>
cd <tu-repo>
python -m venv venv
source venv/bin/activate  # en Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env      # y completa tus credenciales
python -m tiktokmonitor.main
```

Se ejecuta con `-m` porque los módulos se importan entre sí como paquete (no sirve `python main.py`).

La primera vez que transcribe, descarga el modelo de Whisper (unos 500 MB para `small`).

## Variables de entorno

| Variable | Descripción |
|---|---|
| `SUPABASE_URL` | URL del proyecto de Supabase (empieza con `https://`) |
| `SUPABASE_SERVICE_KEY` | Clave `service_role` de Supabase (úsala solo en el servidor) |
| `TELEGRAM_BOT_TOKEN` | Token del bot, obtenido desde BotFather |
| `TELEGRAM_CHAT_ID` | ID del grupo de Telegram (los grupos son negativos; los supergrupos empiezan con `-100`) |
| `WHISPER_MODELO` | *(opcional)* sobrescribe el modelo de Whisper, por ejemplo `base` |

## Parámetros (`config.py`)

| Parámetro | Qué hace |
|---|---|
| `PERFILES` | Lista de usuarios a vigilar, sin `@` |
| `VIDEOS_POR_PERFIL` | Cuántos videos recientes se leen por perfil |
| `VENTANA_RECIENTE_HORAS` | Un video es "nuevo" si tiene menos horas que esto |
| `EDADES_BASE_HORAS` | Edad mínima de los videos usados para el promedio; prueba 48 h y relaja a 24 h y 12 h si no hay suficientes |
| `MIN_VIDEOS_BASE` | Mínimo de videos para calcular un promedio |
| `FACTOR_RELEVANTE` | Cuántas veces debe superar un video el promedio para enviarse (`1.5` = 50 % por encima; `0.5` = al menos la mitad de lo normal) |
| `AVISAR_SIN_NOVEDADES` | Envía el resumen con la hora cuando no hay videos relevantes |
| `ZONA_HORARIA_HORAS` | Desfase horario para las fechas de los mensajes (Perú: `-5`) |
| `TRANSCRIBIR_VIDEOS` | Activa o desactiva la transcripción |
| `WHISPER_MODELO`, `WHISPER_DISPOSITIVO`, `WHISPER_TIPO_COMPUTO`, `WHISPER_IDIOMA` | Ajustes del modelo (`tiny`/`base`/`small`/`medium`; `cpu` o `cuda`; `es` o `None` para autodetectar) |
| `MAX_DURACION_TRANSCRIPCION_SEG` | No transcribe videos más largos que esto |

La consola muestra cada video evaluado con cuántas veces supera el promedio, lo que ayuda a calibrar `FACTOR_RELEVANTE`:

```
   🔥 7717318422928854293: 182,100 vistas (1.3x) / 12,900 likes (3.4x)  [mínimo 1.5x]
   · 7717321535496850708: 87,500 vistas (0.6x) / 3,875 likes (1.0x)  [mínimo 1.5x]
```

## Base de datos

Se crea con `crear_tabla_videos_tiktok.sql` en el SQL Editor de Supabase. Tabla `videos_tiktok`, con Row Level Security habilitado (solo accesible con la clave `service_role`):

- `video_id` (clave primaria) — evita notificar dos veces el mismo video
- `perfil`, `url`, `descripcion`, `vistas`, `likes`, `fecha_publicacion`
- `notificado` — separa "visto" de "enviado"

> Desde el 30 de octubre de 2026, Supabase no da acceso automático a las tablas nuevas del esquema `public`. Por eso el script SQL incluye un `GRANT` explícito para `service_role`.

## Automatización

El workflow `.github/workflows/tiktok.yml` ejecuta el monitor cada hora (al minuto 7, hora UTC) y también puede lanzarse a mano desde la pestaña *Actions*. Usa GitHub Secrets para las credenciales, caché para el modelo de Whisper y `concurrency` para que nunca corran dos ejecuciones a la vez.

El estado vive en Supabase, no en la máquina que lo ejecuta, así que da igual si corre en GitHub Actions o en un equipo propio con el Programador de tareas.

## Decisiones de diseño

- **Relevancia relativa a cada perfil**: un video "bueno" depende de lo que suele rendir esa cuenta, no de un número fijo de vistas.
- **Promedio solo con videos con edad suficiente**: un video recién subido todavía no acumuló sus números y bajaría el promedio injustamente.
- **Transcripción local con faster-whisper**: sin costos por uso ni claves de terceros; el modelo se carga una sola vez y solo si hay un video que transcribir.
- **Tolerancia a fallos**: si un perfil falla, se sigue con los demás; si la transcripción falla, la alerta se envía igual con un aviso.
- **Errores sin filtrar secretos**: los errores de Telegram muestran su descripción y nunca la URL, que contiene el token del bot.

## Limitaciones conocidas

- TikTok no ofrece RSS ni API pública para esto: `yt-dlp` puede dejar de funcionar cuando TikTok cambia su web (normalmente se arregla con `pip install -U yt-dlp`).
- TikTok suele bloquear las IPs de los servidores de GitHub. Si el workflow no logra leer los perfiles, hay que ejecutarlo desde una IP residencial (por ejemplo, tu PC).
- En GitHub Actions no hay GPU, así que la transcripción es más lenta (se usa el modelo `base`).
- Las publicaciones de fotos (carruseles) no se pueden leer ni transcribir.
- La transcripción de videos con música y poca voz puede salir vacía o con errores.

## Próximos pasos

- [ ] Agregar tests de `estadisticas.py`
- [ ] Usar la mediana en vez del promedio para que un video viral no infle el umbral
- [ ] Filtrar la primera corrida para no enviar videos viejos de golpe
- [ ] Mover `PERFILES` y los umbrales a variables de entorno opcionales
