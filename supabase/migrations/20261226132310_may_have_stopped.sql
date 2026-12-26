-- When someone who rang the number that Jumbo answers may have said "stop calling me". Those words
-- are read only after the call, so nobody can ask them whether they meant it. Our calls pause until
-- the user has asked them. Null once they agree again. A stop said on one of our own calls, or in
-- the phone app, still goes to stopped_at, for good.
alter table public.people add column stop_heard_at timestamptz;
