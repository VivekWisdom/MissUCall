-- Is the app doing what it is for, is something broken, and a stop that outlives a deleted person.

-- One row for each thing that went wrong: what kind and when, and nothing about whom.
create table public.faults (
  id bigint generated always as identity primary key,
  kind text not null check (char_length(kind) between 1 and 30),
  created_at timestamptz not null default now()
);
create index faults_created_at_idx on public.faults (created_at);

alter table public.faults enable row level security;
revoke all on public.faults from anon, authenticated;
grant select, insert, update, delete on public.faults to service_role;

-- When the owner was last told that something is broken, so that it is at most once an hour.
alter table public.users add column fault_told_at timestamptz;

-- People who said "stop calling me" and were deleted afterwards. Only the keyed hash of their
-- number, within one space. Adding someone with that number again brings the stop back.
create table public.stopped_phones (
  user_id bigint not null references public.users (id) on delete cascade,
  phone_key text not null check (char_length(phone_key) between 1 and 200),
  stopped_at timestamptz,
  stop_heard_at timestamptz,
  primary key (user_id, phone_key),
  constraint some_stop check (stopped_at is not null or stop_heard_at is not null)
);

alter table public.stopped_phones enable row level security;
revoke all on public.stopped_phones from anon, authenticated;
grant select, insert, update, delete on public.stopped_phones to service_role;

-- Counted here, so that no row about a person has to leave the database. Sample calls are left out.
-- A call that nobody answered has no outcome. It only counts once its link has ended.
create function public.how_calls_ended(last_days integer)
returns table (outcome text, practice boolean, incoming boolean, calls bigint)
language sql
stable
set search_path = ''
as $$
  select coalesce(c.outcome, 'unanswered'), p.is_practice, c.incoming, count(*)
  from public.calls c
  join public.people p on p.id = c.person_id
  where not c.is_sample
    and c.created_at >= now() - make_interval(days => last_days)
    and (c.outcome is not null or c.created_at < now() - interval '1 hour')
  group by 1, 2, 3;
$$;

create function public.count_faults(last_days integer)
returns table (kind text, times bigint)
language sql
stable
set search_path = ''
as $$
  select f.kind, count(*)
  from public.faults f
  where f.created_at >= now() - make_interval(days => last_days)
  group by 1;
$$;

revoke execute on function public.how_calls_ended(integer) from public, anon, authenticated;
revoke execute on function public.count_faults(integer) from public, anon, authenticated;
grant execute on function public.how_calls_ended(integer) to service_role;
grant execute on function public.count_faults(integer) to service_role;
