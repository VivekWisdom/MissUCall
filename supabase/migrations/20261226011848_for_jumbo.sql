-- What Jumbo may bring up from something the user kept. Empty until they allow it, one by one.
-- It is what they approved: the line itself, or a short note about a letter, never the letter.
alter table public.moments
  add column for_jumbo text check (char_length(for_jumbo) between 1 and 400);

alter table public.usage
  drop constraint usage_kind_check,
  add constraint usage_kind_check
    check (kind in (
      'visit', 'call', 'clone', 'listen', 'translate', 'dictate', 'month', 'letter', 'note'
    ));
