-- When Jumbo brought up a kept thing, so that later calls leave it out. Allowing it again clears it.
alter table public.moments
  add column told_at timestamptz;
