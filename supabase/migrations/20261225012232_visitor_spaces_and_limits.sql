-- Each visitor gets a private space that is deleted after a few days. The owner's never expires.
alter table public.users add column expires_at timestamptz;
create index users_expires_at_idx on public.users (expires_at) where expires_at is not null;

alter table public.calls
  add column is_sample boolean not null default false, -- made-up history, labelled in the app
  add column answers integer not null default 0; -- each one brings the AI in, so it costs money

-- What visitors have used, for the daily limits. It outlives the visitor, so deleting a space
-- doesn't reset the shared limit. It says nothing about who they were.
create table public.usage (
  id bigint generated always as identity primary key,
  kind text not null check (kind in ('visit', 'call', 'clone', 'listen')),
  user_id bigint references public.users (id) on delete set null,
  created_at timestamptz not null default now()
);

create index usage_kind_created_at_idx on public.usage (kind, created_at);
create index usage_user_id_idx on public.usage (user_id);

alter table public.usage enable row level security;
revoke all on public.usage from anon, authenticated;
grant select, insert, update, delete on public.usage to service_role;
