// node --test web/test.mjs （ネットワーク不要）
// git worktree add --detach upstream origin/gh-pages
// INSHI_PAGES=upstream node --test web/test.mjs （実際の2ページを含めた試験）
import test from 'node:test';
import assert from 'node:assert/strict';
import {runInNewContext} from 'node:vm';
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import {code,transform,digest} from './build.mjs';

function environment(extra={}){
 const scope={Blob,Response,AbortController,crypto,setTimeout,clearTimeout,btoa,performance,...extra};
 runInNewContext(code+'\nObject.assign(globalThis,{weightStore,modelCatalog,localCandidates,withinProbe,inferenceAssets,nativeReady,nativeBridge,queuedAction,exchangeAI,releaseAI,prepareLocal,progressText})',scope);
 return scope;
}
const data=Uint8Array.of(71,71,85,70,99,60,11,2,4,19,6);
const spec={path:'q',file:'q.gguf',rev:'a',bytes:data.length};
function storage(){
 const entries=new Map();
 return {entries,match:k=>entries.get(k)?.clone(),put:(k,r)=>entries.set(k,r),delete:k=>entries.delete(k),
  keys:async()=>Array.from(entries.keys(),url=>({url}))};
}
const {weightStore,localCandidates,modelCatalog,withinProbe,inferenceAssets}=environment();
const weights=(cache,fetch)=>weightStore(spec,cache,fetch,undefined,4);
async function expectFile(store){
 const [blob]=await store.read();
 assert.deepEqual(new Uint8Array(await blob.arrayBuffer()),data);
}
test('初回は軽量版。大容量GPUを検出しても自動で選択しない',async()=>{
 assert.ok(modelCatalog.lite.bytes<400e6);
 for(const gpu of [true,false])for(const economy of [true,false]){
  const {first,ids}=localCandidates({gpu,economy});
  assert.equal(first,gpu&&!economy?'0.8B':'lite');assert.equal(ids.includes('9B'),gpu);assert.ok(ids.includes('cpu'));
 }
 assert.equal(localCandidates({native:true}).first,'native');
 assert.equal(localCandidates({current:'4B'}).first,'4B');
 assert.equal(localCandidates({stored:{cpu:modelCatalog.cpu.bytes}}).first,'cpu');
 assert.equal(await withinProbe(()=>new Promise(()=>{}),5),false);
});
test('本体の2回目の読み込みは通信しない',async()=>{
 let gets=0;
 const cache=storage(),file=weights(cache,()=>{gets++;return new Response(data)});
 await expectFile(file);assert.equal(await file.saved(),data.length);
 await expectFile(file);assert.equal(gets,1);
 assert.equal(await weightStore({...spec,rev:'b'},cache,null,undefined,4).saved(),0);
});
async function interrupted(){
 const cache=storage();
 let count=0;
 await assert.rejects(weights(cache,()=>{count++;return new Response(data.slice(0,count===1?6:1))}).read(),/download/);
 assert.equal(count,2);
 assert.equal(await weights(cache).saved(),4);
 return cache;
}
test('途中切断からは最後の完全な区間の次を要求する',async()=>{
 const cache=await interrupted();
 await expectFile(weights(cache,(_,opt)=>{
  assert.equal(opt.headers.Range,'bytes=4-');
  return new Response(data.slice(4),{status:206,headers:{'Content-Range':'bytes 4-10/11'}});
 }));
});
test('Rangeが無視された場合でも全体応答を1度で処理する',async()=>{
 const cache=await interrupted();let gets=0;
 await expectFile(weights(cache,()=>{gets++;return new Response(data)}));
 assert.equal(gets,1);
});
test('保存領域なし、書き込み失敗、読み込み失敗でも再取得しない',async()=>{
 for(const cache of [null,{...storage(),put(){throw Error('quota')}},{match(){throw Error('denied')}}]){
  let gets=0;
  await expectFile(weights(cache,()=>{gets++;return new Response(data)}));
  assert.equal(gets,1);
 }
});
test('形式異常・範囲の不一致を検出する',async()=>{
 await assert.rejects(weights(null,()=>new Response('HTML!')).read(),/format/);
 await assert.rejects(weights(null,()=>new Response(data,{status:206,headers:{'Content-Range':'bytes 1-11/12'}})).read(),/range/);
});
test('実行コードは検証して再利用し破損時だけ取り直す',async()=>{
 const cache=storage();
 const bytes=new TextEncoder().encode('test');
 const hash=btoa(String.fromCharCode(...new Uint8Array(await crypto.subtle.digest('SHA-384',bytes))));
 const fixture=runInNewContext('('+inferenceAssets.toString().replace(/Gt9Od[^']+/,hash)+')',{Blob,Response,btoa,crypto});
 let gets=0;
 const {cpu,fetchAsset}=fixture(cache,(_,options)=>{
  assert.equal(options.integrity,'sha384-'+hash);assert.equal(options.credentials,'omit');
  assert.equal(options.referrerPolicy,'no-referrer');gets++;return new Response(bytes);
 });
 const results=await Promise.all([fetchAsset(cpu),fetchAsset(cpu)]);
 for(const res of results)assert.equal(await res.text(),'test');
 assert.equal(await (await fetchAsset(cpu)).text(),'test');assert.equal(gets,1);
 cache.put(cpu,new Response('broken'));
 assert.equal(await (await fetchAsset(cpu)).text(),'test');assert.equal(gets,2);
 const original=inferenceAssets(null,()=>new Response('broken'));
 await assert.rejects(original.fetchAsset(original.cpu),/download/);
});
test('内蔵AIは日本語が導入済みの場合だけ使う',async()=>{
 let available='downloadable',destroyed=0;
 const {nativeReady,nativeBridge}=environment({LanguageModel:{
  availability(opts){assert.ok(opts.expectedOutputs[0].languages.includes('ja'));return available},
  create(opts){
   assert.equal(opts.initialPrompts[0].role,'system');
   return {prompt(messages,{responseConstraint}){assert.equal(responseConstraint.type,'object');return '{}'},destroy(){destroyed++}};
  }
 }});
 assert.equal(await nativeReady(),false);
 available='available';assert.equal(await nativeReady(),true);
 const worker=nativeBridge();
 let reply;worker.onmessage=e=>{reply=e.data.reply};
 await worker.postMessage({request:{messages:[{role:'system'},{role:'user'}]},schema:{type:'object'}});
 assert.equal(reply,'{}');assert.equal(destroyed,1);
});
test('編集中・移動後の自動送信と、古いワーカーの完了通知を無視する',async()=>{
 const field=new EventTarget();field.value='初稿';
 const main={firstElementChild:{}};
 const env=environment({$:id=>id==='#answer'?field:null,modal:{open:false},busy:false,active:{},prefix:'a',main,useGPT:false});
 let sent=0;
 const job=env.queuedAction(()=>sent++);
 field.dispatchEvent(new Event('input'));assert.equal(job.run(),false);
 const other=env.queuedAction(()=>sent++);
 main.firstElementChild={};assert.equal(other.run(),false);assert.equal(sent,0);
 const current=env.queuedAction(()=>sent++);current.run();assert.equal(sent,1);
 runInNewContext('aiWorker={postMessage(){},terminate(){}}',env);
 const before=env.exchangeAI({model:'lite'}),late=runInNewContext('aiWorker.onmessage',env);
 env.releaseAI();await assert.rejects(before,/cancelled/);
 runInNewContext('aiWorker={postMessage(){},terminate(){}}',env);
 const after=env.exchangeAI({model:'cpu'});
 late({data:{error:'download'}});
 runInNewContext('aiWorker.onmessage({data:{ready:true}})',env);
 assert.equal((await after).ready,true);
});
test('通常版とGPT版のスクリプト・CSP・再生成結果を検証する',()=>{
 for(const page of ['index.html','gpt/index.html']){
  const source=process.env.INSHI_PAGES?readFileSync(join(process.env.INSHI_PAGES,page),'utf8'):
   '<head><meta content="script-src \'sha256-old\'"></head><main id="main"></main><script>function inferenceWorker(){}\nfunction excerpt(v,n){}</script>';
  const html=transform(source);
  const script=html.split('<script>')[1].split('</script>')[0];
  assert.ok(html.includes("'sha256-"+digest(script)+"'"));
  assert.equal(transform(html),html);
  assert.throws(()=>transform(source.replace('function excerpt(v,n){','broken').replace('// END inshi local inference','missing')));
 }
});
