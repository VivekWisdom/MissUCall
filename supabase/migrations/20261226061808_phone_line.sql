-- A number people can ring when the user can't answer. Sarvam Voice Agents takes the call.

-- Only a keyed hash of a phone number is kept, and its last four digits to show. Never the number.
alter table public.people
  add column phone_key text,
  add column phone_ending text check (phone_ending ~ '^[0-9]{4}$'),
  add constraint phone_has_both check ((phone_key is null) = (phone_ending is null));
create unique index people_one_phone_per_user on public.people (user_id, phone_key);

-- They rang the user, rather than the app ringing them.
alter table public.calls add column incoming boolean not null default false;

-- Calls from numbers that aren't on the user's list. No transcript, as everywhere else.
create table public.other_calls (
  id uuid primary key,
  user_id bigint not null references public.users (id) on delete cascade,
  created_at timestamptz not null,
  phone_ending text not null,
  urgent boolean not null default false, -- they described an emergency
  recap text not null default 'writing' check (recap in ('none', 'writing', 'ready', 'failed')),
  notes jsonb not null default '[]'
);
create index other_calls_user_id_created_at_idx on public.other_calls (user_id, created_at desc);

-- No policies on purpose: browsers never reach this table.
alter table public.other_calls enable row level security;
revoke all on public.other_calls from anon, authenticated;
grant select, insert, update, delete on public.other_calls to service_role;
