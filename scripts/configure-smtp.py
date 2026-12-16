"""Configure only Tasks Planner Auth SMTP. Never log credentials or API bodies."""
import argparse, smtplib, ssl, sys
from admin_lib import read_env, save_env, checked_project, request

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('action',choices=['status','apply','verify'])
parser.add_argument('--user',help='Gmail address explicitly confirmed by the operator')
args=parser.parse_args()
values=read_env()
try:
 ref=checked_project(values)
 endpoint='https://api.supabase.com/v1/projects/'+ref+'/config/auth'
 token=values['SUPABASE_ACCESS_TOKEN']
 if args.action=='status':
  config=request(endpoint,token)
  print('SMTP personalizado configurado:',bool(config.get('smtp_host')))
  print('Servidor Gmail:',config.get('smtp_host')=='smtp.gmail.com')
  print('Registro sin confirmación:',bool(config.get('mailer_autoconfirm')))
 else:
  user=(args.user or values.get('SMTP_USER','')).strip()
  password=values.get('SMTP_PASSWORD','').replace(' ','')
  if not user.lower().endswith('@gmail.com') or len(user)>254 or any(c.isspace() for c in user) or len(password)!=16:
   raise ValueError('Faltan SMTP_USER confirmado y SMTP_PASSWORD de aplicación en .env.')
  # Authentication tests credentials without sending any email.
  with smtplib.SMTP('smtp.gmail.com',587,timeout=25) as smtp:
   smtp.ehlo();smtp.starttls(context=ssl.create_default_context());smtp.ehlo();smtp.login(user,password)
  print('Autenticación SMTP con TLS verificada, sin enviar mensajes.')
  if args.action=='apply':
   prior=request(endpoint,token)
   patch={'smtp_host':'smtp.gmail.com','smtp_port':'587','smtp_user':user,'smtp_pass':password,'smtp_admin_email':user,'smtp_sender_name':'Tasks Planner'}
   request(endpoint,token,'PATCH',patch)
   current=request(endpoint,token)
   if any(str(current.get(k))!=str(v) for k,v in patch.items() if k!='smtp_pass'):
    raise RuntimeError('La verificación de configuración SMTP no coincide.')
   if current.get('mailer_autoconfirm')!=prior.get('mailer_autoconfirm'):
    raise RuntimeError('Cambió la política de registro; revisar configuración.')
   save_env({'SMTP_USER':user})
   print('SMTP configurado y releído en Tasks Planner. Política de registro conservada.')
except (smtplib.SMTPException,OSError,RuntimeError,ValueError,KeyError):
 print('No se pudo completar SMTP. Credenciales y respuestas retenidas; no se imprime información sensible.',file=sys.stderr)
 sys.exit(1)
