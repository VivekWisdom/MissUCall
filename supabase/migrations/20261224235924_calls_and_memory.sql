-- The data behind a call. Only our servers read or write it, with the secret key.
-- Transcripts and anything a person asked to keep private are never stored.

create table public.users (
  id bigint generated always as identity primary key,
  key text not null unique, -- names the single demo user until there is a login
  name text not null,
  voice_id text, -- the cloned voice at Sarvam
  voice_consent_at timestamptz,
  created_at timestamptz not null default now(),
  constraint voice_needs_consent check (voice_id is null or voice_consent_at is not null)
);

create table public.people (
  id bigint generated always as identity primary key,
  user_id bigint not null references public.users (id) on delete cascade,
  name text not null,
  relation text not null default 'relative',
  timezone text not null default 'Asia/Kolkata',
  is_adult boolean not null default true,
  is_practice boolean not null default false, -- the user plays this person themselves
  consent_at timestamptz,
  stopped_at timestamptz, -- when they said "stop calling me"
  mood_enabled boolean not null default true,
  mood_told_at timestamptz, -- when the companion first told them about the mood note
  last_talked_at timestamptz, -- when the two people last talked
  created_at timestamptz not null default now()
);

create index people_user_id_idx on public.people (user_id);
create unique index people_one_practice_per_user on public.people (user_id) where is_practice;

create table public.calls (
  id uuid primary key default gen_random_uuid(),
  person_id bigint not null references public.people (id) on delete cascade,
  created_at timestamptz not null default now(),
  ended_at timestamptz,
  outcome text,
  better_time text, -- in their own words, when they were busy
  suggested_at timestamptz, -- when to call next
  recap text not null default 'none' check (recap in ('none', 'writing', 'ready', 'failed')),
  mood text check (mood in ('bright', 'okay', 'low', 'not_sure')),
  mood_probability real check (mood_probability between 0 and 1),
  mood_reason text,
  question text
);

create index calls_person_id_created_at_idx on public.calls (person_id, created_at desc);

create table public.memories (
  id bigint generated always as identity primary key,
  person_id bigint not null references public.people (id) on delete cascade,
  call_id uuid not null references public.calls (id) on delete cascade,
  -- "avoid" is only for the companion: people they don't know, subjects they don't want.
  kind text not null check (kind in ('story', 'fact', 'plan', 'message', 'avoid')),
  text text not null,
  created_at timestamptz not null default now()
);

create index memories_person_id_created_at_idx on public.memories (person_id, created_at desc);
create index memories_call_id_idx on public.memories (call_id);

-- No policies on purpose: browsers never reach these tables.
alter table public.users enable row level security;
alter table public.people enable row level security;
alter table public.calls enable row level security;
alter table public.memories enable row level security;

revoke all on public.users, public.people, public.calls, public.memories from anon, authenticated;
grant select, insert, update, delete
  on public.users, public.people, public.calls, public.memories to service_role;
