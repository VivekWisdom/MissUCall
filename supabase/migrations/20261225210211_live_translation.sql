-- The user asked for the AI to stay on calls with this person and translate. Off unless they do,
-- because without it the AI leaves as soon as the two of them are talking.
alter table public.people
  add column translate_calls boolean not null default false;
