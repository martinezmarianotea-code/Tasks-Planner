-- Public product operations. Privileged roles never come from user_metadata.
create schema if not exists planner_private;
revoke all on schema planner_private from public, anon, authenticated;

create table planner_private.account_roles (
 user_id uuid primary key references auth.users(id) on delete cascade,
 role text not null check (role in ('support','admin','owner')),
 assigned_by uuid references auth.users(id) on delete set null,
 assigned_at timestamptz not null default now()
);
create table planner_private.service_settings (
 id boolean primary key default true check (id),
 maintenance boolean not null default false,
 message text not null default '' check (length(message)<=500),
 updated_at timestamptz not null default now()
);
insert into planner_private.service_settings(id) values(true);
create table planner_private.audit_log (
 id bigint generated always as identity primary key,
 actor_id uuid references auth.users(id) on delete set null,
 action text not null,
 target_id uuid,
 details jsonb not null default '{}'::jsonb,
 created_at timestamptz not null default now()
);
revoke all on all tables in schema planner_private from public, anon, authenticated;
revoke all on all sequences in schema planner_private from public, anon, authenticated;
alter table planner_private.account_roles enable row level security;
alter table planner_private.service_settings enable row level security;
alter table planner_private.audit_log enable row level security;

create function public.planner_role() returns text
language sql stable security definer set search_path='' as $$
 select case when exists(select 1 from auth.users where id=auth.uid()) then
 coalesce((select role from planner_private.account_roles where user_id=auth.uid()),'member') else 'anonymous' end;
$$;
revoke all on function public.planner_role() from public,anon;
grant execute on function public.planner_role() to authenticated;

create function public.planner_service_status() returns jsonb
language sql stable security definer set search_path='' as $$
 select jsonb_build_object('maintenance',maintenance,'message',case when maintenance then message else '' end,'updated_at',updated_at)
 from planner_private.service_settings where id=true;
$$;
revoke all on function public.planner_service_status() from public;
grant execute on function public.planner_service_status() to anon,authenticated;

create table public.support_tickets (
 id uuid primary key default gen_random_uuid(),
 user_id uuid not null references auth.users(id) on delete cascade,
 subject text not null check(length(subject) between 3 and 120),
 category text not null check(category in ('access','calendar','reminders','sync','bug','idea','other')),
 status text not null default 'open' check(status in ('open','in_progress','waiting','closed')),
 priority text not null default 'normal' check(priority in ('low','normal','high')),
 assigned_to uuid references auth.users(id) on delete set null,
 created_at timestamptz not null default now(),
 updated_at timestamptz not null default now()
);
create index support_tickets_user_updated on public.support_tickets(user_id,updated_at desc);
create index support_tickets_status_updated on public.support_tickets(status,updated_at desc);
create table public.support_messages (
 id uuid primary key default gen_random_uuid(),
 ticket_id uuid not null references public.support_tickets(id) on delete cascade,
 author_id uuid references auth.users(id) on delete set null,
 author_role text not null,
 body text not null check(length(body) between 1 and 6000),
 created_at timestamptz not null default now()
);
create index support_messages_ticket_created on public.support_messages(ticket_id,created_at);
alter table public.support_tickets enable row level security;
alter table public.support_messages enable row level security;
revoke all on public.support_tickets,public.support_messages from public,anon,authenticated;
grant select on public.support_tickets,public.support_messages to authenticated;
create policy "ticket own or authorized support" on public.support_tickets for select to authenticated
using(user_id=(select auth.uid()) or (select public.planner_role()) in ('support','admin','owner'));
create policy "messages in accessible tickets" on public.support_messages for select to authenticated
using(exists(select 1 from public.support_tickets t where t.id=ticket_id));

create function public.planner_create_ticket(ticket_subject text,ticket_category text,message_body text) returns uuid
language plpgsql security definer set search_path='' as $$
declare ticket_id uuid; caller uuid:=auth.uid();
begin
 if caller is null or public.planner_role()='anonymous' then raise exception 'Authentication required' using errcode='42501'; end if;
 if ticket_subject is null or length(trim(ticket_subject)) not between 3 and 120 or message_body is null or length(trim(message_body)) not between 1 and 6000 or ticket_category not in ('access','calendar','reminders','sync','bug','idea','other') or ticket_category is null then raise exception 'Invalid support request' using errcode='22023'; end if;
 perform pg_advisory_xact_lock(hashtextextended(caller::text,0));
 if (select count(*) from public.support_tickets where user_id=caller and created_at>now()-interval '1 hour')>=3 then raise exception 'Wait before opening another request' using errcode='PT429'; end if;
 insert into public.support_tickets(user_id,subject,category) values(caller,trim(ticket_subject),ticket_category) returning id into ticket_id;
 insert into public.support_messages(ticket_id,author_id,author_role,body) values(ticket_id,caller,public.planner_role(),trim(message_body));
 return ticket_id;
end;
$$;

create function public.planner_reply_ticket(request_id uuid,message_body text) returns uuid
language plpgsql security definer set search_path='' as $$
declare ticket public.support_tickets; caller_role text:=public.planner_role(); message_id uuid;
begin
 select * into ticket from public.support_tickets where id=request_id for update;
 if auth.uid() is null or caller_role='anonymous' or ticket.id is null or (ticket.user_id<>auth.uid() and caller_role not in ('support','admin','owner')) then raise exception 'Request unavailable' using errcode='42501'; end if;
 if ticket.status='closed' then raise exception 'Reopen the request before replying' using errcode='22023'; end if;
 if message_body is null or length(trim(message_body)) not between 1 and 6000 then raise exception 'Invalid message' using errcode='22023'; end if;
 if (select count(*) from public.support_messages where author_id=auth.uid() and created_at>now()-interval '1 minute')>=10 then raise exception 'Wait before replying again' using errcode='PT429'; end if;
 insert into public.support_messages(ticket_id,author_id,author_role,body) values(request_id,auth.uid(),caller_role,trim(message_body)) returning id into message_id;
 update public.support_tickets set status=case when ticket.user_id=auth.uid() then 'open' else 'waiting' end,updated_at=now() where id=request_id;
 if ticket.user_id<>auth.uid() then insert into planner_private.audit_log(actor_id,action,target_id,details) values(auth.uid(),'support.reply',ticket.user_id,jsonb_build_object('ticket_id',request_id)); end if;
 return message_id;
end;
$$;

create function public.planner_update_ticket(request_id uuid,new_status text,new_priority text default null,assign_to_me boolean default false) returns void
language plpgsql security definer set search_path='' as $$
declare ticket public.support_tickets; caller_role text:=public.planner_role();
begin
 select * into ticket from public.support_tickets where id=request_id for update;
 if auth.uid() is null or caller_role='anonymous' or ticket.id is null or (ticket.user_id<>auth.uid() and caller_role not in ('support','admin','owner')) then raise exception 'Request unavailable' using errcode='42501'; end if;
 if new_status is null or new_status not in ('open','in_progress','waiting','closed') or (new_priority is not null and new_priority not in ('low','normal','high')) then raise exception 'Invalid request state' using errcode='22023'; end if;
 if caller_role='member' and (new_status not in ('open','closed') or new_priority is not null or assign_to_me) then raise exception 'Insufficient permissions' using errcode='42501'; end if;
 update public.support_tickets set status=new_status,priority=coalesce(new_priority,priority),assigned_to=case when assign_to_me then auth.uid() else assigned_to end,updated_at=now() where id=request_id;
 insert into planner_private.audit_log(actor_id,action,target_id,details) values(auth.uid(),'support.status',ticket.user_id,jsonb_build_object('ticket_id',request_id,'status',new_status));
end;
$$;

create function public.planner_admin_overview() returns jsonb
language plpgsql stable security definer set search_path='' as $$
begin
 if public.planner_role() not in ('admin','owner') then raise exception 'Insufficient permissions' using errcode='42501'; end if;
 return jsonb_build_object('accounts',(select count(*) from auth.users where deleted_at is null),'active_last_7_days',(select count(*) from public.planner_states where updated_at>now()-interval '7 days'),'plans',(select count(*) from public.planner_states),'open_tickets',(select count(*) from public.support_tickets where status<>'closed'),'state_bytes',(select coalesce(sum(octet_length(body::text)),0) from public.planner_states),'maintenance',public.planner_service_status());
end;
$$;

create function public.planner_admin_accounts(search_text text default '',page_offset integer default 0) returns jsonb
language plpgsql stable security definer set search_path='' as $$
declare rows jsonb;
begin
 if public.planner_role() not in ('admin','owner') then raise exception 'Insufficient permissions' using errcode='42501'; end if;
 if length(coalesce(search_text,''))>120 or page_offset<0 or page_offset>100000 then raise exception 'Invalid filter' using errcode='22023'; end if;
 select coalesce(jsonb_agg(row_to_json(r)),'[]'::jsonb) into rows from (
 select u.id,u.email,left(coalesce(u.raw_user_meta_data->>'display_name',''),80) as display_name,u.created_at,u.last_sign_in_at,coalesce(a.role,'member') as role
 from auth.users u left join planner_private.account_roles a on a.user_id=u.id where u.deleted_at is null and (coalesce(search_text,'')='' or strpos(lower(coalesce(u.email,'')),lower(search_text))>0)
 order by u.created_at desc limit 25 offset page_offset
 ) r;
 return rows;
end;
$$;

create function public.planner_assign_role(target_user uuid,new_role text) returns void
language plpgsql security definer set search_path='' as $$
declare caller_role text:=public.planner_role(); target_role text;
begin
 if caller_role not in ('admin','owner') then raise exception 'Insufficient permissions' using errcode='42501'; end if;
 if target_user=auth.uid() then raise exception 'Cannot change your own role' using errcode='42501'; end if;
 if new_role is null or new_role not in ('member','support','admin') or (caller_role='admin' and new_role='admin') then raise exception 'Insufficient permissions' using errcode='42501'; end if;
 if not exists(select 1 from auth.users where id=target_user and deleted_at is null) then raise exception 'Account unavailable' using errcode='22023'; end if;
 select role into target_role from planner_private.account_roles where user_id=target_user for update;
 if target_role='owner' or (caller_role='admin' and target_role='admin') then raise exception 'Protected role' using errcode='42501'; end if;
 if new_role='member' then delete from planner_private.account_roles where user_id=target_user;
 else insert into planner_private.account_roles(user_id,role,assigned_by) values(target_user,new_role,auth.uid()) on conflict(user_id) do update set role=excluded.role,assigned_by=excluded.assigned_by,assigned_at=now(); end if;
 insert into planner_private.audit_log(actor_id,action,target_id,details) values(auth.uid(),'role.change',target_user,jsonb_build_object('from',coalesce(target_role,'member'),'to',new_role));
end;
$$;

create function public.planner_set_maintenance(enabled boolean,public_message text default '') returns void
language plpgsql security definer set search_path='' as $$
begin
 if public.planner_role() not in ('admin','owner') then raise exception 'Insufficient permissions' using errcode='42501'; end if;
 if enabled is null or public_message is null or length(public_message)>500 then raise exception 'Invalid maintenance settings' using errcode='22023'; end if;
 update planner_private.service_settings set maintenance=enabled,message=trim(public_message),updated_at=now() where id=true;
 insert into planner_private.audit_log(actor_id,action,details) values(auth.uid(),'maintenance.change',jsonb_build_object('enabled',enabled));
end;
$$;

create function public.planner_admin_audit(page_offset integer default 0) returns jsonb
language plpgsql stable security definer set search_path='' as $$
declare rows jsonb;
begin
 if public.planner_role() not in ('admin','owner') then raise exception 'Insufficient permissions' using errcode='42501'; end if;
 if page_offset<0 or page_offset>100000 then raise exception 'Invalid offset' using errcode='22023'; end if;
 select coalesce(jsonb_agg(row_to_json(r)),'[]'::jsonb) into rows from(select id,actor_id,action,target_id,details,created_at from planner_private.audit_log order by id desc limit 50 offset page_offset)r;
 return rows;
end;
$$;

create function public.planner_delete_own_account(confirmation text) returns void
language plpgsql security definer set search_path='' as $$
declare caller uuid:=auth.uid(); fresh_password boolean;
begin
 if caller is null or public.planner_role()='anonymous' then raise exception 'Authentication required' using errcode='42501'; end if;
 if public.planner_role()='owner' then raise exception 'Transfer ownership before deleting this account' using errcode='42501'; end if;
 if confirmation is distinct from 'ELIMINAR' then raise exception 'Confirmation required' using errcode='22023'; end if;
 select exists(select 1 from jsonb_array_elements(coalesce(auth.jwt()->'amr','[]'::jsonb))m where m->>'method'='password' and case when jsonb_typeof(m->'timestamp')='number' then (m->>'timestamp')::numeric>extract(epoch from now()-interval '10 minutes') else false end) into fresh_password;
 if not fresh_password then raise exception 'Sign in again with your password before deleting your account' using errcode='42501'; end if;
 insert into planner_private.audit_log(actor_id,action,target_id) values(caller,'account.delete',caller);
 delete from auth.users where id=caller;
end;
$$;

-- The only client write path checks the identity itself, revision, size and types.
revoke insert,update,delete on public.planner_states from authenticated;
create or replace function public.save_planner_state(expected_revision integer,new_body jsonb) returns jsonb
language plpgsql security definer set search_path='' as $$
declare next_revision integer; caller uuid:=auth.uid(); item jsonb;
begin
 if caller is null or not exists(select 1 from auth.users where id=caller and deleted_at is null) then raise exception 'Authentication required' using errcode='42501'; end if;
 if (select maintenance from planner_private.service_settings where id=true) and public.planner_role() not in ('admin','owner') then raise exception 'El servicio está en mantenimiento. Tus datos siguen disponibles para consulta.' using errcode='PT503'; end if;
 if new_body is null or jsonb_typeof(new_body)<>'object' or octet_length(new_body::text)>4000000 or jsonb_typeof(new_body->'tasks') is distinct from 'array' or jsonb_typeof(new_body->'projects') is distinct from 'array' or jsonb_typeof(new_body->'logs') is distinct from 'array' or jsonb_typeof(new_body->'settings') is distinct from 'object' then raise exception 'Invalid planner state' using errcode='22023'; end if;
 if jsonb_array_length(new_body->'tasks')>10000 or jsonb_array_length(new_body->'projects')>1000 or jsonb_array_length(new_body->'logs')>100000 then raise exception 'Planner state limit exceeded' using errcode='22023'; end if;
 if (new_body?'events' and jsonb_typeof(new_body->'events')<>'array') or (new_body?'notes' and jsonb_typeof(new_body->'notes')<>'array') or (new_body?'reminderStatus' and jsonb_typeof(new_body->'reminderStatus')<>'object') then raise exception 'Invalid planner collections' using errcode='22023'; end if;
 if coalesce(jsonb_array_length(new_body->'events'),0)>5000 or coalesce(jsonb_array_length(new_body->'notes'),0)>5000 then raise exception 'Planner collection limit exceeded' using errcode='22023'; end if;
 for item in select value from jsonb_array_elements(new_body->'projects') loop
  if jsonb_typeof(item)<>'object' or coalesce(item->>'id','')!~'^[a-zA-Z0-9_-]{1,120}$' or jsonb_typeof(item->'name') is distinct from 'string' or length(item->>'name')>200 or coalesce(item->>'color','')!~'^#[a-fA-F0-9]{6}$' or jsonb_typeof(item->'active') is distinct from 'boolean' then raise exception 'Invalid project' using errcode='22023'; end if;
 end loop;
 for item in select value from jsonb_array_elements(new_body->'tasks') loop
  if jsonb_typeof(item)<>'object' or coalesce(item->>'id','')!~'^[a-zA-Z0-9_-]{1,120}$' or jsonb_typeof(item->'title') is distinct from 'string' or length(item->>'title') not between 1 and 200 or jsonb_typeof(item->'duration') is distinct from 'number' or jsonb_typeof(item->'priority') is distinct from 'number' then raise exception 'Invalid task' using errcode='22023'; end if;
  if (item->>'duration')::numeric not between 1 and 100000 or (item->>'priority')::numeric not in (1,2,3) then raise exception 'Invalid task range' using errcode='22023'; end if;
 end loop;
 for item in select value from jsonb_array_elements(coalesce(new_body->'events','[]'::jsonb)) union all select value from jsonb_array_elements(coalesce(new_body->'notes','[]'::jsonb)) loop
  if jsonb_typeof(item)<>'object' or coalesce(item->>'id','')!~'^[a-zA-Z0-9_-]{1,120}$' or jsonb_typeof(item->'title') is distinct from 'string' or length(item->>'title') not between 1 and 200 then raise exception 'Invalid calendar or note item' using errcode='22023'; end if;
 end loop;
 if expected_revision=-1 then
  insert into public.planner_states(user_id,revision,body) values(caller,0,new_body) on conflict(user_id) do nothing returning revision into next_revision;
 else
  update public.planner_states set body=new_body,revision=revision+1,updated_at=now() where user_id=caller and revision=expected_revision returning revision into next_revision;
 end if;
 if next_revision is null then raise exception 'Concurrent update; reload before retrying' using errcode='PT409'; end if;
 return jsonb_build_object('revision',next_revision);
end;
$$;

revoke all on function public.planner_create_ticket(text,text,text),public.planner_reply_ticket(uuid,text),public.planner_update_ticket(uuid,text,text,boolean),public.planner_admin_overview(),public.planner_admin_accounts(text,integer),public.planner_assign_role(uuid,text),public.planner_set_maintenance(boolean,text),public.planner_admin_audit(integer),public.planner_delete_own_account(text),public.save_planner_state(integer,jsonb) from public,anon;
grant execute on function public.planner_create_ticket(text,text,text),public.planner_reply_ticket(uuid,text),public.planner_update_ticket(uuid,text,text,boolean),public.planner_admin_overview(),public.planner_admin_accounts(text,integer),public.planner_assign_role(uuid,text),public.planner_set_maintenance(boolean,text),public.planner_admin_audit(integer),public.planner_delete_own_account(text),public.save_planner_state(integer,jsonb) to authenticated;
