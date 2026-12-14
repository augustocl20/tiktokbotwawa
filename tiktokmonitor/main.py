"""
Monitor de perfiles de TikTok.

Por cada perfil: lee sus últimos videos y avisa por Telegram de cada video nuevo
(con su transcripción), una sola vez por video. Si ENVIAR_SOLO_RELEVANTES está
activo, avisa solo de los que superan el promedio del perfil.
Si en una revisión no se envía nada, manda (con la frecuencia configurada) un
resumen con la hora.

Uso:  python -m <nombre_de_la_carpeta>.main
"""

import traceback
from datetime import datetime, timezone
from time import sleep

from supabase import create_client

from . import config, estadisticas, telegram_notifier, tiktok_client
from .modelos import EstadoPerfil, ResultadoPerfil
from .repositorio import RepositorioVideos
from .tiempo import a_hora_local
from .transcriptor import Transcriptor


def validar_configuracion() -> None:
    requeridas = {
        "SUPABASE_URL": config.SUPABASE_URL,
        "SUPABASE_SERVICE_KEY": config.SUPABASE_KEY,
        "TELEGRAM_BOT_TOKEN": config.TELEGRAM_TOKEN,
        "TELEGRAM_CHAT_ID": config.TELEGRAM_CHAT_ID,
    }
    faltantes = [nombre for nombre, valor in requeridas.items() if not valor]
    if faltantes:
        raise SystemExit(f"Faltan variables de entorno: {', '.join(faltantes)}")


def procesar_perfil(
    perfil: str, repo: RepositorioVideos, ahora: datetime, transcriptor: Transcriptor | None
) -> ResultadoPerfil:
    videos = tiktok_client.obtener_videos(perfil, config.VIDEOS_POR_PERFIL)
    if not videos:
        return ResultadoPerfil(perfil, EstadoPerfil.ERROR)

    nuevos = estadisticas.videos_nuevos(videos, ahora)
    if not nuevos:
        print(f"@{perfil}: sin videos recientes.")
        return ResultadoPerfil(perfil, EstadoPerfil.SIN_VIDEOS_RECIENTES)

    # El promedio del perfil solo hace falta si se filtra por relevancia.
    stats = None
    if config.ENVIAR_SOLO_RELEVANTES:
        stats = estadisticas.calcular_estadisticas(videos, ahora)
        if stats is None:
            print(
                f"ℹ️  @{perfil}: se leyeron {len(videos)} videos, pero muy pocos tienen edad "
                f"suficiente para calcular el promedio, se omite."
            )
            return ResultadoPerfil(perfil, EstadoPerfil.SIN_DATOS_SUFICIENTES)

    ya_enviados = repo.ids_notificados([v.id for v in nuevos])
    # Del más antiguo al más nuevo, para que lleguen en orden cronológico.
    candidatos = sorted(
        (v for v in nuevos if v.id not in ya_enviados), key=lambda v: v.fecha_publicacion
    )

    detalle = (
        f" | promedio {stats.promedio_vistas:,.0f} vistas / {stats.promedio_likes:,.0f} likes"
        if stats
        else ""
    )
    print(f"@{perfil}: {len(candidatos)} videos nuevos por notificar{detalle}")

    notificados = 0
    for video in candidatos:
        if stats is not None:
            relevante = estadisticas.es_relevante(video, stats)
            vistas_x, likes_x = estadisticas.multiplos(video, stats)
            print(
                f"   {'🔥' if relevante else '·'} {video.id}: {video.vistas:,} vistas ({vistas_x:.1f}x) "
                f"/ {video.likes:,} likes ({likes_x:.1f}x)  [mínimo {config.FACTOR_RELEVANTE}x]"
            )
            if not relevante:
                continue  # se reevaluará en la próxima corrida mientras siga siendo "nuevo"
        try:
            transcripcion = transcriptor.transcribir(video.url) if transcriptor else None
            telegram_notifier.enviar_video(
                config.TELEGRAM_TOKEN, config.TELEGRAM_CHAT_ID, video, stats, transcripcion
            )
            repo.marcar_notificado(video)
            notificados += 1
            print(f"✅ Notificado: {video.url}")
        except Exception as error:
            print(f"❌ Error notificando {video.url}: {error}")
        sleep(config.PAUSA_ENTRE_ENVIOS_SEG)

    return ResultadoPerfil(
        perfil, EstadoPerfil.REVISADO, nuevos_evaluados=len(candidatos), notificados=notificados
    )


def _toca_resumen(hora_local: datetime) -> bool:
    """Con revisiones frecuentes, el resumen solo sale en la primera revisión de cada bloque de horas."""
    return (
        hora_local.minute < config.INTERVALO_REVISION_MIN
        and hora_local.hour % config.RESUMEN_CADA_HORAS == 0
    )


def avisar_sin_novedades(resultados: list[ResultadoPerfil], ahora: datetime) -> None:
    """Si en esta revisión no se envió ningún video, manda un resumen con la hora local."""
    if not config.AVISAR_SIN_NOVEDADES or any(r.notificados for r in resultados):
        return

    hora_local = a_hora_local(ahora)
    if not _toca_resumen(hora_local):
        return

    try:
        telegram_notifier.enviar_resumen(
            config.TELEGRAM_TOKEN, config.TELEGRAM_CHAT_ID, resultados, hora_local.strftime("%H:%M")
        )
        print("🕐 Resumen sin novedades enviado.")
    except Exception as error:
        print(f"❌ Error enviando el resumen: {error}")


def main() -> None:
    validar_configuracion()
    repo = RepositorioVideos(create_client(config.SUPABASE_URL, config.SUPABASE_KEY))
    ahora = datetime.now(timezone.utc)
    transcriptor = Transcriptor() if config.TRANSCRIBIR_VIDEOS else None

    resultados = []
    for perfil in config.PERFILES:
        try:
            resultados.append(procesar_perfil(perfil, repo, ahora, transcriptor))
        except Exception as error:  # un perfil roto no debe tumbar a los demás
            print(f"❌ Error procesando @{perfil}: {error}")
            traceback.print_exc()
            resultados.append(ResultadoPerfil(perfil, EstadoPerfil.ERROR))
        sleep(config.PAUSA_ENTRE_PERFILES_SEG)

    avisar_sin_novedades(resultados, ahora)


if __name__ == "__main__":
    main()
