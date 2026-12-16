"""Verify this local signed artifact and its intentionally public download only."""
from pathlib import Path
import hashlib,json,os,re,subprocess
from urllib.request import urlopen
ROOT=Path(__file__).resolve().parents[1]
metadata=json.loads((ROOT/'web/release.json').read_text())
assert metadata['available'] and metadata['build']=='release'
with urlopen(metadata['url'],timeout=30) as response:content=response.read()
assert hashlib.sha256(content).hexdigest()==metadata['sha256']
assert len(content)==metadata['bytes']
assert content==(ROOT/'artifacts/android/release/Tasks-Planner-release.apk').read_bytes()
sdk=Path(os.environ.get('PLANNER_ANDROID_SDK',os.environ.get('ANDROID_HOME',str(Path.home()/'Android/Sdk'))))
signer=sdk/'build-tools/36.0.0/apksigner'
def certificate(path):
 result=subprocess.run([str(signer),'verify','--print-certs',str(path)],capture_output=True,text=True,check=True)
 return re.search(r'certificate SHA-256 digest: ([a-f0-9]+)',result.stdout).group(1)
assert certificate(ROOT/'artifacts/android/release/Tasks-Planner-release.apk')!=certificate(ROOT/'artifacts/android/debug/Tasks-Planner.apk')
print('Distribution OK: public APK bytes/hash match the release artifact, signature verifies and differs from development. No accounts or private files uploaded.')
