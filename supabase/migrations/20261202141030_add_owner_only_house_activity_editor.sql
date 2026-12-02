
create table if not exists public.gs_house_tasks (
 house integer primary key check (house between 1 and 100),
 task_text text not null default '' check (char_length(task_text) <= 1500),
 image_data text check (char_length(image_data) <= 230000),
 updated_at timestamptz not null default now()
);
create table if not exists public.gs_owner (
 id boolean primary key default true check(id = true),
 password_hash text not null,
 updated_at timestamptz not null default now()
);
alter table public.gs_house_tasks enable row level security;
alter table public.gs_owner enable row level security;
revoke all on public.gs_house_tasks,public.gs_owner from public,anon,authenticated;
grant select,insert,update,delete on public.gs_house_tasks,public.gs_owner to service_role;
create or replace function public.gs_owner_verify(p_password text)
returns boolean language sql security invoker set search_path = ''
as $$
 select exists (select 1 from public.gs_owner where id = true and password_hash = extensions.crypt(p_password, password_hash))
$$;
revoke all on function public.gs_owner_verify(text) from public,anon,authenticated;
grant execute on function public.gs_owner_verify(text) to service_role;
create or replace function public.gs_owner_change(p_old text,p_new text)
returns boolean language plpgsql security invoker set search_path = ''
as $$
begin
 if char_length(p_new) < 10 or char_length(p_new)>80 then return false; end if;
 if not public.gs_owner_verify(p_old) then return false; end if;
 update public.gs_owner set password_hash=extensions.crypt(p_new,extensions.gen_salt('bf',10)),updated_at=now() where id=true;
 return found;
end $$;
revoke all on function public.gs_owner_change(text,text) from public,anon,authenticated;
grant execute on function public.gs_owner_change(text,text) to service_role;
