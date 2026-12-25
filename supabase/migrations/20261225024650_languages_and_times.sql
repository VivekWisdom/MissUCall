-- The language of the screens (users) and of the call (people), and when each person can talk.
alter table public.users
  add column language text not null default 'en' check (language in ('en', 'bn'));

-- availability holds three lists: usual (weekly times), once (one-off times) and away (dates to
-- avoid). Empty means the user hasn't said, which is not the same as "any time". The API checks
-- what goes in. It replaces good_time, which no new code should read.
alter table public.people
  add column language text not null default 'hi' check (language in ('hi', 'en', 'bn')),
  add column availability jsonb not null default '{"usual": [], "once": [], "away": []}'
    check (jsonb_typeof(availability) = 'object');
