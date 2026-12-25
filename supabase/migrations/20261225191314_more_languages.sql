-- Every language that Sarvam speaks, for the screens (users) and the calls (people).
-- core/language.py has the same list, and says which of them calls are offered in.
alter table public.users
  drop constraint users_language_check,
  add constraint users_language_check
    check (language in ('hi', 'en', 'bn', 'ta', 'te', 'kn', 'ml', 'mr', 'gu', 'pa', 'od'));

alter table public.people
  drop constraint people_language_check,
  add constraint people_language_check
    check (language in ('hi', 'en', 'bn', 'ta', 'te', 'kn', 'ml', 'mr', 'gu', 'pa', 'od'));
