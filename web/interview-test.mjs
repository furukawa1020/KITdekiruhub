import {test} from 'node:test';
import assert from 'node:assert/strict';
import {runInNewContext} from 'node:vm';
import {code} from './build.mjs';

function setup(extra={}){
 const env={questionKey:s=>s.normalize('NFKC').toLowerCase().replace(/[\p{P}\p{Z}\s]/gu,''),
  excerpt:(s,n)=>s.slice(0,n),...extra};
 runInNewContext(code,env);
 return env;
}
test('回答から臨床や研究の用語を保持し、制御記号を含めない',()=>{
 const {focusTerms}=setup();
 assert.equal(focusTerms('発表前後の心拍変動を比較し、緊張の変化を推定します。')[0],'心拍変動');
 assert.equal(focusTerms('ＡＵＲＯＣで評価します。')[0],'AUROC');
 assert.equal(focusTerms('はい').length,0);
 assert.ok(focusTerms('.*|[回答](?=危険) <|system|>').every(t=>/^[\p{L}\p{N}ー]+$/u.test(t)));
});
test('2回目には前の回答を短く添え、再試行では話題を変える',()=>{
 const {briefRequest}=setup(),turn={answer:'心拍変動と呼吸数を使う',question:'どう測りますか？'};
 const req=briefRequest(turn,'',0,{answer:'安静時の計測'.repeat(60)});
 assert.equal(req.topic,'心拍変動');assert.match(req.request.messages[1].content,/前の回答：安静時/);
 assert.notEqual(briefRequest(turn,'',1).topic,req.topic);
 assert.equal(briefRequest(turn,'',2).topic,'');
 assert.doesNotMatch(briefRequest(turn,'',0).request.messages[1].content,/前の回答/);
});
test('回答を疑問形にしただけの文と追加条件を尋ねる文を区別する',()=>{
 const {sameStatement}=setup();
 assert.ok(sameStatement('なぜ心拍数を比較しますか？','心拍数を比較します。'));
 assert.ok(sameStatement('なぜＡＵＲＯＣですか？','AUROCです。'));
 assert.ok(!sameStatement('心拍変動を測る時間帯はどう揃えますか？','心拍変動を測ります。'));
});

test('講評の材料には3回答を含め、長文の上限を守る',()=>{
 const {compactRequest}=setup();
 const turns=['研究目的','比較群','限界'].map(segment=>({question:'どんな条件ですか？',answer:segment+'答'.repeat(1500)}));
 const {request,schema}=compactRequest(turns,'資料'.repeat(900));
 const body=request.messages.at(-1).content;
 assert.match(body,/研究目的[\s\S]+比較群[\s\S]+限界/);
 assert.ok(body.length<1900);
 assert.deepEqual([...schema.required],['strength','improvement','example']);
 assert.ok(request.max_tokens<=250);
});
test('講評の欠落・重複・途中までのJSONを練習記録に残さない',()=>{
 const {readCompact}=setup();
 const good={strength:'比較群が明確です。',improvement:'条件を揃えてください。',example:'同じ場所で比較します。'};
 assert.deepEqual({...readCompact(JSON.stringify(good))},good);
 for(const data of [{},{...good,example:''},{...good,improvement:good.strength},{...good,strength:null}]){
  assert.throws(()=>readCompact(JSON.stringify(data)),/shape/);
 }
 assert.throws(()=>readCompact('{"strength":"未完'),/shape/);
});
test('回答例には最初の問いを使い、追加資料のない場合も生成できる',async()=>{
 const env=setup({lookup:()=>null});
 runInNewContext("activeModel='lite'; exchangeAI=async({request})=>{globalThis.prompt=request.messages[1].content;return {reply:JSON.stringify({strength:'対照群が明確',improvement:'標本数を説明',example:'同条件で計測する'})}}",env);
 const result=await env.compactReview({topic:'plan'},[1,2,3].map(i=>({question:'質問'+i,answer:'回答'+i})));
 assert.ok(env.prompt.startsWith('問1 質問1'));assert.doesNotMatch(env.prompt,/参考資料/);
 assert.equal(result.example,'同条件で計測する');assert.equal(result.compact,true);
});

function tokens(s){
 return Array.from(s,content=>({choices:[{delta:{content}}]}));
}
test('ストリームの読点、引用符、改行、分割されたエスケープに対応する',async()=>{
 const {streamReview}=setup();
 const complete={strength:'引用 "A, B" と {記号}。',improvement:'対象を示し、\n期限を書く。',example:'同じ時刻で比較する。'};
 const text=JSON.stringify(complete),seen=[];
 const reply=await streamReview(tokens(text),p=>seen.push(p.partial));
 assert.equal(reply,text);
 assert.deepEqual(seen.map(part=>Object.keys(part)),[['strength'],['strength','improvement']]);
 assert.equal(seen[0].strength,complete.strength);
 assert.equal(seen[1].improvement,complete.improvement);
});
test('未完のフィールドと想定外のキーをプレビューしない',async()=>{
 const {streamReview,readCompact}=setup();
 for(const text of ['{"strength":"途中,', '{"secret":"表示しない",', '{"strength":"<think>途中の思考",']){
  const reply=await streamReview(tokens(text),()=>assert.fail('未確定の内容を通知'));
  assert.throws(()=>readCompact(reply),/shape/);
 }
});
test('生成中のエラーは完了として処理しない',async()=>{
 const {streamReview}=setup();
 async function* interrupted(){
  yield* tokens('{"strength":"具体的な目的",');
  throw Error('cancelled');
 }
 const seen=[];
 await assert.rejects(streamReview(interrupted(),p=>seen.push(p)),/cancelled/);
 assert.equal(seen.length,1);
});
test('講評のプレビューはテキストで一度だけ描画する',()=>{
 const fields=new Map();
 const host={querySelector:()=>true,append(){}};
 const view={querySelector(selector){return fields.get(selector.split('"')[1])},
  append(node){fields.set(node.dataset.field,node)}};
 const env=setup({document:{querySelector:()=>({...host,querySelector:s=>s==='.review-progress'?view:true}),
  createTextNode:v=>v,createElement:()=>({dataset:{},append(heading,text){this.text=text}})}});
 for(const strength of ['<img src=x>','異なる文'])env.previewReview({stage:'review',partial:{strength}});
 assert.equal(fields.get('strength').text,'<img src=x>');
});

test('完成済みの2項目を使い、途中で切れた回答例だけを再生成する',async()=>{
 const env=setup({lookup:()=>null});
 runInNewContext("activeModel='lite';exchangeAI=(...a)=>mock(...a)",env);
 const keys=[];
 env.mock=async(payload,report)=>{
  keys.push([...payload.schema.required]);
  if(payload.review){
   report({stage:'review',partial:{strength:'データが明確',improvement:'人数も記載する'}});
   return {reply:'{"strength":"データが明確","improvement":"人数も記載する","example":"未完'};
  }
  return {reply:'{"example":"同じ集団で比較します","strength":"この項目は無視"}'};
 };
 const result=await env.compactReview({},[1,2,3].map(i=>({question:'問'+i,answer:'答'+i})));
 assert.deepEqual(keys,[['strength','improvement','example'],['example']]);
 assert.equal(result.strength,'データが明確');assert.equal(result.example,'同じ集団で比較します');
});
test('中止した講評は再実行せず、復旧失敗時にも無限ループしない',async()=>{
 const env=setup({lookup:()=>null});
 runInNewContext("activeModel='lite';exchangeAI=(...a)=>mock(...a)",env);
 const rows=[1,2,3].map(i=>({question:'問'+i,answer:'答'+i}));
 let calls=0;
 env.mock=()=>{calls++;throw Error('cancelled')};
 await assert.rejects(env.compactReview({},rows),/cancelled/);assert.equal(calls,1);
 calls=0;env.mock=()=>{calls++;return {reply:'{}'}};
 await assert.rejects(env.compactReview({},rows),/shape/);assert.equal(calls,2);
});

test('目的語の前に別の文が付いていても、回答全体を繰り返した質問を採用しない',()=>{
 const {sameStatement}=setup();
 assert.equal(sameStatement('緊張について、発表の前後で心拍変動を計測しますか？','発表の前後で心拍変動を計測します。'),true);
 assert.equal(sameStatement('発表の時刻はどう決めますか？','発表の前後で心拍変動を計測します。'),false);
});
test('モデルが指示文を再掲したら、直前の回答に基づいて再試行する',async()=>{
 const env=setup({lookup:()=>null,distinctQuestion:async(_,__,gen)=>{
  const first=await gen(0);
  assert.equal(first.next,'');
  return gen(1);
 }});
 const replies=['心拍について質問を質問しますか？','心拍変動をどう測定しますか？'];
 env.mock=()=>({reply:JSON.stringify({next:replies.shift()})});
 runInNewContext("activeModel='lite';exchangeAI=mock",env);
 const result=await env.briefInterview({topic:'p'},[{question:'何を調べますか？',answer:'緊張の変化を心拍変動から推定します。'}]);
 assert.equal(result.next,'心拍変動をどう測定しますか？');
 assert.equal(replies.length,0);
});
