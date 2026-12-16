-- Una fila de estado por cuenta; concurrencia optimista compartida entre dispositivos.
create table public.planner_states (
 user_id uuid primary key references auth.users(id) on delete cascade,
 revision integer not null default 0 check (revision >= 0),
 body jsonb not null check (jsonb_typeof(body) = 'object' and octet_length(body::text) <= 4000000),
 updated_at timestamptz not null default now()
);
alter table public.planner_states enable row level security;
revoke all on public.planner_states from anon, authenticated;
grant select, insert, update on public.planner_states to authenticated;
create policy "read own state" on public.planner_states for select to authenticated using ((select auth.uid()) = user_id);
create policy "insert own state" on public.planner_states for insert to authenticated with check ((select auth.uid()) = user_id);
create policy "update own state" on public.planner_states for update to authenticated using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);
create function public.save_planner_state(expected_revision integer, new_body jsonb)
returns jsonb language plpgsql security invoker set search_path = '' as $$
declare next_revision integer;
begin
 if auth.uid() is null then raise exception 'Authentication required' using errcode='42501'; end if;
 if jsonb_typeof(new_body->'tasks') is distinct from 'array' or jsonb_typeof(new_body->'projects') is distinct from 'array' or jsonb_typeof(new_body->'logs') is distinct from 'array' or jsonb_typeof(new_body->'settings') is distinct from 'object' then raise exception 'Invalid planner state' using errcode='22023'; end if;
 if expected_revision = -1 then
  insert into public.planner_states (user_id,revision,body) values(auth.uid(),0,new_body) on conflict (user_id) do nothing returning revision into next_revision;
 else
  update public.planner_states set body=new_body,revision=revision+1,updated_at=now() where user_id=auth.uid() and revision=expected_revision returning revision into next_revision;
 end if;
 if next_revision is null then raise exception 'Concurrent update; reload before retrying' using errcode='40001'; end if;
 return jsonb_build_object('revision',next_revision);
end;
$$;
revoke all on function public.save_planner_state(integer,jsonb) from public, anon;
grant execute on function public.save_planner_state(integer,jsonb) to authenticated;
