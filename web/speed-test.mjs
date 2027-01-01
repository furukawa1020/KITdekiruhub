// INSHI_PAGES=pages node --test repo/web/*test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import {runInNewContext} from 'node:vm';
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import {code,digest,transform} from './build.mjs';
import {createHash} from 'node:crypto';

function app(extra={}){
 const scope={Blob,Response,AbortController,crypto,setTimeout,clearTimeout,btoa,performance,
  excerpt:(s,n)=>s.slice(0,n),navigator:{},...extra};
 runInNewContext(code+'\nObject.assign(globalThis,{weightStore,modelCatalog,weightHashes,briefRequest,briefInterview,relevantText,scheduleWarm,shortMode,inferenceWorker,cancelReservation,speedSample})',scope);
 return scope;
}
const raw=Uint8Array.from({length:133},(_,i)=>i);
raw.set([71,71,85,70]);
const chunk=4;
const hash=data=>createHash('sha256').update(data).digest('base64');
const spec={bytes:raw.length,file:'tiny.gguf',rev:'test',path:'test',
 hashes:Array.from({length:Math.ceil(raw.length/chunk)},(_,i)=>hash(raw.subarray(i*chunk,(i+1)*chunk)))};
const {weightStore}=app();
function mockCache(){
 const entries=new Map();
 return {entries,match:k=>entries.get(k)?.clone(),put:(k,r)=>entries.set(k,r),
  delete:k=>entries.delete(k),keys:async()=>Array.from(entries.keys(),url=>({url}))};
}
function fixture(config={},cache=mockCache(),failAt=-1){
 const log=[],finished=[];
 let inFlight=0,peak=0,interrupted=false;
 const get=async(_,opts)=>{
  const match=opts.headers?.Range?.match(/bytes=(\d+)-(\d*)/);
  const a=Number(match?.[1]||0),b=Number(match?.[2]||raw.length-1);
  log.push([a,b]);peak=Math.max(++inFlight,peak);
  await new Promise(r=>setTimeout(r,a===4?20:1));
  inFlight--;finished.push(a);
  if(a===failAt&&!interrupted){interrupted=true;throw Error('interrupted')}
  return new Response(raw.slice(a,b+1),{status:206,headers:{'Content-Range':'bytes '+a+'-'+b+'/'+raw.length}});
 };
 const file=weightStore({...spec,...config},cache,get,undefined,chunk);
 async function read(){
  const [blob]=await file.read();assert.deepEqual(new Uint8Array(await blob.arrayBuffer()),raw);
 }
 return {file,cache,log,finished,read,peak:()=>peak};
}
test('先頭を一度だけ取り、逆順の応答を最大3接続で復元する',async()=>{
 const f=fixture();await f.read();
 assert.equal(f.peak(),3);assert.deepEqual(f.log[0],[0,3]);
 assert.ok(f.finished[1]>4);
 assert.equal(f.log.reduce((n,[a,b])=>n+b-a+1,0),raw.length);
});
test('保存済み区間に挟まれた欠落だけを修復する',async()=>{
 const f=fixture();await f.read();
 const keys=[...f.cache.entries.keys()];
 for(const i of [3,10,23])f.cache.delete(keys.find(k=>k.endsWith('-'+i*chunk)));
 assert.equal(await f.file.saved(),raw.length-12);
 f.log.length=0;await f.read();
 assert.deepEqual(f.log,[[12,15],[40,43],[92,95]]);
});
test('同じ長さの破損・検証記録付きの破損・最終区間を検出する',async()=>{
 const f=fixture();await f.read();
 const keys=[...f.cache.entries.keys()];
 const middle=keys.find(k=>k.endsWith('-40')),end=keys.find(k=>k.endsWith('-132'));
 f.cache.put(middle,new Response(new Uint8Array(4)));
 f.log.length=0;await f.read();assert.deepEqual(f.log,[[40,43]]);
 f.cache.put(end,new Response([0].map(String).join(''),{headers:f.cache.entries.get(end).headers}));
 const checked=fixture({audit:true},f.cache);
 await checked.read();assert.deepEqual(checked.log,[[132,132]]);
});
test('一時的な切断で同時進行の完了分を取り直さない',async()=>{
 const f=fixture({},mockCache(),28);await f.read();
 assert.equal(f.log.filter(([a])=>a===28).length,2);
 assert.equal(f.log.filter(([a])=>a===4).length,1);
});
test('先行起動時に未保存の重みを取りに行かない',async()=>{
 const f=fixture({cacheOnly:true});await assert.rejects(f.read(),/uncached/);
 assert.deepEqual(f.log,[]);
});
test('先行起動で実行コードが欠けても外部サーバーへ接続しない',async()=>{
 let requests=0;const replies=[];
 const env=app({caches:{open:async()=>mockCache()},self:{fetch(){requests++}},postMessage:v=>replies.push(v)});
 runInNewContext('inferenceWorker(weightStore,inferenceAssets,weightHashes)',env);
 await env.self.onmessage({data:{model:'lite',spec:{...env.modelCatalog.lite,cacheOnly:true}}});
 assert.equal(requests,0);assert.ok(replies.at(-1).error);
});
test('GPT利用時・非表示時・手動選択後は自動起動を予約しない',()=>{
 const state={ghGPT:false,useGPT:false,account:'',location:{hash:''},document:{hidden:false},view:'practice',
  requestAnimationFrame:()=>assert.fail('不要な予約'),localStorage:{getItem:()=> 'lite'}};
 for(const overrides of [{ghGPT:true},{useGPT:true},{account:'user'},{document:{hidden:true}},{location:{hash:'#connect=test'}}])
  app({...state,...overrides}).scheduleWarm();
 const env=app(state);runInNewContext('modelDialog++;scheduleWarm()',env);
});
test('通信節約時と低速回線は連続した1回の取得にまとめる',async()=>{
 const f=fixture({economy:true});await f.read();assert.equal(f.peak(),1);assert.equal(f.log.length,1);
 const low=app({navigator:{connection:{effectiveType:'2g'}}});
 let count=0;
 await low.weightStore(spec,null,async()=>{count++;return new Response(raw)},undefined,chunk).read();
 assert.equal(count,1);
});
test('短い追質問には例示を含めず、出力を設問だけに絞る',()=>{
 const env=app({load:(_,fallback)=>fallback});
 assert.equal(env.shortMode('lite'),true);
 const payload=env.briefRequest({question:'比較方法は？',answer:'あ'.repeat(1600)},'',0);
 assert.equal(payload.request.messages.length,2);
 assert.ok(payload.request.messages[1].content.length<=1520);
 assert.ok(payload.request.max_tokens<=90);
 assert.deepEqual([...payload.schema.required],['next']);
});
test('問いの繰り返しと回答の疑問形を受理しない',async()=>{
 const env=app({lookup:()=>({}),questionKey:s=>s.replace(/[。？]/g,''),
  distinctQuestion:async(_,__,gen)=>gen(0)});
 runInNewContext("activeModel='lite'",env);
 for(const next of ['問い：何を測りますか？','心拍を測りますか？','質問してください？','']){
  env.respond=()=>({reply:JSON.stringify({next})});
  runInNewContext('exchangeAI=respond',env);
  const out=await env.briefInterview({topic:'test'},[{question:'何を測りますか？',answer:'心拍を測ります。'}]);
  assert.equal(out.next,'');
 }
});
test('資料中央の日本語・英語を優先し、重複を省いて原文順に並べる',()=>{
 const {relevantText}=app();
 const body='無関係な冒頭。'.repeat(30)+'評価にはＡＵＲＯＣを使う。心拍変動を測る。心拍変動を測る。'+'末尾の注記。'.repeat(60);
 const result=relevantText(body,'心拍変動とAUROC','冒頭',30);
 assert.match(result,/ＡＵＲＯＣ.*\n心拍変動/);
 assert.equal(result.match(/心拍変動/g).length,1);assert.ok(result.length<=30);
 assert.equal(relevantText('','答え','問い',30),'');
 assert.equal(relevantText('背景だけ。','答え','問い',30),'背景だけ。');
});
test('片方のモデルを消しても他方とライブラリを残す',async()=>{
 const f=fixture();await f.read();
 const other=fixture({rev:'other'},f.cache);await other.read();
 f.cache.put('library',new Response('code'));
 await f.file.remove();assert.equal(await f.file.saved(),0);
 assert.equal(await other.file.saved(),raw.length);assert.equal(await f.cache.match('library').text(),'code');
});
test('予約だけを取り消しても準備と作業中のワーカーは残る',()=>{
 const env=app({$:()=>null});
 runInNewContext("preparing={id:'lite',queued:{dispose(){}}};aiWorker={};cancelReservation()",env);
 assert.equal(runInNewContext('!!aiWorker&&preparing.id==="lite"&&!preparing.queued',env),true);
});
test('保存分や停止中の時間を速度に加えない',()=>{
 const {speedSample}=app(),job={};
 const sample=(stage,loaded,t)=>speedSample(job,{stage,loaded,total:21e6},t);
 sample('verify',10e6,0);assert.equal(sample('transfer',10e6,1000),'');
 sample('transfer',11e6,2000);assert.match(sample('transfer',14e6,5000),/1.0 MB\/s · 残り約7秒/);
 assert.match(sample('transfer',14e6,14000),/待っています/);
});
test('各CPUモデルの配布版と全ブロックの照合表を対応づける',()=>{
 const {modelCatalog,weightHashes}=app();
 for(const id of ['lite','cpu']){
  const spec=modelCatalog[id];
  const list=weightHashes[spec.rev+'/'+spec.file];
  assert.equal(list.length,Math.ceil(spec.bytes/8388608));
  assert.ok(list.every(h=>Buffer.from(h,'base64').length===32));
 }
});
test('通常版とGPT版の先行起動フック・認証処理・CSPを保つ',{skip:!process.env.INSHI_PAGES},()=>{
 for(const path of ['index.html','gpt/index.html']){
  const source=readFileSync(join(process.env.INSHI_PAGES,path),'utf8');
  const html=transform(source);
  assert.equal(transform(html),html);
  assert.equal(html.split('startPages().then(scheduleWarm);').length,2);
  const body=html.split('<script>')[1].split('</script>')[0];
  assert.ok(html.includes("'sha256-"+digest(body)+"'"));
  assert.ok(html.includes('turns.length<3&&shortMode(activeModel)'));
  assert.ok(html.includes(source.slice(source.indexOf('const pagesConnection='),source.indexOf('let prefix='))));
 }
});
