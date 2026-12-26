-- The user's own browsers that asked for notifications. One row for each browser on each device.
create table public.browsers (
  id bigint generated always as identity primary key,
  user_id bigint not null references public.users (id) on delete cascade,
  -- The address its maker (Google, Apple, Mozilla or Microsoft) gave it, and the two keys that lock
  -- what we send, so that only this browser can read it. A browser belongs to one space at a time:
  -- turning notifications on in another space moves it.
  endpoint text not null unique check (char_length(endpoint) between 1 and 2000),
  p256dh text not null check (char_length(p256dh) between 80 and 100),
  auth text not null check (char_length(auth) between 20 and 30),
  created_at timestamptz not null default now()
);
create index browsers_user_id_idx on public.browsers (user_id);

alter table public.browsers enable row level security;
revoke all on public.browsers from anon, authenticated;
grant select, insert, update, delete on public.browsers to service_role;
