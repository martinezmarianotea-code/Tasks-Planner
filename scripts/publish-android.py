"""Publish only the signed release APK to an intentionally public artifact bucket."""
import hashlib,json
from pathlib import Path
from admin_lib import ROOT,REF,read_env,checked_project,request
values=read_env();checked_project(values)
apk=ROOT/'artifacts/android/release/Tasks-Planner-release.apk'
if not apk.is_file():raise SystemExit('Compila primero con python3 scripts/android-release.py.')
content=apk.read_bytes();digest=hashlib.sha256(content).hexdigest();version=json.loads((ROOT/'android/version.json').read_text())['version']
checksum=(ROOT/'artifacts/android/release/Tasks-Planner-release.apk.sha256').read_text().split()[0]
if checksum!=digest:raise SystemExit('El APK no coincide con su checksum local.')
keys=request('https://api.supabase.com/v1/projects/'+REF+'/api-keys?reveal=true',values['SUPABASE_ACCESS_TOKEN'])
admin=next(k['api_key'] for k in keys if k.get('name')=='service_role')
base=values['SUPABASE_URL']+'/storage/v1'
buckets=request(base+'/bucket',admin,apikey=admin)
bucket=next((b for b in buckets if b['id']=='app-releases'),None)
if bucket and (not bucket.get('public') or bucket.get('allowed_mime_types')!=['application/vnd.android.package-archive']):raise SystemExit('El bucket existente tiene otra configuración; no se alteró.')
if not bucket:request(base+'/bucket',admin,'POST',{'id':'app-releases','name':'app-releases','public':True,'file_size_limit':10000000,'allowed_mime_types':['application/vnd.android.package-archive']},apikey=admin)
# Content-addressed paths prevent cached APK/checksum mismatches across rebuilds.
name=f'tasks-planner-{version}-{digest[:12]}.apk'
request(base+'/object/app-releases/'+name,admin,'POST',apikey=admin,raw=content,content_type='application/vnd.android.package-archive',extra_headers={'cache-control':'31536000','x-upsert':'true'})
metadata={'available':True,'version':version,'url':base+'/object/public/app-releases/'+name,'sha256':digest,'bytes':len(content),'build':'release'}
(ROOT/'web/release.json').write_text(json.dumps(metadata,indent=2)+'\n')
print('APK release publicado; el bucket contiene únicamente artefactos de distribución, sin datos de cuentas.')
print('Versión:',version,'· SHA-256:',digest)
