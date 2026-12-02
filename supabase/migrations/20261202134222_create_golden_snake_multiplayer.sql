
create table if not exists public.gs_rooms (
  code text primary key check (code ~ '^[A-Z0-9]{8}$'),
  host_token text not null,
  guest_token text,
  host_name text not null,
  guest_name text,
  host_pos int not null default 0 check (host_pos between 0 and 100),
  guest_pos int not null default 0 check (guest_pos between 0 and 100),
  current_turn smallint not null default 1 check (current_turn in (1,2)),
  winner smallint check (winner in (1,2)),
  last_roll smallint,
  last_player smallint,
  last_from int,
  last_landing int,
  last_to int,
  jump_kind text,
  version int not null default 1,
  updated_at timestamptz not null default now(),
  created_at timestamptz not null default now()
);
alter table public.gs_rooms enable row level security;
revoke all on public.gs_rooms from public, anon, authenticated;
grant select,insert,update,delete on public.gs_rooms to service_role;
create index if not exists gs_rooms_updated_idx on public.gs_rooms(updated_at);
create or replace function public.gs_action(p_action text,p_code text,p_token text,p_name text default null)
returns jsonb language plpgsql security invoker set search_path = ''
as $$
declare
  r public.gs_rooms%rowtype;
  v_player int;
  v_roll int;
  v_new int;
  v_landing int;
  v_jump text;
begin
  if p_action = 'create' then
    if p_code !~ '^[A-Z0-9]{8}$' or length(p_token)<20 or length(trim(coalesce(p_name,'')))=0 then
      raise exception 'اطلاعات ساخت بازی معتبر نیست';
    end if;
    insert into public.gs_rooms(code,host_token,host_name)
    values(p_code,p_token,left(trim(p_name),25));
    select * into r from public.gs_rooms where code=p_code;
    v_player := 1;
  else
    select * into r from public.gs_rooms where code=p_code for update;
    if not found then raise exception 'اتاق پیدا نشد'; end if;
    if p_action='join' then
      if length(p_token)<20 or length(trim(coalesce(p_name,'')))=0 then
        raise exception 'نام بازیکن معتبر نیست';
      end if;
      if r.guest_token is not null then raise exception 'این اتاق دو بازیکن دارد'; end if;
      if r.host_token=p_token then raise exception 'بازیکن تکراری'; end if;
      update public.gs_rooms set guest_token=p_token, guest_name=left(trim(p_name),25),updated_at=now(), version=version+1 where code=p_code;
      v_player := 2;
    else
      if p_token = r.host_token then v_player := 1;
      elsif p_token = r.guest_token and r.guest_token is not null then v_player := 2;
      else raise exception 'دسترسی به اتاق مجاز نیست'; end if;
      if p_action = 'roll' then
        if r.guest_token is null then raise exception 'منتظر ورود بازیکن دوم بمانید'; end if;
        if r.winner is not null then raise exception 'بازی تمام شده است'; end if;
        if r.current_turn <> v_player then raise exception 'هنوز نوبت شما نیست'; end if;
        v_roll := floor(random()*6)::int+1;
        v_new := case when v_player=1 then r.host_pos else r.guest_pos end;
        v_landing := case when v_new+v_roll > 100 then v_new else v_new+v_roll end;
        v_new := case v_landing
          when 3 then 22 when 8 then 30 when 20 then 41 when 27 then 56
          when 36 then 57 when 50 then 72 when 63 then 81 when 71 then 92 when 80 then 99
          when 17 then 7 when 34 then 12 when 48 then 26 when 62 then 19
          when 75 then 53 when 88 then 67 when 96 then 74 when 98 then 79
          else v_landing end;
        v_jump := case when v_new>v_landing then 'ladder' when v_new<v_landing then 'snake' else null end;
        update public.gs_rooms set
          host_pos=case when v_player=1 then v_new else host_pos end,
          guest_pos=case when v_player=2 then v_new else guest_pos end,
          current_turn=case when v_player=1 then 2 else 1 end,
          winner=case when v_new=100 then v_player else null end,
          last_roll=v_roll,last_player=v_player,
          last_from=case when v_player=1 then r.host_pos else r.guest_pos end,
          last_landing=v_landing,last_to=v_new,jump_kind=v_jump,
          updated_at=now(),version=version+1 where code=p_code;
      elsif p_action='reset' then
        if v_player<>1 then raise exception 'فقط سازنده اتاق می‌تواند بازی را از نو شروع کند'; end if;
        update public.gs_rooms set
          host_pos=0,guest_pos=0,current_turn=1,winner=null,last_roll=null,
          last_player=null,last_from=null,last_landing=null,last_to=null,
          jump_kind=null,updated_at=now(),version=version+1 where code=p_code;
      elsif p_action <> 'state' then raise exception 'درخواست ناشناخته'; end if;
    end if;
    select * into r from public.gs_rooms where code=p_code;
  end if;
  return jsonb_build_object(
    'code',r.code,'player',v_player,
    'host_name',r.host_name,'guest_name',r.guest_name,
    'host_pos',r.host_pos,'guest_pos',r.guest_pos,
    'turn',r.current_turn,'winner',r.winner,
    'last_roll',r.last_roll,'last_player',r.last_player,
    'last_from',r.last_from,'last_landing',r.last_landing,'last_to',r.last_to,
    'jump_kind',r.jump_kind,'version',r.version,'updated_at',r.updated_at
  );
exception when unique_violation then
  raise exception 'کد اتاق تکراری است، دوباره تلاش کنید';
end
$$;
revoke all on function public.gs_action(text,text,text,text) from public, anon,authenticated;
grant execute on function public.gs_action(text,text,text,text) to service_role;
