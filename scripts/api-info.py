"""Show project endpoint contracts without reading .env or issuing requests."""
import argparse,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--group',choices=['all','cloud','local'],default='all');p.add_argument('--wait',action='store_true');args=p.parse_args()
for group in ['cloud','local']:
 if args.group not in ['all',group]:continue
 spec=json.loads((ROOT/'docs/api'/(group+'.openapi.json')).read_text())
 print('\n'+spec['info']['title']);print(spec['servers'][0]['url'])
 for path,methods in spec['paths'].items():
  for method,op in methods.items():print(f'{method.upper():5} {path:66} {op["summary"]}')
print('\nContrato y permisos: docs/api/README.md. No se hicieron solicitudes ni se leyeron credenciales.')
if args.wait:
 try:input('\nEnter para cerrar…')
 except EOFError:pass
