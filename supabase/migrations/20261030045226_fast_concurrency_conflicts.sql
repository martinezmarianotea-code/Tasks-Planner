-- PT409 responde conflicto HTTP sin activar reintentos de transacción en PostgREST.
create or replace function public.save_planner_state(expected_revision integer, new_body jsonb)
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
 if next_revision is null then raise exception 'Concurrent update; reload before retrying' using errcode='PT409'; end if;
 return jsonb_build_object('revision',next_revision);
end;
$$;
