create table if not exists videos_tiktok (
    video_id          text primary key,
    perfil            text not null,
    url               text not null,
    descripcion       text,
    vistas            bigint,
    likes             bigint,
    fecha_publicacion timestamptz,
    notificado        boolean not null default false,
    creado_en         timestamptz not null default now()
);

alter table videos_tiktok enable row level security;

-- Desde el 30/oct/2026 Supabase no da acceso automático a las tablas nuevas de "public".
-- El bot usa solo la clave service_role, así que solo ese rol necesita permisos.
grant usage on schema public to service_role;
grant select, insert, update, delete on table public.videos_tiktok to service_role;
