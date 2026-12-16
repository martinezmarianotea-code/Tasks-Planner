import test from 'node:test';
import assert from 'node:assert/strict';
import {serviceMessage,describeValue} from '../web/messages.js';
test('los errores de permisos y servidor no exponen mensajes internos',()=>{
 for(const status of [400,401,403,404,409,429,500,503]){const message=serviceMessage('pg_secret_table SELECT JWT internal_key',status,'42501');assert.ok(message.length>10);assert.ok(!/pg_secret|SELECT|JWT|internal_key/.test(message))}
});
test('las diferencias se describen sin identificadores internos y conservan el texto del usuario',()=>{
 const description=describeValue({id:'private-id',title:'Revisión con Ana',done:false,timeZone:'America/Mexico_City',project:'private-project'});
 assert.ok(description.includes('Revisión con Ana'));assert.ok(description.includes('Ciudad de México'));assert.ok(!/private-id|private-project|America\/Mexico_City/.test(description));
});
