-- A letter or a recipe, read from a photo. Only the text is kept, and it is longer than a moment.
alter table public.moments
  add column is_letter boolean not null default false,
  drop constraint moments_text_check,
  add constraint moments_text_check
    check (char_length(text) between 1 and case when is_letter then 4000 else 400 end);

alter table public.usage
  drop constraint usage_kind_check,
  add constraint usage_kind_check
    check (kind in ('visit', 'call', 'clone', 'listen', 'translate', 'dictate', 'month', 'letter'));
