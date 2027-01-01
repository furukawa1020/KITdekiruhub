// 本体は8MiBごとに確定する。全体のコピーや、保存エラー後の再ダウンロードを避ける。
function weightStore(spec,cache,request,report=()=>{},unit=8*1024*1024){
 const {path,rev,file,bytes}=spec;
 const url='https://huggingface.co/unsloth/'+path+'/resolve/'+rev+'/'+file;
 const legacy=url.replace('/'+rev+'/','/main/');
 const key=start=>url+'?chunk='+unit+'-'+start;
 const size=start=>Math.min(unit,bytes-start);
 const magic=buf=>buf[0]===71&&buf[1]===71&&buf[2]===85&&buf[3]===70;
 async function saved(){
  if(!cache)return 0;
  const keys=new Set((await cache.keys()).map(r=>r.url));
  let offset=0;
  while(offset<bytes&&keys.has(key(offset)))offset+=size(offset);
  return offset;
 }
 async function read(){
  let offset=0,writable=!!cache;
  const parts=[];
  const status=(stage,loaded)=>report({stage,loaded,total:bytes,temporary:!writable});
  while(cache&&offset<bytes){
   try{
    const response=await cache.match(key(offset));
    if(!response)break;
    const blob=await response.blob();
    if(blob.size!==size(offset)||(!offset&&!magic(new Uint8Array(await blob.slice(0,4).arrayBuffer())))){
     await cache.delete(key(offset));break;
    }
    parts.push(blob);offset+=blob.size;status('restore',offset);
   }catch{writable=false;break}
  }
  async function receive(){
   const res=await request(url,offset?{headers:{Range:'bytes='+offset+'-'}}:{});
   if(!res.ok||!res.body)throw Error('download');
   const range=res.headers.get('content-range');
   const expected='bytes '+offset+'-'+(bytes-1)+'/'+bytes;
   if((res.status!==200&&res.status!==206)||(res.status===206&&range&&range!==expected)){
    await res.body.cancel();throw Error('range');
   }
   // 配信元がRangeに非対応なら同じストリームの保存済み部分だけ読み飛ばす。
   let skip=res.status===200?offset:0;
   const reader=res.body.getReader();
   let buf=new Uint8Array(size(offset)),used=0;
   try{
    status('transfer',offset);
    while(offset<bytes){
     const {value,done}=await reader.read();
     if(done)throw Error('download');
     let pos=Math.min(skip,value.length);skip-=pos;
     while(pos<value.length){
      const n=Math.min(value.length-pos,buf.length-used);
      buf.set(value.subarray(pos,pos+n),used);pos+=n;used+=n;
      if(!offset&&used>=4&&!magic(buf))throw Error('format');
      if(used!==buf.length)break;
      if(offset+used===bytes&&pos!==value.length)throw Error('range');
      const blob=new Blob([buf]);
      if(writable){
       try{await cache.put(key(offset),new Response(blob))}catch{writable=false}
      }
      parts.push(blob);offset+=used;used=0;
      if(offset<bytes)buf=new Uint8Array(size(offset));
     }
     status('transfer',offset+used);
    }
   }finally{await reader.cancel().catch(()=>{})}
  }
  for(let attempt=0;offset<bytes;attempt++){
   try{await receive()}catch(err){
    if(attempt||err.name==='AbortError'||['format','range'].includes(err.message))throw err;
    status('retry',offset);
    await new Promise(resolve=>setTimeout(resolve,500));
   }
  }
  return [new Blob(parts)];
 }
 return {read,saved,legacy};
}
