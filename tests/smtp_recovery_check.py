"""Real SMTP recovery/email-change check; only nonce aliases and disposable Auth users.
Reads IMAP messages addressed to those exact aliases, never other message bodies.
Credentials, mailbox addresses, passwords and action links are never printed.
"""
import sys, secrets, time, imaplib, ssl, email, html, re
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from admin_lib import read_env,checked_project,request,REF
from browser_runtime import chromium_path

v=read_env();created=[];mailbox=None;message_uids=set()
local,domain=v['SMTP_USER'].split('@');nonce=secrets.token_hex(7)
addresses=[local.split('+')[0]+'+planner-'+nonce+'-'+str(i)+'@'+domain for i in range(2)]
base=v['SUPABASE_URL'];public=v['SUPABASE_PUBLISHABLE_KEY'];admin=None

def received(address,kind,timeout=100):
 deadline=time.monotonic()+timeout
 while time.monotonic()<deadline:
  mailbox.select('INBOX',readonly=False)
  status,data=mailbox.uid('search',None,'TO','"'+address+'"')
  if status!='OK':raise RuntimeError('No se pudo consultar el alias temporal.')
  for uid in data[0].split():
   status,parts=mailbox.uid('fetch',uid,'(BODY.PEEK[])')
   if status!='OK':continue
   raw=next((part[1] for part in parts if isinstance(part,tuple)),b'')
   msg=email.message_from_bytes(raw)
   if address.lower() not in str(msg.get('To','')).lower():continue
   message_uids.add(uid)
   bodies=[]
   for part in msg.walk():
    if part.get_content_type() in ['text/plain','text/html']:
     bodies.append((part.get_payload(decode=True) or b'').decode(part.get_content_charset() or 'utf-8',errors='replace'))
   for link in re.findall(r'https://[^\s<>"\']+',html.unescape('\n'.join(bodies))):
    parsed=urlsplit(link);query=parse_qs(parsed.query)
    if parsed.netloc==REF+'.supabase.co' and parsed.path=='/auth/v1/verify' and query.get('type')==[kind]:return link
  time.sleep(5)
 raise RuntimeError('No llegó el mensaje al alias temporal dentro del plazo.')

try:
 checked_project(v)
 keys=request('https://api.supabase.com/v1/projects/'+REF+'/api-keys?reveal=true',v['SUPABASE_ACCESS_TOKEN'])
 admin=next(k['api_key'] for k in keys if k.get('name')=='service_role')
 # Establish access before creating any fixture or sending a message.
 mailbox=imaplib.IMAP4_SSL('imap.gmail.com',993,ssl_context=ssl.create_default_context(),timeout=25)
 mailbox.login(v['SMTP_USER'],v['SMTP_PASSWORD'])
 password='Aa1!'+secrets.token_urlsafe(24);new_password='Bb2!'+secrets.token_urlsafe(24)
 user=request(base+'/auth/v1/admin/users',admin,'POST',{'email':addresses[0],'password':password,'email_confirm':True},apikey=admin)
 created.append(user['id'])
 request(base+'/auth/v1/recover',public,'POST',{'email':addresses[0]},apikey=public)
 link=received(addresses[0],'recovery')
 print('Correo de recuperación recibido en el alias temporal; ningún mensaje personal fue leído.',flush=True)
 from playwright.sync_api import sync_playwright
 with sync_playwright() as p:
  browser=p.chromium.launch(headless=True,executable_path=chromium_path(p))
  context=browser.new_context(service_workers='block');page=context.new_page()
  page.goto(link,wait_until='networkidle')
  page.locator('#reset-password-form').wait_for()
  page.locator('#reset-password-form [name=password]').fill(new_password)
  page.locator('#reset-password-form [name=confirm]').fill(new_password)
  page.get_by_role('button',name='Guardar contraseña',exact=True).click()
  page.locator('#reset-password-form').wait_for(state='hidden')
  session=request(base+'/auth/v1/token?grant_type=password',public,'POST',{'email':addresses[0],'password':new_password},apikey=public)
  assert session['user']['id']==user['id']
  print('Enlace real y cambio de contraseña completados en navegador; acceso nuevo verificado.',flush=True)
  token=session['access_token']
  page.locator('.person').click();page.locator('#change-email-form [name=email]').fill(addresses[1]);page.locator('#change-email-form [name=password]').fill(new_password);page.get_by_role('button',name='Solicitar cambio de correo',exact=True).click()
  from playwright.sync_api import expect
  expect(page.locator('#change-email-form [data-feedback]')).to_contain_text('confirma ambos enlaces')
  for address in addresses:
   confirmation=received(address,'email_change')
   page.goto(confirmation,wait_until='networkidle')
  updated=request(base+'/auth/v1/user',token,apikey=public)
  assert updated['id']==user['id'] and updated['email']==addresses[1]
  session=request(base+'/auth/v1/token?grant_type=password',public,'POST',{'email':addresses[1],'password':new_password},apikey=public)
  assert session['user']['id']==user['id']
  browser.close()
 print('Cambio de correo confirmado en ambas direcciones y acceso nuevo verificado.',flush=True)
except Exception:
 print('La prueba de correo no se completó. Detalles sensibles retenidos.',file=sys.stderr)
 sys.exit(1)
finally:
 failures=[]
 for uid in created:
  try:request(base+'/auth/v1/admin/users/'+uid,admin,'DELETE',apikey=admin)
  except Exception:failures.append('auth')
 if mailbox:
  try:
   mailbox.select('INBOX',readonly=False)
   # UID EXPUNGE targets only fixture messages, never other deleted mail.
   for uid in message_uids:
    if mailbox.uid('store',uid,'+FLAGS.SILENT','(\\Deleted)')[0]!='OK':raise RuntimeError('No se pudo retirar un mensaje temporal.')
    if mailbox.uid('expunge',uid)[0]!='OK':raise RuntimeError('No se pudo retirar un mensaje temporal.')
   mailbox.logout()
  except Exception:failures.append('mail')
 if failures:raise SystemExit('Revisar limpieza de fixtures; no se muestran identificadores ni mensajes.')
 print('Fixtures de Auth y mensajes temporales retirados.',flush=True)
