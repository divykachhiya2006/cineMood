create table public.cinemood_models (
  release text primary key,
  model jsonb not null
);
alter table public.cinemood_models enable row level security;
revoke all on public.cinemood_models from public, anon, authenticated, service_role;
grant select on public.cinemood_models to service_role;
