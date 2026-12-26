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

-- When they said that they are 18 or over, which connecting asks for.
alter table public.users add column adult_said_at timestamptz;

-- The account of a person who accepted an invite. Each of the two keeps their own row.
-- Deliberately no foreign key: a second one between people and users would make every
-- `people(*,users(...))` in the code that is online ambiguous, and those requests would fail.
-- `forget_user` clears it, and one that points to nobody can't be rung.
alter table public.people
  add column linked_user_id bigint,
  add constraint people_linked_to_another check (linked_user_id <> user_id),
  add constraint people_linked_once unique (user_id, linked_user_id);
create index people_linked_user_id_idx on public.people (linked_user_id);

-- An invite to connect. Only its fingerprint is kept, for 7 days, and a new one replaces it.
create table public.account_invites (
  person_id bigint primary key references public.people (id) on delete cascade,
  code_hash text not null unique check (code_hash ~ '^[0-9a-f]{64}$'),
  created_at timestamptz not null default now(),
  expires_at timestamptz not null
);
create index account_invites_expires_at_idx on public.account_invites (expires_at);
alter table public.account_invites enable row level security;
revoke all on public.account_invites from anon, authenticated;
grant select, insert, update, delete on public.account_invites to service_role;

-- What a visitor uses is counted by kind, and `core/limits.py` has the list. The shape is enough
-- here, so that a new kind needs no migration.
alter table public.usage
  drop constraint usage_kind_check,
  add constraint usage_kind_check check (kind ~ '^[a-z_]{1,30}$');

-- One account rings another, without an AI. There are two rows, one in each space: the caller's has
-- the call's own ID and times, and `direct_id` on the other one points to it. No foreign key: either
-- of the two may delete their own.
alter table public.calls
  add column kind text not null default 'jumbo' check (kind in ('jumbo', 'direct')),
  add column direct_id uuid unique,
  add column rings_until timestamptz,
  add column answered_at timestamptz;
create index calls_ringing_idx on public.calls (created_at) where kind = 'direct' and incoming;

-- A call between two accounts has a row in both spaces, so only the caller's counts. When nobody
-- answered it, that is "unanswered". For other calls `no_answer` means they answered in silence.
create or replace function public.how_calls_ended(last_days integer)
returns table (outcome text, practice boolean, incoming boolean, calls bigint)
language sql
stable
set search_path = ''
as $$
  select
    case
      when c.outcome is null or (c.kind = 'direct' and c.outcome = 'no_answer') then 'unanswered'
      else c.outcome
    end,
    p.is_practice, c.incoming, count(*)
  from public.calls c
  join public.people p on p.id = c.person_id
  where not c.is_sample
    and not (c.kind = 'direct' and c.incoming)
    and c.created_at >= now() - make_interval(days => last_days)
    and (c.outcome is not null or c.created_at < now() - interval '1 hour')
  group by 1, 2, 3;
$$;
