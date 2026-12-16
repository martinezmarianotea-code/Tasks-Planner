"""Tasks Planner: servidor privado, SQLite y control de versiones optimista."""
import argparse
import hmac
import json
import mimetypes
import secrets
import sqlite3
import threading
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse, unquote
from scripts.local_materials import enumerate_materials

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'
DATA.mkdir(exist_ok=True, mode=0o700)
KEY = DATA / 'access-key'
if not KEY.exists():
    KEY.write_text(secrets.token_urlsafe(32))
    KEY.chmod(0o600)
TOKEN = KEY.read_text().strip()
LOCK = threading.Lock()
DB = DATA / 'planner.sqlite3'
INITIAL = json.loads((ROOT / 'web' / 'initial.js').read_text().removeprefix('export default ').strip().removesuffix(';'))
with sqlite3.connect(DB) as db:
    db.execute('CREATE TABLE IF NOT EXISTS state (id INTEGER PRIMARY KEY, revision INTEGER NOT NULL, body TEXT NOT NULL)')
    db.execute('INSERT OR IGNORE INTO state VALUES (1, 0, ?)', (json.dumps(INITIAL),))

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def reply(self, status, body, mime='application/json'):
        payload = json.dumps(body).encode() if mime == 'application/json' else body
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(payload)))
        self.send_header('Cache-Control', 'no-store' if mime == 'application/json' else 'no-cache')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.end_headers()
        self.wfile.write(payload)

    def authorized(self):
        return hmac.compare_digest(self.headers.get('Authorization', ''), 'Bearer ' + TOKEN)

    def do_GET(self):
        path = unquote(urlparse(self.path).path)
        if path == '/api/materials':
            if not self.authorized():
                return self.reply(401, {'error': 'Vincula este dispositivo con tu clave.'})
            return self.reply(200, enumerate_materials(ROOT / 'materiales'))
        if path == '/api/state':
            if not self.authorized():
                return self.reply(401, {'error': 'Vincula este dispositivo con tu clave.'})
            with sqlite3.connect(DB) as db:
                revision, body = db.execute('SELECT revision, body FROM state WHERE id=1').fetchone()
            return self.reply(200, {'revision': revision, 'state': json.loads(body)})
        base = ROOT / ('materiales' if path.startswith('/materiales/') else 'web')
        relative = path[len('/materiales/'):] if path.startswith('/materiales/') else path.lstrip('/') or 'index.html'
        file = (base / relative).resolve()
        if not file.is_relative_to(base.resolve()) or not file.is_file():
            return self.reply(404, {'error': 'No encontrado'})
        if base.name == 'materiales':
            return self.reply(403, {'error': 'Consulta materiales desde la biblioteca autenticada.'})
        self.reply(200, file.read_bytes(), mimetypes.guess_type(str(file))[0] or 'application/octet-stream')

    def do_POST(self):
        if not self.authorized():
            return self.reply(401, {'error': 'Clave incorrecta.'})
        try:
            size = int(self.headers.get('Content-Length', 0))
            if not 0 < size <= 4_000_000:
                return self.reply(413, {'error': 'Tamaño no permitido'})
            body = json.loads(self.rfile.read(size))
            path = urlparse(self.path).path
            if path == '/api/material':
                file = (ROOT / 'materiales' / body['path']).resolve()
                if not file.is_relative_to((ROOT / 'materiales').resolve()) or not file.is_file():
                    return self.reply(404, {'error': 'Material no encontrado'})
                return self.reply(200, file.read_bytes(), mimetypes.guess_type(str(file))[0] or 'application/octet-stream')
            if path != '/api/state':
                return self.reply(404, {'error': 'No encontrado'})
            state = body['state']
            if not isinstance(state, dict) or not all(isinstance(state.get(k), list) for k in ('tasks','logs','projects')) or not isinstance(state.get('settings'), dict):
                return self.reply(400, {'error': 'Estado inválido'})
            with LOCK, sqlite3.connect(DB) as db:
                revision = db.execute('SELECT revision FROM state WHERE id=1').fetchone()[0]
                if revision != body['revision']:
                    return self.reply(409, {'error': 'Otro dispositivo hizo cambios. Actualiza e intenta otra vez.'})
                db.execute('UPDATE state SET revision=?,body=? WHERE id=1', (revision+1, json.dumps(state)))
            self.reply(200, {'revision': revision+1})
        except (ValueError, KeyError, TypeError):
            self.reply(400, {'error': 'Solicitud inválida'})

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', default=8765, type=int)
    args = parser.parse_args()
    print(f'Tasks Planner: http://{args.host}:{args.port}', flush=True)
    print(f'Clave para vincular dispositivos: {TOKEN}', flush=True)
    ThreadingHTTPServer((args.host, args.port), Handler).serve_forever()
