// node web/make-hashes.mjs /path/to/Qwen3-0.6B-Q4_0.gguf /path/to/Qwen3.5-0.8B-Q4_K_M.gguf
// Hugging Faceの各リビジョンのLFS SHA-256と照合したものだけを出力する。
import {createHash} from 'node:crypto';
import {readFileSync,writeFileSync,openSync,readSync,closeSync} from 'node:fs';
import {runInNewContext} from 'node:vm';
const catalog=runInNewContext(readFileSync(new URL('policy.js',import.meta.url),'utf8')+'\nmodelCatalog');
const inputs=process.argv.slice(2);
if(inputs.length!==2)throw Error('軽量版、標準版の順で2つのGGUFを指定してください');
const known=[
 '33bcc57074ec7b6eada5a90651ee546ec0c2b271002c22baf9f1b2dd1e8f75cb',
 'bd258782e35f7f458f8aced1adc053e6e92e89bc735ba3be89d38a06121dc517'
];
const table={};
for(const [index,file] of inputs.entries()){
 const spec=catalog[['lite','cpu'][index]],fd=openSync(file,'r');
 const buf=Buffer.alloc(8*1024*1024),all=createHash('sha256'),chunks=[];
 let offset=0;
 try{
  while(offset<spec.bytes){
   const length=Math.min(buf.length,spec.bytes-offset);
   if(readSync(fd,buf,0,length,offset)!==length)throw Error('ファイルが途中で終了しました');
   all.update(buf.subarray(0,length));
   chunks.push(createHash('sha256').update(buf.subarray(0,length)).digest('base64'));
   offset+=length;
  }
  if(readSync(fd,buf,0,1,offset)||all.digest('hex')!==known[index])throw Error('配布元のファイルと一致しません');
  table[spec.rev+'/'+spec.file]=chunks;
 }finally{closeSync(fd)}
}
writeFileSync(new URL('hashes.js',import.meta.url),'// make-hashes.mjs による生成物。8 MiB単位。'+'\nconst weightHashes='+JSON.stringify(table,null,1)+';\n');

