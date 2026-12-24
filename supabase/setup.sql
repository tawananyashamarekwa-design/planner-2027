-- Run this once in Supabase: SQL Editor > New query > paste > Run.
create table if not exists public.docs (
  user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  path text not null check (path ~ '^(plan|days|reviews)/[A-Za-z0-9_-]{1,64}$'),
  data jsonb not null check (pg_column_size(data) < 500000),
  version integer not null default 1,
  updated_at timestamptz not null default now(),
  primary key (user_id, path)
);

-- Each signed-in person can only see and change their own rows.
alter table public.docs enable row level security;
revoke all on public.docs from anon;
grant select, insert, update, delete on public.docs to authenticated;

drop policy if exists "own rows" on public.docs;
create policy "own rows" on public.docs for all to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);

create or replace function public.touch_docs() returns trigger
language plpgsql set search_path = '' as $$
begin new.updated_at = now(); return new; end $$;
drop trigger if exists touch_docs on public.docs;
create trigger touch_docs before update on public.docs
  for each row execute function public.touch_docs();

-- Live updates between phone and PC.
do $$ begin
  alter publication supabase_realtime add table public.docs;
exception when duplicate_object then null; end $$;
