-- Someone may need help, on a call that Sarvam Voice Agents answered. Written while they are still on
-- the line, so that the check after the call doesn't alert the user twice, and so that the screen
-- behind the notification knows whom to ring back. Never what was said.
create table public.help_alerts (
  call_id uuid primary key, -- the same one that the call gets once it is over
  user_id bigint not null references public.users (id) on delete cascade,
  person_id bigint references public.people (id) on delete cascade, -- null: not on the user's list
  phone_ending text not null default '' check (phone_ending ~ '^[0-9]{0,4}$'),
  created_at timestamptz not null default now(),
  sent_at timestamptz -- null: no browser of the user's has been reached yet
);
create index help_alerts_user_id_idx on public.help_alerts (user_id);
create index help_alerts_person_id_idx on public.help_alerts (person_id);
create index help_alerts_created_at_idx on public.help_alerts (created_at);

-- No policies on purpose: browsers never reach this table.
alter table public.help_alerts enable row level security;
revoke all on public.help_alerts from anon, authenticated;
grant select, insert, update, delete on public.help_alerts to service_role;
