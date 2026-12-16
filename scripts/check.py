"""Repeatable local checks; never creates production users or contacts personal accounts."""
import argparse,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--browser',action='store_true');p.add_argument('--sql',action='store_true');args=p.parse_args()
def run(command,environment=None):
 print('Comprobando:', ' '.join(command),flush=True)
 subprocess.run(command,cwd=ROOT,env=environment,check=True)
run(['npm','test'])
for file in sorted(list((ROOT/'web').glob('*.js'))+list((ROOT/'scripts').glob('*.mjs'))):run(['node','--check',str(file.relative_to(ROOT))])
from admin_lib import read_env
values=read_env() if (ROOT/'.env').is_file() else {}
env={key:os.environ[key] for key in ['PATH','HOME','LANG','LC_ALL','TMPDIR','SYSTEMROOT'] if key in os.environ}
env.update({'SUPABASE_URL':values.get('SUPABASE_URL','https://fixture.supabase.co'),'SUPABASE_PUBLISHABLE_KEY':values.get('SUPABASE_PUBLISHABLE_KEY','sb_publishable_fixture_for_checks')})
run(['npm','run','build'],env)
run([sys.executable,'tests/local_api_check.py'])
run([sys.executable,'tests/local_materials_check.py'])
run([sys.executable,'scripts/dev.py','--check'])
if args.browser:
 for name in ['auth_ui_check','responsive_check','appearance_check','calendar_ui_check','planning_tools_ui_check','operations_ui_check','session_ui_check','offline_ui_check','pwa_offline_check']:
  run([sys.executable,'tests/'+name+'.py'],{**os.environ,'PLANNER_LOCAL_ASSETS':'1'})
if args.sql:run([sys.executable,'tests/operations_sql_check.py'])
print('Verificaciones locales completadas. No se ejecutaron pruebas de producción.',flush=True)
