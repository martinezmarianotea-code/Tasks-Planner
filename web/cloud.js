import {serviceMessage} from './messages.js';
import config from './config.js';
export const cloud = config.mode === 'supabase';
const storageKey = `planner-auth:${config.url || 'local'}`;
let session = null, refreshing = null;
if (cloud) { try { session = JSON.parse(localStorage.getItem(storageKey) || 'null'); } catch {} }
export const account = () => session?.user?.id;
export const currentUser = () => session?.user ? structuredClone(session.user) : null;

export class ApiError extends Error {
  constructor(message, status, code) { super(message); this.status = status; this.code = code; }
}
function save(value) {
  session = value;
  try{if(value)localStorage.setItem(storageKey,JSON.stringify(value));else localStorage.removeItem(storageKey)}catch{/* The current session can still be used when storage is unavailable. */}
}
async function request(path, options = {}) {
  const controller = new AbortController(), timeout = setTimeout(() => controller.abort(), 20000);
  try {
    const response = await fetch(`${config.url}/${path}`, {...options, signal: controller.signal,
      headers: {apikey: config.key, 'Content-Type': 'application/json', ...options.headers}});
    const raw = await response.text();
    let data; try { data = raw ? JSON.parse(raw) : null; } catch { throw new ApiError('Respuesta del servicio no válida. Inténtalo de nuevo.', response.status); }
    if (!response.ok) {
      const code = data?.error_code || data?.code;
      const rawMessage=data?.msg||data?.error_description||data?.message||'';
      const message=path.startsWith('rest/v1/')?serviceMessage(rawMessage,response.status,code):rawMessage||'No se pudo completar la solicitud.';
      throw new ApiError(message, response.status, code);
    }
    return data;
  } catch (error) {
    if (error.name === 'AbortError') throw new ApiError('La conexión tardó demasiado. Conservamos tu formulario; vuelve a intentar.', 0, 'timeout');
    throw error;
  } finally { clearTimeout(timeout); }
}
const auth = (path, body) => request(`auth/v1/${path}`, {method:'POST',body:JSON.stringify(body)});
export async function signIn(email, password) { save(await auth('token?grant_type=password', {email,password})); }
export async function signUp(email, password, displayName='') {
  const data = await auth('signup', {email,password,data:{display_name:displayName.slice(0,80)}});
  if (data.access_token) { save(data); return true; }
  return false;
}
export const recover = email => auth('recover', {email});
export async function accessToken() {
  if (!session) throw new ApiError('Inicia sesión para continuar.',401,'session_missing');
  if (!session.expires_at || session.expires_at < Date.now()/1000 + 60) {
    if (!refreshing) {
      const refreshToken=session.refresh_token, owner=account();
      refreshing=auth('token?grant_type=refresh_token',{refresh_token:refreshToken}).then(value=>{
        if (!session || (owner && account()!==owner)) throw new ApiError('La sesión cambió.',401,'session_changed');
        if (session.refresh_token===refreshToken) save(value);
      }).catch(error=>{
        if ([400,401,403].includes(error.status) && session?.refresh_token===refreshToken) {
          save(null);window.dispatchEvent(new CustomEvent('planner-remote-session',{detail:{previous:owner}}));
        }
        throw error;
      }).finally(()=>refreshing=null);
    }
    await refreshing;
  }
  if (!session) throw new ApiError('Tu sesión terminó. Vuelve a entrar.',401,'session_missing');
  if (!session.user) {
    const identitySession=session;
    const user=await request('auth/v1/user',{headers:{Authorization:`Bearer ${session.access_token}`}});
    if(session!==identitySession)return accessToken();
    session.user=user;save(session);
  }
  return session.access_token;
}
export async function refreshUser() {
  const owner=account(),token=await accessToken();
  const user=await request('auth/v1/user',{headers:{Authorization:`Bearer ${token}`}});
  if(owner && owner!==account())throw new ApiError('La sesión cambió.',401,'session_changed');
  session.user=user;save(session);return currentUser();
}
export async function reauthenticate(password) {
  const owner=account(),email=currentUser()?.email;
  if(!owner || !email)throw new ApiError('Vuelve a iniciar sesión.',401,'session_missing');
  const data=await auth('token?grant_type=password',{email,password});
  if(account()!==owner || data.user?.id!==owner)throw new ApiError('La sesión cambió.',401,'session_changed');
  save(data);
}
async function updateUser(body) {
  const owner=account(),token=await accessToken();
  const user=await request('auth/v1/user',{method:'PUT',headers:{Authorization:`Bearer ${token}`},body:JSON.stringify(body)});
  if(owner!==account())throw new ApiError('La sesión cambió.',401,'session_changed');
  session.user=user;save(session);return currentUser();
}
export async function emailChange(email,password){const owner=account();await reauthenticate(password);if(owner!==account())throw new ApiError('La sesión cambió.',401,'session_changed');return updateUser({email});}
export const updateProfile = displayName => updateUser({data:{display_name:displayName}});
export const passwordUpdate = (password,currentPassword) => updateUser({password,...(currentPassword?{current_password:currentPassword}:{})});
export async function signOut(scope='local') {
  const identitySession=session;
  try { if(session)await request(`auth/v1/logout?scope=${scope==='global'?'global':'local'}`,{method:'POST',headers:{Authorization:`Bearer ${session.access_token}`}}); }
  finally { if(session===identitySession)save(null); }
}
export function acceptRedirect() {
  if(!cloud)return false;
  const params=new URLSearchParams(location.hash.slice(1));
  if(params.get('error')){history.replaceState({},'',location.pathname);throw new ApiError('El enlace no es válido o ha vencido. Solicita uno nuevo.',400,'invalid_link');}
  const token=params.get('access_token'),refresh=params.get('refresh_token');
  if(!token || !refresh)return false;
  save({access_token:token,refresh_token:refresh,expires_at:Math.floor(Date.now()/1000)+Number(params.get('expires_in')||3600)});
  history.replaceState({},'',location.pathname);return ['recovery','invite'].includes(params.get('type'));
}
async function rest(path,options={}) {
  const owner=account(),token=await accessToken();
  if(owner && account()!==owner)throw new ApiError('La cuenta cambió. Vuelve a intentar.',401,'session_changed');
  return request(`rest/v1/${path}`,{...options,headers:{Authorization:`Bearer ${token}`,...options.headers}});
}
export const rpc = (name,body={}) => rest(`rpc/${name}`,{method:'POST',body:JSON.stringify(body)});
export const query = path => rest(path);
export async function readState(initial) {
  await accessToken();
  const rows=await rest('planner_states?select=revision,body&user_id=eq.'+encodeURIComponent(account()));
  return rows.length?{revision:rows[0].revision,state:rows[0].body}:{revision:-1,state:structuredClone(initial)};
}
export const writeState = (state,revision) => rpc('save_planner_state',{expected_revision:revision,new_body:state});
export const serviceStatus = () => request('rest/v1/rpc/planner_service_status',{method:'POST',body:'{}'});
window.addEventListener('storage',event=>{
  if(!cloud || (event.key!==storageKey && event.key!==null))return;
  const previous=account();try{session=JSON.parse(localStorage.getItem(storageKey)||'null')}catch{session=null}
  if(previous && previous===account()){window.dispatchEvent(new Event('planner-profile-change'));return}
  window.dispatchEvent(new CustomEvent('planner-remote-session',{detail:{previous}}));
});
