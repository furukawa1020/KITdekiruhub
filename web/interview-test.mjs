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
