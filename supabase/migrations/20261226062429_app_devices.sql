-- The phone app rings the person who is called. They pair their phone with a one-time code.

-- The code that is waiting to be used: one for each person, so a new one replaces the last. The row
-- goes when it is used. Only a fingerprint of the code is kept.
create table public.app_invites (
  person_id bigint primary key references public.people (id) on delete cascade,
  code_hash text not null unique check (code_hash ~ '^[0-9a-f]{64}$'),
  created_at timestamptz not null default now(),
  expires_at timestamptz not null
);
create index app_invites_expires_at_idx on public.app_invites (expires_at);

create table public.app_devices (
  id bigint generated always as identity primary key,
  person_id bigint not null references public.people (id) on delete cascade,
  -- A fingerprint of what the app shows us to prove which phone it is.
  token_hash text not null unique check (token_hash ~ '^[0-9a-f]{64}$'),
  platform text not null check (platform in ('ios', 'android')),
  -- Apple's or Google's address for this phone. Unlike the others it is stored as it is, because
  -- they need it back to ring the phone. It can't ring anything without our own keys. One phone
  -- belongs to one person: pairing it again moves it.
  push_token text not null unique check (char_length(push_token) between 1 and 2000),
  created_at timestamptz not null default now(),
  -- So that the same phone doesn't ring again and again. It starts as "never".
  rung_at timestamptz not null default '-infinity'
);
create index app_devices_person_id_idx on public.app_devices (person_id);

alter table public.app_invites enable row level security;
alter table public.app_devices enable row level security;
revoke all on public.app_invites, public.app_devices from anon, authenticated;
grant select, insert, update, delete on public.app_invites, public.app_devices to service_role;
