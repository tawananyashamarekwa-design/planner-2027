-- Lets friends make their own account, but only with an invite code.
-- Run in Supabase: SQL Editor > New query > paste > Run. It shows a new code, good for 20 accounts.
-- Run it again for a new code; the old one stops working. Accounts already made are not affected.
-- Run this BEFORE turning on "Allow new users to sign up".
create schema if not exists private;
revoke all on schema private from public, anon, authenticated;
create table if not exists private.invites (
  one boolean primary key default true check (one),
  code text not null,
  uses_left integer not null
);
alter table private.invites enable row level security;
revoke all on private.invites from public, anon, authenticated;

-- Runs inside the database for every new account, so changing the web page cannot get around it.
create or replace function private.check_invite() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  update private.invites set uses_left = uses_left - 1
    where uses_left > 0 and code = new.raw_user_meta_data ->> 'invite';
  if not found then raise exception 'invite code needed'; end if;
  new.raw_user_meta_data = new.raw_user_meta_data - 'invite';
  return new;
end $$;
revoke all on function private.check_invite() from public, anon, authenticated;
create or replace trigger check_invite before insert on auth.users
  for each row execute function private.check_invite();

insert into private.invites (code, uses_left)
  values (substr(replace(gen_random_uuid()::text, '-', ''), 1, 12), 20)
  on conflict (one) do update set code = excluded.code, uses_left = excluded.uses_left;
select '#join=' || code as "add this to the end of your planner address", uses_left from private.invites;
