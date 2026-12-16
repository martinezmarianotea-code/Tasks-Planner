const formatters=new Map();
function formatter(zone){if(!formatters.has(zone))formatters.set(zone,new Intl.DateTimeFormat('en-CA',{timeZone:zone,year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'}));return formatters.get(zone)}
export function validZone(zone){if(typeof zone!=='string'||zone.length>100||!/^[A-Za-z0-9_+\-/]+$/.test(zone))return false;try{formatter(zone);return true}catch{return false}}
export function zonedParts(at,zone){return Object.fromEntries(formatter(zone).formatToParts(new Date(at)).filter(p=>p.type!=='literal').map(p=>[p.type,p.value]))}
export function zoneOffset(at,zone){const p=zonedParts(at,zone);return Date.UTC(+p.year,+p.month-1,+p.day,+p.hour,+p.minute,+p.second)-Math.floor(at/1000)*1000}
/* Repeated wall times use their first instant. Missing wall times are rejected. */
const instants=new Map();
export function zonedStamp(day,time,zone){
 if(!zone)return new Date(`${day}T${time}:00`).getTime();
 const cacheKey=zone+'@'+day+'T'+time;if(instants.has(cacheKey))return instants.get(cacheKey);
 const naive=Date.parse(`${day}T${time}:00Z`),offsets=new Set();
 for(let h=-36;h<=36;h+=12)offsets.add(zoneOffset(naive+h*3600000,zone));
 const expected=day+'T'+time;
 const matches=[...offsets].map(offset=>naive-offset).filter(at=>{const p=zonedParts(at,zone);return `${p.year}-${p.month}-${p.day}T${p.hour}:${p.minute}`===expected});
 const result=matches.length?Math.min(...matches):NaN;if(instants.size>10000)instants.clear();instants.set(cacheKey,result);return result;
}
const stamp=at=>new Date(at).toISOString().replace(/[-:]/g,'').slice(0,15);
const offsetText=value=>{const seconds=Math.abs(Math.round(value/1000));return (value<0?'-':'+')+String(Math.floor(seconds/3600)).padStart(2,'0')+String(Math.floor(seconds%3600/60)).padStart(2,'0')+(seconds%60?String(seconds%60).padStart(2,'0'):'')};
const definitions=new Map();
export function timezoneICS(zone){
 if(definitions.has(zone))return definitions.get(zone);
 // Explicit transition definitions cover every date accepted by the planner.
 const from=Date.UTC(1899,11,29),to=Date.UTC(2102,0,2),day=86400000;
 let previous=zoneOffset(from,zone),last=from;
 const lines=['BEGIN:VTIMEZONE',`TZID:${zone}`,'BEGIN:STANDARD','DTSTART:19000101T000000',`TZOFFSETFROM:${offsetText(previous)}`,`TZOFFSETTO:${offsetText(previous)}`,'END:STANDARD'];
 for(let at=from+day;at<=to;at+=day){const offset=zoneOffset(at,zone);if(offset!==previous){let lo=last,hi=at;while(hi-lo>1000){const mid=Math.floor((lo+hi)/2000)*1000;if(zoneOffset(mid,zone)===previous)lo=mid;else hi=mid}lines.push('BEGIN:STANDARD',`DTSTART:${stamp(hi+previous)}`,`TZOFFSETFROM:${offsetText(previous)}`,`TZOFFSETTO:${offsetText(offset)}`,'END:STANDARD');previous=offset}last=at}
 lines.push('END:VTIMEZONE');definitions.set(zone,lines);return lines;
}
export const utcICS=at=>new Date(at).toISOString().replace(/[-:]/g,'').replace(/\.\d{3}/,'');

export function zoneLabel(zone){const names={'America/Mexico_City':'Ciudad de México','America/New_York':'Nueva York','America/Los_Angeles':'Los Ángeles','America/Bogota':'Bogotá','America/Argentina/Buenos_Aires':'Buenos Aires','Europe/Madrid':'Madrid','Europe/London':'Londres','Asia/Tokyo':'Tokio','UTC':'Hora universal'};return names[zone]||String(zone||'').split('/').at(-1).replaceAll('_',' ')}
