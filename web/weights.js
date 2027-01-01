// 8 MiBごとに照合・保存する。ネットワークでは隣接区間をまとめる。
// Workerにはこの関数だけを渡すため、外部の状態には依存しない。
function weightStore(spec,cache,request,report=()=>{},unit=8*1024*1024){
 const {path,rev,file,bytes,hashes,cacheOnly}=spec;
 const url='https://huggingface.co/unsloth/'+path+'/resolve/'+rev+'/'+file;
 const legacy=url.replace('/'+rev+'/','/main/');
 const stamp='X-Inshi-Chunk-SHA256';
 const key=i=>url+'?chunk='+unit+'-'+i*unit;
 const size=i=>Math.min(unit,bytes-i*unit);
 const blocks=Array.from({length:Math.ceil(bytes/unit)},(_,i)=>i);
 const locks=globalThis.navigator?.locks;
 const connection=globalThis.navigator?.connection;
 const slow=spec.economy||connection?.saveData||/2g|3g/.test(connection?.effectiveType||'');
 const parallel=slow||blocks.length<=3?1:3;
 const lockName='inshi:'+rev+':'+file;
 async function saved(){
  if(!cache)return 0;
  const keys=new Set((await cache.keys()).map(r=>r.url));
  return blocks.reduce((n,i)=>n+(keys.has(key(i))?size(i):0),0);
 }
 async function remove(){
  const purge=async()=>{for(const i of blocks)await cache.delete(key(i))};
  if(locks)return locks.request(lockName,{ifAvailable:true},lock=>{
   if(!lock)throw Error('busy');
   return purge();
  });
  return purge();
 }
 async function verify(i,buf){
  if(buf.length!==size(i))throw Error('download');
  if(!i&&(buf[0]!==71||buf[1]!==71||buf[2]!==85||buf[3]!==70))throw Error('format');
  if(hashes){
   const data=await crypto.subtle.digest('SHA-256',buf);
   if(btoa(String.fromCharCode(...new Uint8Array(data)))!==hashes[i])throw Error('checksum');
  }
 }
 async function run(){
  const parts=[],partial=new Map();
  const record=(i,blob)=>new Response(blob,{headers:hashes?{[stamp]:hashes[i]}:{}});
  let loaded=0,writable=!!cache,stopped=false;
  const status=stage=>report({stage,loaded:loaded+[...partial.values()].reduce((a,b)=>a+b,0),
   total:bytes,temporary:!writable});
  if(cache){
   status('verify');
   // 最大3ブロックを並行して読み、保存領域の読み込みと照合の待ちを重ねる。
   const pending=blocks.slice();
   async function restore(){
    while(pending.length){
     const i=pending.shift();
     let entry;
     try{entry=await cache.match(key(i))}catch{writable=false;break}
     if(!entry)continue;
     try{
      const blob=await entry.blob();
      if(blob.size!==size(i))throw Error('invalid');
      // 初回・旧キャッシュ・再検査時は本文を検証。通常の再起動では検証記録と長さを確認する。
      const known=hashes?.[i]&&entry.headers.get(stamp)===hashes[i];
      if(!known||spec.audit){
       await verify(i,new Uint8Array(await blob.arrayBuffer()));
       if(hashes&&!known&&writable){
        try{await cache.put(key(i),record(i,blob))}catch{/* 有効な旧データは残す */}
       }
      }
      parts[i]=blob;loaded+=blob.size;status('verify');
     }catch{try{await cache.delete(key(i))}catch{writable=false}}
    }
   }
   await Promise.all(Array.from({length:3},restore));
  }
  if(cacheOnly&&loaded<bytes)throw Error('uncached');
  // 表示上の進捗と保存済みのブロックは切り分ける。切断時は未確定分だけを捨てる。
  async function receive(first,last,allowFull){
   const offset=first*unit,end=Math.min(bytes,(last+1)*unit)-1;
   const range='bytes='+offset+'-'+(end===bytes-1?'':end);
   const opts=offset||end+1<bytes?{headers:{Range:range}}:{};
   const res=await request(url,opts);
   const cr=res.headers.get('content-range');
   const all=res.status===200;
   if(!res.body||(!all&&res.status!==206)){
    await res.body?.cancel();throw Error('download');
   }
   if((all&&!allowFull)||(!all&&cr&&cr!=='bytes '+offset+'-'+end+'/'+bytes)){
    await res.body.cancel();throw Error('range');
   }
   const reader=res.body.getReader();
   let i=all?0:first,limit=all?blocks.length:last+1,used=0,buf;
   try{
    while(i<limit){
     const {value,done}=await reader.read();
     if(done)throw Error('download');
     let pos=0;
     while(pos<value.length){
      if(stopped)throw Error('cancelled');
      if(i>=limit)throw Error('range');
      const count=Math.min(size(i)-used,value.length-pos);
      if(!parts[i]){
       buf??=new Uint8Array(size(i));
       buf.set(value.subarray(pos,pos+count),used);
      }
      pos+=count;used+=count;
      if(used!==size(i))continue;
      if(!parts[i]){
       await verify(i,buf);
       const blob=new Blob([buf]);
       if(writable){
        try{await cache.put(key(i),record(i,blob))}catch{writable=false}
       }
       parts[i]=blob;loaded+=used;
      }
      buf=undefined;used=0;i++;
     }
     partial.set(first,parts[i]?0:used);status('transfer');
    }
   }finally{partial.delete(first);await reader.cancel().catch(()=>{})}
  }
  function gaps(max){
   const work=[];
   for(const i of blocks){
    if(parts[i])continue;
    const last=work.at(-1);
    if(last&&last[1]+1===i&&i-last[0]<max)last[1]=i;
    else work.push([i,i]);
   }
   return work;
  }
  async function take([first,last],allowFull){
   for(let attempt=0;attempt<2;attempt++){
    while(first<=last&&parts[first])first++;
    if(first>last)return;
    try{await receive(first,last,allowFull);return}
    catch(e){
     if(attempt||stopped||e.name==='AbortError'||['range','format','cancelled'].includes(e.message))throw e;
     status('retry');await new Promise(r=>setTimeout(r,400));
    }
   }
  }
  if(loaded<bytes){
   status('transfer');
   // 初回の実データを兼ねた試行。Range非対応のときは同じ応答を最後まで読む。
   const [probe]=gaps(parallel===1?blocks.length:1);
   await take(probe,true);
   const queue=gaps(parallel===1?blocks.length:6);
   async function lane(){
    while(queue.length&&!stopped){
     try{await take(queue.shift(),false)}catch(err){stopped=true;throw err}
    }
   }
   await Promise.all(Array.from({length:Math.min(parallel,queue.length)},lane));
  }
  if(loaded!==bytes)throw Error('download');
  return [new Blob(parts)];
 }
 async function read(){
  if(!locks||!cache)return run();
  return locks.request(lockName,{ifAvailable:true},lock=>{
   if(lock)return run();
   if(cacheOnly)throw Error('uncached');
   report({stage:'lock'});
   return locks.request(lockName,run);
  });
 }
 return {read,saved,remove,legacy};
}
