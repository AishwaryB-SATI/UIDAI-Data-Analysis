export const SERV=['Enrolment','Demographic','Biometric'];
export const axes=['day','region','state','district','age_field'];
export const dimension=['service',...axes,'month'];
export function decode(service,obj){
 const dict=obj.dict,c=obj.columns;
 if(c.length!==6 || c.some(a=>a.length!==c[5].length))throw Error('Malformed dataset');
 return c[5].map((activity,i)=>({service,day:dict.day[c[0][i]],region:dict.region[c[1][i]],state:dict.state[c[2][i]],district:dict.district[c[3][i]],age_field:dict.age_field[c[4][i]],activity,month:dict.day[c[0][i]].slice(0,7)}));
}
export function filter(rows,f){return rows.filter(r=>(!f.from||r.day>=f.from)&&(!f.to||r.day<=f.to)&&['service','region','state','district','age_field'].every(k=>!f[k]||f[k]===r[k]));}
export function group(rows,keys){const m=new Map();for(const r of rows){const vals=keys.map(k=>r[k]),id=JSON.stringify(vals);let v=m.get(id);if(!v){v=Object.fromEntries(keys.map((k,i)=>[k,vals[i]]));v.activity=0;m.set(id,v)}v.activity+=r.activity}return [...m.values()]}
export function csv(rows,keys){const enc=v=>'"'+String(v??'').replaceAll('"','""')+'"';return [keys.join(','),...rows.map(r=>keys.map(k=>enc(r[k])).join(','))].join('\n')}
