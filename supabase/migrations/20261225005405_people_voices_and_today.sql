-- One saved voice per opening style. A voice can't be stored without the time of consent.
create table public.voices (
  id bigint generated always as identity primary key,
  user_id bigint not null references public.users (id) on delete cascade,
  style text not null check (style in ('warm', 'neutral', 'happy', 'expressive', 'sad')),
  voice_id text not null unique, -- the cloned voice at Sarvam
  consent_at timestamptz not null,
  created_at timestamptz not null default now(),
  unique (user_id, style)
);

alter table public.voices enable row level security;
revoke all on public.voices from anon, authenticated;
grant select, insert, update, delete on public.voices to service_role;

-- The first voice was recorded warmly, so it becomes the warm one.
insert into public.voices (user_id, style, voice_id, consent_at)
  select id, 'warm', voice_id, voice_consent_at from public.users where voice_id is not null;

alter table public.users drop constraint voice_needs_consent;
alter table public.users drop column voice_id;

alter table public.people
  add column every_days integer not null default 7 check (every_days between 1 and 90),
  add column good_time text not null default 'any'
    check (good_time in ('any', 'morning', 'afternoon', 'evening')),
  add column opening_style text not null default 'warm'
    check (opening_style in ('warm', 'neutral', 'happy', 'expressive', 'sad')),
  add column snoozed_until timestamptz, -- "Not today" on the Today screen
  add column mood_refused_at timestamptz; -- they said no themselves, so the user can't undo it

-- Until now only the person could turn the mood note off.
update public.people set mood_refused_at = now(), mood_enabled = true where not mood_enabled;
