-- Age as a group, never a birthday. Empty for people added before this: only is_adult is known.
-- It is where a call starts from. The two switches belong to each person.
alter table public.people
  add column age_group text
    check (age_group in ('under_13', '13_17', '18_39', '40_59', '60_74', '75_plus')),
  add column speak_slower boolean not null default false,
  add column wait_longer boolean not null default false,
  -- Mood notes and chats depend on is_adult, so the two can never disagree.
  add constraint people_age_group_matches_is_adult
    check (age_group is null or is_adult = (age_group not in ('under_13', '13_17')));
