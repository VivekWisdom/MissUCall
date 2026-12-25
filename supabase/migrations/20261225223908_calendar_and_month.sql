-- What the user wants to be reminded of. The day and the time are on the user's own clock.
create table public.reminders (
  id bigint generated always as identity primary key,
  person_id bigint not null references public.people (id) on delete cascade,
  on_date date not null, -- the first day, when it repeats
  at_time time, -- null: any time that day
  timezone text not null,
  note text check (char_length(note) between 1 and 200),
  repeat text check (repeat in ('daily', 'weekly')), -- null: once
  set_at timestamptz not null default now() -- made, or last changed
);
create index reminders_person_id_idx on public.reminders (person_id);

-- A line the user chose to keep, in their own words. The recording is never kept.
create table public.moments (
  id bigint generated always as identity primary key,
  person_id bigint not null references public.people (id) on delete cascade,
  text text not null check (char_length(text) between 1 and 400),
  created_at timestamptz not null default now()
);
create index moments_person_id_created_at_idx on public.moments (person_id, created_at desc);

-- Each time the two of them talked. people.last_talked_at holds only the latest.
create table public.talks (
  id bigint generated always as identity primary key,
  person_id bigint not null references public.people (id) on delete cascade,
  talked_at timestamptz not null default now()
);
create index talks_person_id_talked_at_idx on public.talks (person_id, talked_at desc);

-- Which lines the open model chose for "This month", so that it is asked once for the same lines.
create table public.months (
  person_id bigint not null references public.people (id) on delete cascade,
  language text not null,
  lines_key text not null, -- a fingerprint of the lines it was given
  picks smallint[] not null, -- which of them, counted from 0
  title text, -- null when it failed a check
  primary key (person_id, language)
);

alter table public.reminders enable row level security;
alter table public.moments enable row level security;
alter table public.talks enable row level security;
alter table public.months enable row level security;
revoke all on public.reminders, public.moments, public.talks, public.months
  from anon, authenticated;
grant select, insert, update, delete
  on public.reminders, public.moments, public.talks, public.months to service_role;

alter table public.usage
  drop constraint usage_kind_check,
  add constraint usage_kind_check
    check (kind in ('visit', 'call', 'clone', 'listen', 'translate', 'dictate', 'month'));
