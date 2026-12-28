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

-- Second login step: once an account has an authenticator app, a password alone opens nothing.
create or replace function public.second_step_ok() returns boolean
language sql stable security definer set search_path = '' as $$
  select coalesce(auth.jwt() ->> 'aal', 'aal1') = 'aal2'
    or not exists (select 1 from auth.mfa_factors f where f.user_id = auth.uid() and f.status = 'verified')
$$;
revoke all on function public.second_step_ok() from public, anon;
grant execute on function public.second_step_ok() to authenticated;
drop policy if exists "second step" on public.docs;
create policy "second step" on public.docs as restrictive for all to authenticated
  using ((select public.second_step_ok()))
  with check ((select public.second_step_ok()));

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
