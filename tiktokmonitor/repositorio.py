"""Acceso a Supabase: recuerda qué videos ya se notificaron."""

from supabase import Client

from .modelos import Video


class RepositorioVideos:
    TABLA = "videos_tiktok"

    def __init__(self, cliente: Client):
        self._cliente = cliente

    def ids_notificados(self, ids: list[str]) -> set[str]:
        if not ids:
            return set()
        resultado = (
            self._cliente.table(self.TABLA)
            .select("video_id")
            .in_("video_id", ids)
            .eq("notificado", True)
            .execute()
        )
        return {fila["video_id"] for fila in resultado.data}

    def marcar_notificado(self, video: Video) -> None:
        self._cliente.table(self.TABLA).upsert(
            {
                "video_id": video.id,
                "perfil": video.perfil,
                "url": video.url,
                "descripcion": video.descripcion,
                "vistas": video.vistas,
                "likes": video.likes,
                "fecha_publicacion": video.fecha_publicacion.isoformat(),
                "notificado": True,
            },
            on_conflict="video_id",
        ).execute()
