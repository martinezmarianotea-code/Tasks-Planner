export function quietUntil(at,settings){
 const start=settings.quietStart,end=settings.quietEnd;if(!/^\d{2}:\d{2}$/.test(start||'')||!/^\d{2}:\d{2}$/.test(end||'')||start===end)return at;
 const date=new Date(at),time=date.toTimeString().slice(0,5);
 if(start<end ? time<start||time>=end : time<start&&time>=end)return at;
 if(start>end&&time>=start)date.setDate(date.getDate()+1);
 const [h,m]=end.split(':').map(Number);date.setHours(h,m,0,0);return date.getTime();
}
