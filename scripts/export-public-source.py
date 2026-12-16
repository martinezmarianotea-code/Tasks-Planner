"""Export a clean working-tree snapshot, with no Git history or private context."""
from pathlib import Path
import json,re,subprocess,zipfile
ROOT=Path(__file__).resolve().parents[1]
ROOT_FILES={'README.md','COMO-USAR.md','leeme.md','package.json','vercel.json','.gitignore','.env.example','requirements-dev.txt','CONTRIBUTING.md','SECURITY.md','LICENSE','artifacts/README.md'}
DOCS={'PLAN-FUNCIONES.md','OPERACION.md','PUBLICACION.md','ARQUITECTURA.md','VERIFICACION-2026-10-31.md'}
files=[]
for name in ROOT_FILES:
 path=ROOT/name
 if path.is_file():files.append(path)
for folder in ['web','android/src','android/res','scripts','tests','supabase','.github','docs/api']:
 for path in (ROOT/folder).rglob('*'):
  relative=path.relative_to(ROOT)
  if path.is_file() and not path.is_symlink() and '__pycache__' not in relative.parts and path.suffix not in {'.pyc','.p12','.jks','.apk'}:files.append(path)
for name in ['android/build.sh','android/AndroidManifest.xml','android/version.json']:
 files.append(ROOT/name)
for name in DOCS:
 path=ROOT/'docs'/name
 if path.is_file():files.append(path)
secret=re.compile(rb'sb_secret_[A-Za-z0-9_-]{12,}|-----BEGIN (?:RSA |EC )?PRIVATE KEY-----')
for path in files:
 if path.name=='.env' or secret.search(path.read_bytes()):raise SystemExit('Material no permitido en la exportación pública; no se creó el archivo.')
output=ROOT/'exports';output.mkdir(exist_ok=True)
archive=output/'Tasks-Planner-source.zip'
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED) as target:
 for path in sorted(set(files)):target.write(path,Path('Tasks-Planner')/path.relative_to(ROOT))
 commit=subprocess.run(['git','rev-parse','--short','HEAD'],cwd=ROOT,capture_output=True,text=True,check=True).stdout.strip()
 target.writestr('Tasks-Planner/SOURCE-EXPORT.json',json.dumps({'workingTreeSnapshot':True,'baseCommit':commit,'includesGitHistory':False,'includesPrivateContext':False},indent=2))
print('Fuente exportada:',archive.relative_to(ROOT),'· Archivos:',len(set(files)))
