-- One phone number for everyone, and Jumbo ringing an ordinary phone. Both are off until the server's
-- own settings switch them on.

-- The user's two switches for the phone line. Off until they turn them on themselves.
alter table public.users
  add column line_on boolean not null default false, -- their people may reach them on the shared number
  add column only_my_people boolean not null default false; -- on a line of their own, others are turned away

-- On the shared number a call is known only by who rings, so their key is looked up in every space.
create index people_phone_key_idx on public.people (phone_key) where phone_key is not null;

-- The code holds the list of kinds. A list here too had to be written again for each new one.
alter table public.usage
  drop constraint usage_kind_check,
  add constraint usage_kind_check check (kind ~ '^[a-z_]{1,30}$');

-- Each time the user had Jumbo ring someone's ordinary phone. Never the number, also not scrambled.
create table public.phone_rings (
  id uuid primary key,
  person_id bigint not null references public.people (id) on delete cascade,
  on_day date not null, -- where the person lives
  created_at timestamptz not null default now(),
  attempt_id text, -- Sarvam's name for it. Null: it may never have been placed
  state text not null default 'ringing'
    check (state in ('ringing', 'connected', 'no_answer', 'busy', 'failed')),
  unique (person_id, on_day) -- one try a day, whatever a browser or our code repeats
);

-- No policies on purpose: browsers never reach this table.
alter table public.phone_rings enable row level security;
revoke all on public.phone_rings from anon, authenticated;
grant select, insert, update, delete on public.phone_rings to service_role;
