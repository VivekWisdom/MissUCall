-- First-time setup. It opens by itself until the user finishes it or puts it off.
alter table public.users
  add column setup_step text not null default 'how'
    check (setup_step in ('how', 'kept', 'name', 'sound', 'voice', 'people', 'practice', 'ready', 'done')),
  add column setup_paused boolean not null default false;

-- Everyone who is already here knows the app.
update public.users set setup_step = 'done';
