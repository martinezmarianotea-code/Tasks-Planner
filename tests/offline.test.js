import test from 'node:test';
import assert from 'node:assert/strict';
import {mergePlans,mergeIntegrity,equal} from '../web/offline.js';
const base=()=>({tasks:[{id:'a',title:'Original',project:'p',priority:2,duration:30}],projects:[{id:'p',name:'Personal'}],events:[],notes:[],logs:[],settings:{focus:40},timer:null});
test('combina cambios de distintos campos y entidades sin duplicar registros',()=>{
 const b=base(),l=structuredClone(b),r=structuredClone(b);l.tasks[0].title='Título local';r.tasks[0].priority=3;l.notes.push({id:'n',title:'Nota'});r.logs.push({id:'log',seconds:30});l.logs.push({id:'log',seconds:30});
 const result=mergePlans(b,l,r);assert.equal(result.conflicts.length,0);assert.equal(result.state.tasks[0].title,'Título local');assert.equal(result.state.tasks[0].priority,3);assert.equal(result.state.notes.length,1);assert.equal(result.state.logs.length,1);
});
test('eliminar frente a editar conserva conflicto y admite elección explícita',()=>{
 const b=base(),l=structuredClone(b),r=structuredClone(b);l.tasks=[];r.tasks[0].title='Remoto';const result=mergePlans(b,l,r);assert.equal(result.conflicts.length,1);const key=result.conflicts[0].key;
 assert.equal(mergePlans(b,l,r,{[key]:'local'}).state.tasks.length,0);assert.equal(mergePlans(b,l,r,{[key]:'remote'}).state.tasks[0].title,'Remoto');
});
test('no cambia sus entradas, no confunde diferencias de orden en objetos y separa tiempos concurrentes',()=>{
 const b=base(),l=structuredClone(b),r=structuredClone(b);l.tasks[0].title='Local';r.tasks[0].title='Remoto';const before=JSON.stringify([b,l,r]);const result=mergePlans(b,l,r);assert.equal(result.conflicts.length,1);assert.equal(JSON.stringify([b,l,r]),before);assert.ok(equal({a:1,b:2},{b:2,a:1}));
 l.timer={id:'local'};r.timer={id:'remote'};assert.ok(mergePlans(b,l,r).conflicts.some(c=>c.path[0]==='timer'));
});
test('resolución completa e integridad detectan referencias perdidas',()=>{
 const b=base(),l=structuredClone(b),r=structuredClone(b);l.tasks[0].title='Local';r.tasks[0].title='Remoto';assert.deepEqual(mergePlans(b,l,r,{'*':'local'}).state,l);assert.deepEqual(mergePlans(b,l,r,{'*':'remote'}).state,r);
 r.projects=[];assert.ok(mergeIntegrity(r));r.projects=b.projects;r.tasks[0].dependencies=['missing'];assert.ok(mergeIntegrity(r));
});
test('timestamps distintos no fuerzan conflicto y los arrays sin ID conservan resolución explícita',()=>{
 const b=base(),l=structuredClone(b),r=structuredClone(b);b.tasks[0].updatedAt=1;l.tasks[0].updatedAt=2;r.tasks[0].updatedAt=3;l.tasks[0].title='Local';r.tasks[0].priority=3;assert.equal(mergePlans(b,l,r).conflicts.length,0);
 b.tasks[0].subtasks=[];l.tasks[0].subtasks=[{title:'A'}];r.tasks[0].subtasks=[{title:'B'}];assert.ok(mergePlans(b,l,r).conflicts.some(c=>c.path.at(-1)==='subtasks'));
});
