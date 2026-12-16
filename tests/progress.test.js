import test from 'node:test';
import assert from 'node:assert/strict';
import {weekSummary} from '../web/progress.js';
test('resumen semanal incluye siete fechas consecutivas y suma solo trabajo válido',()=>{
 const days=weekSummary([{day:'2026-10-30',type:'work',seconds:1200},{day:'2026-10-30',type:'work',seconds:600},{day:'2026-10-30',type:'work',seconds:-600},{day:'2026-10-30',type:'sleep',seconds:28800},{day:'2026-10-30',type:'complete'},{day:'2026-10-01',type:'work',seconds:600}], '2026-10-30');
 assert.equal(days.length,7);assert.equal(days[0].day,'2026-10-24');assert.equal(days[6].minutes,30);assert.equal(days[6].completed,1);assert.equal(days[0].minutes,0);
});

test('comparación excluye pausas, evita duplicados y limita las tareas diarias a hoy',async()=>{
 const {focusComparison}=await import('../web/progress.js');
 const state={tasks:[{id:'a',title:'Proyecto',duration:60},{id:'b',title:'Diaria',duration:20,daily:true}],logs:[{id:'1',task:'a',type:'work',seconds:1800,day:'2026-10-29'},{id:'1',task:'a',type:'work',seconds:1800,day:'2026-10-29'},{id:'2',task:'b',type:'work',seconds:600,day:'2026-10-29'},{id:'3',task:'b',type:'work',seconds:300,day:'2026-10-30'},{id:'4',task:'a',type:'rest',seconds:600,day:'2026-10-30'}]};
 const rows=focusComparison(state,'2026-10-30');assert.equal(rows[0].actual,30);assert.equal(rows[1].actual,5);
});
