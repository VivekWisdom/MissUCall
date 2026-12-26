-- One app, both ways: people with an account of their own can ring each other.

-- Signing in from the phone app. After Google, the phone's browser gets a code that works once, and
-- the app trades it for a session. Only a fingerprint of the code is kept, for two minutes.
create table public.app_sign_ins (
  code_hash text primary key check (code_hash ~ '^[0-9a-f]{64}$'),
  challenge text not null check (challenge ~ '^[A-Za-z0-9_-]{43}$'),
  -- No foreign key, as on users: the account may not have a space yet.
  auth_user_id uuid not null,
  language text not null,
  expires_at timestamptz not null
);
create index app_sign_ins_expires_at_idx on public.app_sign_ins (expires_at);

-- The user's own phones, which ring for them. A phone goes with its sign-in, so signing out ends it.
create table public.user_devices (
  id bigint generated always as identity primary key,
  user_id bigint not null references public.users (id) on delete cascade,
  session_key text not null unique references public.sessions (key) on delete cascade,
  token_hash text not null unique check (token_hash ~ '^[0-9a-f]{64}$'),
  platform text not null check (platform in ('ios', 'android')),
  push_token text not null unique check (char_length(push_token) between 1 and 2000),
  created_at timestamptz not null default now()
);
create index user_devices_user_id_idx on public.user_devices (user_id);

alter table public.app_sign_ins enable row level security;
alter table public.user_devices enable row level security;
revoke all on public.app_sign_ins, public.user_devices from anon, authenticated;
grant select, insert, update, delete on public.app_sign_ins, public.user_devices to service_role;

-- When the user's own phone may ring, on their own clock.
alter table public.users
  -- {"mon": {"from": "09:00", "to": "20:00"} or null, ...}. Null: not chosen, so 9 AM to 8 PM.
  add column ring_hours jsonb check (jsonb_typeof(ring_hours) = 'object'),
  add column timezone text,
  -- Someone who may need help rings through the quiet hours too, until the user says no.
  add column help_in_quiet boolean not null default true,
  drop constraint users_setup_step_check,
  add constraint users_setup_step_check check (setup_step in (
    'how', 'kept', 'name', 'sound', 'hours', 'voice', 'people', 'practice', 'ready', 'done'
  ));
