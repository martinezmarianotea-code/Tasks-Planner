"""Apply migrations and test roles in a disposable PostgreSQL cluster, never Supabase."""
from pathlib import Path
import subprocess,tempfile
ROOT=Path(__file__).resolve().parents[1]
BOOTSTRAP="""
create role anon nologin; create role authenticated nologin;
create schema auth; grant usage on schema auth to anon,authenticated;
create table auth.users(id uuid primary key,email text,raw_user_meta_data jsonb default '{}',created_at timestamptz default now(),last_sign_in_at timestamptz,deleted_at timestamptz);
create function auth.jwt() returns jsonb language sql stable as $$select coalesce(nullif(current_setting('request.jwt.claims',true),''),'{}')::jsonb$$;
create function auth.uid() returns uuid language sql stable as $$select (auth.jwt()->>'sub')::uuid$$;
"""
CHECKS="""
insert into auth.users(id,email,raw_user_meta_data) values
('11111111-1111-4111-8111-111111111111','a@example.invalid','{"role":"owner"}'),
('22222222-2222-4222-8222-222222222222','b@example.invalid','{}'),
('33333333-3333-4333-8333-333333333333','support@example.invalid','{}'),
('44444444-4444-4444-8444-444444444444','admin@example.invalid','{}'),
('55555555-5555-4555-8555-555555555555','owner@example.invalid','{}');
insert into planner_private.account_roles(user_id,role) values('33333333-3333-4333-8333-333333333333','support'),('44444444-4444-4444-8444-444444444444','admin'),('55555555-5555-4555-8555-555555555555','owner');
set role authenticated;
select set_config('request.jwt.claims','{"sub":"11111111-1111-4111-8111-111111111111"}',false);
do $$begin assert public.planner_role()='member','Metadata cannot confer privileges';end$$;
select public.save_planner_state(-1,'{"tasks":[],"projects":[],"logs":[],"settings":{}}');
select set_config('test.ticket',public.planner_create_ticket('Solicitud de prueba','bug','Mensaje sintético')::text,false);
do $$begin
 assert (select count(*) from public.support_tickets)=1;
 assert (select count(*) from public.support_messages)=1;
 begin perform public.planner_admin_overview();raise exception 'Unexpected admin access';exception when insufficient_privilege then null;end;
 begin perform public.planner_assign_role('11111111-1111-4111-8111-111111111111','admin');raise exception 'Unexpected escalation';exception when insufficient_privilege then null;end;
 begin update public.planner_states set body='{}';raise exception 'Unexpected direct write';exception when insufficient_privilege then null;end;
 begin insert into planner_private.account_roles(user_id,role) values(auth.uid(),'owner');raise exception 'Unexpected role write';exception when insufficient_privilege then null;end;
 begin perform public.save_planner_state(0,'{"tasks":[{"id":"bad\"id","title":"x","duration":30,"priority":2}],"projects":[],"logs":[],"settings":{}}');raise exception 'Unexpected malformed state';exception when invalid_text_representation or invalid_parameter_value then null;end;
end$$;
select set_config('request.jwt.claims','{"sub":"22222222-2222-4222-8222-222222222222"}',false);
do $$begin
 assert (select count(*) from public.planner_states)=0,'No cross-account planner data';
 assert (select count(*) from public.support_tickets)=0,'No cross-account ticket';
 assert (select count(*) from public.support_messages)=0,'No cross-account messages';
 begin perform public.planner_reply_ticket(current_setting('test.ticket')::uuid,'Intrusión');raise exception 'Unexpected ticket access';exception when insufficient_privilege then null;end;
end$$;
select set_config('request.jwt.claims','{"sub":"33333333-3333-4333-8333-333333333333"}',false);
do $$begin
 assert public.planner_role()='support';
 assert (select count(*) from public.support_tickets)=1;
 assert (select count(*) from public.planner_states)=0,'Support cannot inspect plans';
 begin perform public.planner_admin_accounts();raise exception 'Unexpected directory access';exception when insufficient_privilege then null;end;
end$$;
select public.planner_reply_ticket(current_setting('test.ticket')::uuid,'Respuesta sintética');
select public.planner_update_ticket(current_setting('test.ticket')::uuid,'in_progress','high',true);
select set_config('request.jwt.claims','{"sub":"44444444-4444-4444-8444-444444444444"}',false);
do $$begin
 assert public.planner_role()='admin';assert (public.planner_admin_overview()->>'accounts')::int=5;
 assert jsonb_array_length(public.planner_admin_accounts())=5;
 assert (select count(*) from public.planner_states)=0,'Admin cannot inspect plans';
 begin perform public.planner_assign_role('22222222-2222-4222-8222-222222222222','admin');raise exception 'Unexpected admin grant';exception when insufficient_privilege then null;end;
 begin perform public.planner_assign_role('55555555-5555-4555-8555-555555555555','member');raise exception 'Unexpected owner demotion';exception when insufficient_privilege then null;end;
end$$;
select public.planner_assign_role('22222222-2222-4222-8222-222222222222','support');
select set_config('request.jwt.claims','{"sub":"55555555-5555-4555-8555-555555555555"}',false);
select public.planner_assign_role('22222222-2222-4222-8222-222222222222','member');
select public.planner_set_maintenance(true,'Mantenimiento de prueba local');
select set_config('request.jwt.claims','{"sub":"11111111-1111-4111-8111-111111111111"}',false);
do $$begin
 assert (select count(*) from public.planner_states)=1,'Read remains available';
 begin perform public.save_planner_state(0,'{"tasks":[],"projects":[],"logs":[],"settings":{}}');raise exception 'Unexpected write during maintenance';exception when sqlstate 'PT503' then null;end;
 begin perform public.planner_delete_own_account('ELIMINAR');raise exception 'Unexpected deletion without reauth';exception when insufficient_privilege then null;end;
end$$;
select set_config('request.jwt.claims','{"sub":"55555555-5555-4555-8555-555555555555"}',false);
select public.planner_set_maintenance(false,'');
do $$begin assert jsonb_array_length(public.planner_admin_audit())>=5;end$$;
select set_config('request.jwt.claims',jsonb_build_object('sub','11111111-1111-4111-8111-111111111111','amr',jsonb_build_array(jsonb_build_object('method','password','timestamp',extract(epoch from now()))))::text,false);
select public.planner_delete_own_account('ELIMINAR');
do $$begin assert public.planner_role()='anonymous';assert (select count(*) from public.planner_states)=0;end$$;
reset role;
do $$begin assert not exists(select 1 from auth.users where id='11111111-1111-4111-8111-111111111111');assert (select count(*) from public.support_tickets)=0;assert (select count(*) from public.support_messages)=0;end$$;
"""
with tempfile.TemporaryDirectory(prefix='tasks-planner-ops-') as tmp:
 folder=Path(tmp);data=folder/'pgdata';started=False
 def run(args,input=None):
  result=subprocess.run(args,input=input,text=True,capture_output=True)
  if result.returncode:raise RuntimeError(result.stderr or result.stdout)
  return result.stdout
 try:
  run(['initdb','-D',str(data),'-U','postgres','--auth=trust','--no-locale'])
  run(['pg_ctl','-D',str(data),'-l',str(folder/'postgres.log'),'-o',f'-k {folder} -h "" -p 55448','start']);started=True
  command=['psql','-h',str(folder),'-p','55448','-U','postgres','-d','postgres','-v','ON_ERROR_STOP=1','-qAt']
  run(command,input=BOOTSTRAP)
  for migration in sorted((ROOT/'supabase/migrations').glob('*.sql')):run(command,input=migration.read_text())
  run(command,input=CHECKS)
  print('SQL OK: member/support/admin/owner, no metadata escalation, private plans, support isolation, protected roles, maintenance, audit and deletion after reauthentication.')
 finally:
  if started:run(['pg_ctl','-D',str(data),'stop','-m','fast'])
