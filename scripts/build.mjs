import {mkdir,writeFile,readdir,readFile,rm,copyFile} from 'node:fs/promises';
import path from 'node:path';
const url=process.env.SUPABASE_URL,key=process.env.SUPABASE_PUBLISHABLE_KEY;
if(!url||!key)throw new Error('Configura SUPABASE_URL y SUPABASE_PUBLISHABLE_KEY.');
const parsed=new URL(url);
if(parsed.protocol!=='https:'||parsed.username||parsed.password||parsed.search||parsed.hash||parsed.pathname!=='/')throw new Error('Usa el origen HTTPS de Supabase sin rutas ni credenciales.');
if(!/^sb_publishable_[a-zA-Z0-9_-]+$/.test(key)){
 if(key.split('.').length!==3)throw new Error('Solo se permite una publishable key o JWT anon.');
 const payload=JSON.parse(Buffer.from(key.split('.')[1],'base64url').toString());
 if(payload.role!=='anon')throw new Error('Nunca incluyas secret ni service_role en el build.');
}
const publicFile=name=>/^[a-zA-Z0-9_-]+\.(js|css|html|svg|webmanifest|json)$/.test(name);
const files=[];
for(const entry of await readdir('web',{withFileTypes:true})){
 if(entry.isFile()&&publicFile(entry.name))files.push(entry.name);
 else if(entry.isDirectory()&&entry.name==='fonts'){
  for(const font of await readdir('web/fonts',{withFileTypes:true})){
   if(!font.isFile()||!(/^[a-zA-Z0-9_-]+\.(woff2|txt)$/.test(font.name)))throw new Error('Archivo no permitido en fuentes públicas.');
   files.push('fonts/'+font.name);
  }
 }else throw new Error('El directorio web contiene un archivo no autorizado para publicar.');
}
for(const file of files){
 if(!/\.(js|css|html|svg|json|webmanifest|txt)$/.test(file))continue;
 if(/sb_secret_[a-zA-Z0-9_-]{12,}|-----BEGIN (?:RSA |EC )?PRIVATE KEY-----/.test(await readFile(path.join('web',file),'utf8')))throw new Error('Se detectó material secreto en un archivo público.');
}
await rm('dist',{recursive:true,force:true});await mkdir('dist',{recursive:true});
for(const file of files){await mkdir(path.dirname(path.join('dist',file)),{recursive:true});await copyFile(path.join('web',file),path.join('dist',file));}
await writeFile('dist/config.js',`export default ${JSON.stringify({mode:'supabase',url:parsed.origin,key})};\n`);
console.log('Build público generado desde una lista permitida. Solo se incluyó configuración pública.');
