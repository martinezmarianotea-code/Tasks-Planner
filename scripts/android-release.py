"""Build a signed Android release. Private signing material stays only in .env."""
import base64,os,secrets,subprocess,tempfile,hashlib,json
from pathlib import Path
from admin_lib import ROOT,read_env,save_env
values=read_env()
with tempfile.TemporaryDirectory(prefix='tasks-planner-signing-') as temporary:
 folder=Path(temporary);keystore=folder/'release.p12'
 password=values.get('ANDROID_RELEASE_STORE_PASSWORD')
 encoded=values.get('ANDROID_RELEASE_KEYSTORE_BASE64')
 if bool(password)!=bool(encoded):raise SystemExit('Configuración de firma incompleta. No se regeneró la clave.')
 if not encoded:
  password=secrets.token_urlsafe(48)
  env={**os.environ,'PLANNER_ANDROID_STORE_PASSWORD':password}
  command=['keytool','-genkeypair','-keystore',str(keystore),'-storetype','PKCS12','-storepass:env','PLANNER_ANDROID_STORE_PASSWORD','-keypass:env','PLANNER_ANDROID_STORE_PASSWORD','-alias','tasksplanner-release','-dname','CN=Tasks Planner Release','-keyalg','RSA','-keysize','3072','-validity','10000','-noprompt']
  result=subprocess.run(command,env=env,capture_output=True,text=True)
  if result.returncode:raise SystemExit('No se pudo preparar la firma; no se imprimen credenciales.')
  keystore.chmod(0o600)
  save_env({'ANDROID_RELEASE_STORE_PASSWORD':password,'ANDROID_RELEASE_KEYSTORE_BASE64':base64.b64encode(keystore.read_bytes()).decode()})
  print('Firma release creada y guardada únicamente en .env (600). Conserva un respaldo privado de .env.')
 else:
  keystore.write_bytes(base64.b64decode(encoded));keystore.chmod(0o600)
 env={**os.environ,'PLANNER_ANDROID_STORE_PASSWORD':password,'PLANNER_ANDROID_KEYSTORE':str(keystore)}
 result=subprocess.run(['bash','android/build.sh','--release'],cwd=ROOT,env=env,capture_output=True,text=True)
 if result.returncode:raise SystemExit('Falló la compilación release. La salida se retuvo para no exponer configuración de firma.')
 apk=ROOT/'artifacts/android/release/Tasks-Planner-release.apk';digest=hashlib.sha256(apk.read_bytes()).hexdigest()
 (ROOT/'artifacts/android/release/Tasks-Planner-release.apk.sha256').write_text(digest+'  Tasks-Planner-release.apk\n')
 print(json.dumps({'artifact':str(apk.relative_to(ROOT)),'version':json.loads((ROOT/'android/version.json').read_text())['version'],'sha256':digest,'bytes':apk.stat().st_size}))
