-- What the user reads after a call, in the language of their screens. By language, then by line:
-- {"ta": {"Went to the temple.": "..."}}. It holds only lines that the user may already see, and
-- goes when the call goes.
alter table public.calls add column translations jsonb not null default '{}';

alter table public.usage
  drop constraint usage_kind_check,
  add constraint usage_kind_check
    check (kind in ('visit', 'call', 'clone', 'listen', 'translate'));
