"""Lista proyectos sin imprimir credenciales; lee el token de .env local."""
import json
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
root = Path(__file__).resolve().parents[1]
values = {}
for line in (root / '.env').read_text().splitlines():
    if '=' in line and not line.lstrip().startswith('#'):
        k, v = line.split('=', 1)
        values[k.strip()] = v.strip().strip('\"\'')
request = Request('https://api.supabase.com/v1/projects', headers={'Authorization': 'Bearer ' + values['SUPABASE_ACCESS_TOKEN']})
try:
    with urlopen(request, timeout=30) as response:
        projects = json.load(response)
    print(json.dumps([{k: p.get(k) for k in ('id', 'name', 'region', 'status', 'organization_id')} for p in projects], indent=2))
except HTTPError as error:
    raise SystemExit(f'Supabase devolvió HTTP {error.code}; no se imprimieron credenciales.')
except URLError:
    raise SystemExit('No se pudo conectar con la API de Supabase.')
