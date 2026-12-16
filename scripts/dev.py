#!/usr/bin/env python3
"""Start a project-local development server without sourcing administrative secrets."""
import argparse, os, subprocess, sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--mode',choices=['cloud','local'],default='cloud',help='cloud: same Supabase account; local: separate private SQLite')
parser.add_argument('--port',type=int,default=8765)
parser.add_argument('--check',action='store_true',help='Validate launcher inputs without starting or opening private data')
args=parser.parse_args()
if not 1024<=args.port<=65535:parser.error('El puerto debe estar entre 1024 y 65535.')
if args.check:
 assert (ROOT/'server.py').is_file() and (ROOT/'web/index.html').is_file()
 print('Lanzador válido. Modo:',args.mode,'· Puerto:',args.port)
 sys.exit(0)
os.chdir(ROOT)
print('Tasks Planner · desarrollo',flush=True)
print(f'URL: http://127.0.0.1:{args.port}',flush=True)
print('Endpoints: docs/api/README.md · Arquitectura: docs/ARQUITECTURA.md',flush=True)
print('Ver endpoints: python3 scripts/api-info.py',flush=True)
print('Cerrar: Ctrl+C. El servidor se limita a este equipo.',flush=True)
if args.mode=='cloud':
 from admin_lib import read_env
 values=read_env()
 public={key:values[key] for key in ['SUPABASE_URL','SUPABASE_PUBLISHABLE_KEY']}
 environment={key:os.environ[key] for key in ['PATH','HOME','LANG','LC_ALL','TMPDIR','SYSTEMROOT','TERM'] if key in os.environ}
 try:subprocess.run(['npm','run','build'],cwd=ROOT,env={**environment,**public},check=True)
 except (subprocess.CalledProcessError,FileNotFoundError):raise SystemExit('No se pudo generar la vista previa; revisa Node y las variables públicas de .env.')
 print('Modo nube: misma cuenta y datos que producción. Las acciones afectan tu cuenta real.',flush=True)
 os.execv(sys.executable,[sys.executable,'-m','http.server',str(args.port),'--bind','127.0.0.1','--directory',str(ROOT/'dist')])
else:
 print('Modo local: SQLite privado separado de Supabase.',flush=True)
 os.execv(sys.executable,[sys.executable,str(ROOT/'server.py'),'--host','127.0.0.1','--port',str(args.port)])
