import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync,mkdirSync,writeFileSync,readFileSync,existsSync,rmSync,copyFileSync,symlinkSync} from 'node:fs';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
function fixture(run){
 const folder=mkdtempSync(path.join(tmpdir(),'planner-build-'));
 try{mkdirSync(path.join(folder,'web'));mkdirSync(path.join(folder,'scripts'));copyFileSync(new URL('../scripts/build.mjs',import.meta.url),path.join(folder,'scripts/build.mjs'));writeFileSync(path.join(folder,'web/app.js'),'export const fixture=true;');
 const build=(extra={})=>spawnSync(process.execPath,['scripts/build.mjs'],{cwd:folder,encoding:'utf8',env:{...process.env,SUPABASE_URL:'https://fixture.supabase.co',SUPABASE_PUBLISHABLE_KEY:'sb_publishable_fixture_only',...extra}});
 run(folder,build);
 }finally{rmSync(folder,{recursive:true,force:true})}
}
test('build allowlist excludes root files and removes stale generated artifacts',()=>fixture((folder,build)=>{
 writeFileSync(path.join(folder,'.env'),'PRIVATE_FIXTURE=not-a-real-secret');mkdirSync(path.join(folder,'dist'));writeFileSync(path.join(folder,'dist/private.txt'),'stale fixture');
 assert.equal(build().status,0);assert.ok(existsSync(path.join(folder,'dist/app.js')));assert.ok(!existsSync(path.join(folder,'dist/.env')));assert.ok(!existsSync(path.join(folder,'dist/private.txt')));assert.ok(readFileSync(path.join(folder,'dist/config.js'),'utf8').includes('mode":"supabase'));
}));
test('build rejects a hidden file inside public assets',()=>fixture((folder,build)=>{writeFileSync(path.join(folder,'web/.env'),'FIXTURE=1');assert.notEqual(build().status,0);assert.ok(!existsSync(path.join(folder,'dist/.env')))}));
test('build rejects secret keys, elevated JWTs and credential-bearing service URLs',()=>fixture((folder,build)=>{
 const elevated=['e30',Buffer.from(JSON.stringify({role:'service_role'})).toString('base64url'),'fixture'].join('.');
 for(const key of [['sb','secret','fixture_only'].join('_'),elevated,'arbitrary-credential'])assert.notEqual(build({SUPABASE_PUBLISHABLE_KEY:key}).status,0);
 assert.notEqual(build({SUPABASE_URL:'https://user:fixture@fixture.supabase.co'}).status,0);
}));
test('build refuses private-key-shaped asset contents',()=>fixture((folder,build)=>{const marker=['sb','secret','not_a_real_key_fixture'].join('_');writeFileSync(path.join(folder,'web/config.js'),`export default '${marker}';`);assert.notEqual(build().status,0)}));
test('build refuses asset symlinks escaping its input tree',()=>fixture((folder,build)=>{writeFileSync(path.join(folder,'private.js'),'private fixture');symlinkSync(path.join(folder,'private.js'),path.join(folder,'web/link.js'));assert.notEqual(build().status,0)}));
