-- Tablas nuevas sin permisos automáticos para clientes API.
alter default privileges for role postgres in schema public revoke all on tables from anon, authenticated;
alter default privileges for role postgres in schema public revoke all on sequences from anon, authenticated;
alter default privileges for role postgres in schema public revoke execute on functions from public, anon, authenticated;

-- Aplicar RLS automáticamente a nuevas tablas propias en public.
create function public.planner_enable_rls_on_new_tables()
returns event_trigger language plpgsql security definer set search_path = '' as $$
declare command record;
begin
 for command in select * from pg_event_trigger_ddl_commands() loop
  if command.schema_name = 'public' and command.object_type in ('table','partitioned table') then
   execute format('alter table %s enable row level security',command.object_identity);
  end if;
 end loop;
end;
$$;
revoke all on function public.planner_enable_rls_on_new_tables() from public, anon, authenticated;
create event trigger planner_auto_rls on ddl_command_end
when tag in ('CREATE TABLE','CREATE TABLE AS','SELECT INTO')
execute function public.planner_enable_rls_on_new_tables();
