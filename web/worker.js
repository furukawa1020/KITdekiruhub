// Wllamaのストリームを読み、JSONオブジェクトの値が閉じた時だけプレビューを送る。
async function streamReview(iterable,notify){
 let text='',quoted=false,escape=false,depth=0,shown=0;
 for await(const chunk of iterable){
  const value=chunk?.choices?.[0]?.delta?.content;
  if(typeof value!=='string')continue;
  for(const c of value){
   text+=c;
   if(text.length>12000)throw Error('shape');
   if(quoted){
    if(escape)escape=false;
    else if(c==='\\')escape=true;
    else if(c==='"')quoted=false;
    continue;
   }
   if(c==='"'){quoted=true;continue}
   if(c==='{')depth++;
   if(c==='}')depth--;
   if(c!==','||depth!==1)continue;
   let partial;
   try{partial=JSON.parse(text.slice(0,-1)+'}')}catch{continue}
   const keys=Object.keys(partial);
   if(keys.length<=shown||keys.length>2||keys.some(k=>!['strength','improvement','example'].includes(k)||
     typeof partial[k]!=='string'||partial[k].trim().length<4||partial[k].length>150||/<\||<\/?think>/i.test(partial[k])))continue;
   shown=keys.length;
   notify({stage:'review',partial});
  }
 }
 return text;
}
// 外部モジュールと重みの取得はここだけで行う。回答と資料は起動完了後に受け取る。
function inferenceWorker(weightStore,inferenceAssets,weightHashes,streamReview){
 let infer,last=-Infinity,stage='',temporary=false;
 function progress(info){
  temporary=temporary||!!info.temporary;
  const now=performance.now();
  if(stage===info.stage&&now-last<180&&info.loaded!==info.total)return;
  stage=info.stage;last=now;
  postMessage({progress:{...info,temporary}});
 }
 async function start({model,spec,cacheName}){
  let cache;
  try{cache=await caches.open(cacheName)}catch{}
  const offline=()=>Promise.reject(Error('uncached'));
  if(spec.cacheOnly&&(!spec.bytes||!cache))throw Error('uncached');
  const assets=inferenceAssets(cache,spec.cacheOnly?offline:self.fetch.bind(self));
  self.fetch=assets.fetchAsset;
  progress({stage:'runtime'});
  if(spec.bytes){
   spec.hashes=weightHashes[spec.rev+"/"+spec.file];
   if(!spec.hashes)throw Error("checksum");
   const store=weightStore(spec,cache,self.fetch,progress);
   const library=assets.library(assets.cpu).then(({Wllama})=>
    new Wllama({default:assets.wasm},{suppressNativeLog:true,logger:{log(){},debug(){},info(){},warn(){},error(){}}}));
   const weights=async()=>{
    if(model==='cpu'&&!spec.cacheOnly){
     const engine=await library;
     let old;
     try{
      old=(await engine.modelManager.getModels()).find(m=>m.url===store.legacy&&m.size===spec.bytes&&!m.mmprojUrl&&!m.draftUrl&&!m.loraUrls.length);
     }catch{}
     if(old)return old;
    }
    return store.read();
   };
   const [engine,file]=await Promise.all([library,weights()]);
   progress({stage:'init'});
   await engine.loadModel(file,{n_threads:1,n_ctx:4096,n_gpu_layers:0,n_batch:256,n_ubatch:128});
   infer=(req,schema,topic)=>{
    // 小型モデルでは長い対話例が混ざりやすい。例示を短くし、疑問文の形式を制約する。
    if(schema.properties?.next&&schema.required.length===1){
     const anchor=typeof topic==='string'&&/^[a-zA-Z0-9\p{Script=Han}ァ-ヺー]{2,20}$/u.test(topic)?topic:'';
     if(anchor){
      const link=/(?:時|中|後|前)$/.test(anchor)?'(はどのように|には何を|にどう)':'(をどう|をどのように|の何を|はどう)';
      schema.properties.next={type:'string',pattern:'^'+anchor+link+'[一-龠ァ-ヶー]{2,10}(しますか|できますか|しましたか|する予定ですか)？$'};
     }
     else schema.properties.next={type:'string',pattern:'^(どの|どう|なぜ|何|どんな|誰|どこ|どれ|どちら)[^"。？：:\\n]{4,55}？$'};
    }else if(model==='lite'&&schema.properties?.next){
     const last=req.messages.at(-1);
     const example=[{role:'user',content:'回答：利用者の評価を比較します。'},
      {role:'assistant',content:JSON.stringify({next:'利用者の評価をどのように測りますか？',feedback:'比較する方針が明確です。',hint:'測定方法を説明しましょう。'})}];
     schema.properties.next={type:'string',pattern:'^[^"。？\\n]{4,65}？$'};
     req={...req,messages:[req.messages[0],...example,last],max_tokens:190};
    }
    return engine.createChatCompletion({...req,chat_template_kwargs:{enable_thinking:false},
     response_format:{type:'json_schema',json_schema:{name:'practice',strict:true,schema}}});
   };
  }else{
   const [gpu,{CreateMLCEngine,prebuiltAppConfig}]=await Promise.all([
    navigator.gpu?.requestAdapter({powerPreference:'high-performance'}),assets.library(assets.gpu)]);
   if(!gpu)throw Error('gpu');
   const id='Qwen3.5-'+model+'-q4f'+(gpu.features.has('shader-f16')?'16':'32')+'_1-MLC';
   const entry=prebuiltAppConfig.model_list.find(m=>m.model_id===id);
   if(!entry)throw Error('model');
   const engine=await CreateMLCEngine(id,{appConfig:{model_list:[entry],cacheBackend:'cache'},logLevel:'SILENT',
    initProgressCallback:p=>progress({stage:p.progress>=1?'init':'gpu',ratio:p.progress})});
   infer=async(req,schema)=>{
    await engine.resetChat();
    return engine.chat.completions.create({...req,extra_body:{enable_thinking:false},response_format:{type:'json_object',schema:JSON.stringify(schema)}});
   };
  }
  self.fetch=()=>Promise.reject(Error('offline'));
 }
 self.onmessage=async({data})=>{
  try{
   if(data.model){await start(data);postMessage({ready:true,temporary});return}
   if(data.review){
    const stream=await infer({...data.request,stream:true},data.schema);
    const reply=await streamReview(stream,progress);
    postMessage({reply});return;
   }
   const result=await infer(data.request,data.schema,data.topic);
   const reply=result?.choices?.[0]?.message?.content;
   postMessage({reply:typeof reply==='string'?reply:''});
  }catch(err){
   const reason=String(err?.message||err);
   const error=reason==='checksum'||reason==='format'?'checksum':/out of memory|buffer size|device lost|insufficient memory|allocat/i.test(reason)?'memory':
    /quotaexceeded|disk space|storage quota/i.test(reason)?'space':
    /context.*(exceed|long)|exceed.*context/i.test(reason)?'context':
    /gpu|shader|adapter/i.test(reason)?'gpu':data.model?'download':'infer';
   postMessage({error});
  }
 };
}
function localWorker(){
 const src='('+inferenceWorker.toString()+')('+weightStore.toString()+','+inferenceAssets.toString()+','+JSON.stringify(weightHashes)+','+streamReview.toString()+')';
 const url=URL.createObjectURL(new Blob([src],{type:'text/javascript'}));
 try{return new Worker(url,{type:'module',name:'inshi-local'})}
 finally{URL.revokeObjectURL(url)}
}
