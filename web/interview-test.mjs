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
