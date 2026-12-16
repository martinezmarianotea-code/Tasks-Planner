"""Explicit first-owner assignment; no first-signup or user-metadata promotion."""
import argparse
from admin_lib import read_env,checked_project,query,literal
parser=argparse.ArgumentParser(description='Asigna el primer propietario a una cuenta existente por correo exacto.')
parser.add_argument('--email',required=True)
args=parser.parse_args();email=args.email.strip()
if '@' not in email or len(email)>254:raise SystemExit('Correo no válido.')
values=read_env();checked_project(values)
# All conditions and the mutation happen under one transaction lock.
sql=f"""begin;
select set_config('planner.bootstrap_email',{literal(email)},true);
do $$
declare target uuid;
begin
 perform pg_advisory_xact_lock(81102261);
 if exists(select 1 from planner_private.account_roles where role='owner') then raise exception 'Ya existe un propietario; no se asignó otro automáticamente';end if;
 if (select count(*) from auth.users where lower(email)=lower(current_setting('planner.bootstrap_email')) and deleted_at is null)<>1 then raise exception 'Se requiere una única cuenta registrada con el correo indicado';end if;
 select id into target from auth.users where lower(email)=lower(current_setting('planner.bootstrap_email')) and deleted_at is null;
 if target is null then raise exception 'La cuenta debe registrarse antes de asignarle este rol';end if;
 insert into planner_private.account_roles(user_id,role) values(target,'owner');
 insert into planner_private.audit_log(action,target_id) values('owner.bootstrap',target);
end;
$$;
commit;"""
query(values,sql)
print('Propietario inicial asignado a la cuenta indicada. Acción registrada; ningún dato del plan fue consultado.')
