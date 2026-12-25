-- Sign in with Google to keep a space. Supabase Auth holds the account; here is only its ID.
alter table public.users
  -- Until now, a space without an end date was the owner's, and had no daily limits.
  add column is_owner boolean not null default false,
  -- No foreign key: if the account went first, a cloned voice at Sarvam could be left behind.
  add column auth_user_id uuid unique;

update public.users set is_owner = true where expires_at is null;

-- Every space is the owner's, somebody's, or has an end.
alter table public.users
  add constraint space_ends_or_is_kept
  check (is_owner or auth_user_id is not null or expires_at is not null);

-- One row for each browser that is signed in. The key is a fingerprint of its cookie.
create table public.sessions (
  key text primary key,
  user_id bigint not null references public.users (id) on delete cascade,
  created_at timestamptz not null default now(),
  expires_at timestamptz not null
);
create index sessions_user_id_idx on public.sessions (user_id);
create index sessions_expires_at_idx on public.sessions (expires_at);

alter table public.sessions enable row level security;
revoke all on public.sessions from anon, authenticated;
grant select, insert, update, delete on public.sessions to service_role;
