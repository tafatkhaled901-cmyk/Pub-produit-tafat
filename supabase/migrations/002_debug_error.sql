-- Cause technique d'un échec, gardée pour le diagnostic (jamais montrée dans l'app).
alter table public.video_jobs add column if not exists debug_error text;
