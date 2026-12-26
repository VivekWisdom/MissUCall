-- Family together: messages in the user's own voice, circles, and a plan for one week.

-- A message that the user heard and approved, and what the person said back. Words only: the sound
-- is made again each time it is played. Taken away after 30 days by the daily clean-up.
create table public.messages (
  id uuid primary key default gen_random_uuid(),
  person_id bigint not null references public.people (id) on delete cascade,
  -- Deleting the voice deletes every message made with it.
  voice_id text not null references public.voices (voice_id) on delete cascade,
  code_key text not null unique, -- a fingerprint of the code in the link
  language text not null check (char_length(language) = 2),
  wrote text not null check (char_length(wrote) between 1 and 300),
  says text not null check (char_length(says) between 1 and 900),
  approved text not null, -- a fingerprint of the words, the language and the voice they heard
  created_at timestamptz not null default now(),
  opens smallint not null default 0,
  opened_at timestamptz,
  answers smallint not null default 0,
  answer text,
  answer_shown text, -- in the language of the user's screens
  answered_at timestamptz,
  urgent boolean not null default false
);
create index messages_person_id_idx on public.messages (person_id, created_at desc);
create index messages_voice_id_idx on public.messages (voice_id);

-- Recording a style again changes the voice in its row, and the old voice is deleted at Sarvam.
create function public.forget_messages_of_old_voice()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  delete from public.messages where voice_id = old.voice_id;
  return new;
end;
$$;
revoke execute on function public.forget_messages_of_old_voice() from public, anon, authenticated;
create trigger voice_changes
  before update of voice_id on public.voices
  for each row
  when (old.voice_id is distinct from new.voice_id)
  execute function public.forget_messages_of_old_voice();

-- People who share out their calls. `callers` are first names, time zones and free times that the
-- user typed: they have no account, and nothing contacts them.
create table public.circles (
  id bigint generated always as identity primary key,
  user_id bigint not null references public.users (id) on delete cascade,
  kind text not null check (kind in ('family', 'friends')),
  name text not null check (char_length(name) between 1 and 40),
  callers jsonb not null default '[]',
  created_at timestamptz not null default now()
);
create index circles_user_id_idx on public.circles (user_id);

-- Only for friends: the family is everyone on the user's list.
create table public.circle_people (
  circle_id bigint not null references public.circles (id) on delete cascade,
  person_id bigint not null references public.people (id) on delete cascade,
  primary key (circle_id, person_id)
);
create index circle_people_person_id_idx on public.circle_people (person_id);

-- At most one plan in use and one being looked at, for each circle.
create table public.week_plans (
  id uuid primary key default gen_random_uuid(),
  circle_id bigint not null references public.circles (id) on delete cascade,
  in_use boolean not null default false,
  starts date not null,
  timezone text not null,
  changes jsonb not null default '[]',
  lines jsonb not null default '{"calls": [], "left_out": []}',
  reminders bigint[] not null default '{}', -- the user's own calls
  session_id text, -- at Sarvam, until the plan is used, dropped or a day old
  created_at timestamptz not null default now(),
  unique (circle_id, in_use)
);

alter table public.messages enable row level security;
alter table public.circles enable row level security;
alter table public.circle_people enable row level security;
alter table public.week_plans enable row level security;
revoke all on public.messages, public.circles, public.circle_people, public.week_plans
  from anon, authenticated;
grant select, insert, update, delete
  on public.messages, public.circles, public.circle_people, public.week_plans to service_role;

alter table public.usage
  drop constraint usage_kind_check,
  add constraint usage_kind_check
    check (kind in (
      'visit', 'call', 'clone', 'listen', 'translate', 'dictate', 'month', 'letter', 'note',
      'message', 'heard', 'plan'
    ));
