import test from 'node:test';
import assert from 'node:assert/strict';
import {isStrongPassword,passwordRules} from '../web/passwords.js';
test('las contraseñas débiles y sin diversidad no cumplen la política',()=>{
 for(const value of ['', '123456789012', 'abcdefghijklmnop', 'ABCdef123!', 'ABCDEFGHIJKL!1', 'abcdefghijk!1', 'StrongPassword123'])assert.equal(isStrongPassword(value),false);
 assert.equal(isStrongPassword('UnaClaveLarga!2026'),true);
 assert.equal(passwordRules('UnaClaveLarga!2026').length,5);
});
