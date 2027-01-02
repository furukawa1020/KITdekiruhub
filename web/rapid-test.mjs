import test from 'node:test';
import assert from 'node:assert/strict';
import {runInNewContext} from 'node:vm';
import {code} from './build.mjs';
function setup(extra={}){
 const context={questionKey:s=>s.normalize('NFKC').toLowerCase().replace(/[\p{P}\p{Z}\s]/gu,''),
  historyRows:[],seenQuestions:[],lookup:()=>({}),starter:()=>['最初の質問'],...extra};
 runInNewContext(code+'\nthis.bank=rapidBank;',context);
 return context;
}
const row={topic:'plan'},t={question:'修士で何を調べますか？',answer:'発表前後の心拍変動を比較します。'};
test('話題を移した場合と短く答えた場合を区別する',()=>{
 const c=setup(),second={question:'具体的には？',answer:'はい'};
 assert.equal(c.rapidRank([t,second])[0].topic.id,'heart');
 assert.equal(c.rapidRank([t,{...second,answer:'質問紙とアンケートを併用します'}])[0].topic.id,'survey');
 assert.equal(c.rapidRank([{answer:'わかりません'}]).length,0);
 assert.match(c.rapidAnswer(row,[{answer:'はい',question:'どうですか？'}]).next,/具体的な/);
});
test('同じ話題の往復でも、出題済みの質問を繰り返さない',()=>{
 const c=setup(),q1=c.rapidAnswer(row,[t]);
 const q2=c.rapidAnswer(row,[t,{...t,question:q1.next}]);
 assert.notEqual(q1.next,q2.next);
 c.historyRows.push({topic:'plan',turns:[{question:q1.next}]});
 assert.equal(c.rapidAnswer(row,[t]).next,q2.next);
 const history=c.rapidRank([t])[0].topic.questions;
 assert.equal(c.rapidPick([{questions:history}],[],history).question,history.at(-1));
 assert.equal(c.rapidPick([{questions:history}],[history[0].replace('？','?')],[]).question,history[1]);
});
test('3回答の最後の引用と改善点、最初の問いの構成案を分離する',()=>{
 const c=setup(),last={question:'どのように？',answer:'参加者を募集します。'};
 const report=c.rapidAnswer(row,[t,t,last]);
 assert.match(report.strength,/参加者を募集/);assert.match(report.improvement,/集団/);
 assert.match(report.example,/基準とする期間/);
 assert.ok(report.rapid&&report.device);
});
test('長い資料は三か所を抜き出し、比較先の内容も参照する',()=>{
 const c=setup({lookup:()=>({custom:true,id:'d',title:'論文',other:'e'}),
  docs:[{id:'d',text:'開始'+'あ'.repeat(30000)+'中央'+'あ'.repeat(30000)+'終点'},{id:'e',text:'心拍変動と心拍間隔'}]});
 const source=c.rapidContext(row);
 for(const part of ['開始','中央','終点','心拍変動'])assert.ok(source.includes(part));
 assert.ok(source.length<1900);assert.equal(c.rapidRank([],source)[0].topic.id,'heart');
 assert.ok(c.rapidStarter(row).rapid);
});
test('4テーマの新問は同じテーマ内で変わり、一巡しても停止しない',()=>{
 const c=setup();
 for(const topic of ['core','prior','reason','plan']){
  const seen=new Set(),limit={plan:45,core:27,prior:18,reason:45}[topic];
  for(let i=0;i<=limit;i++){
   const {question:q}=c.rapidStarter({topic});
   assert.equal(seen.has(q),i===limit);seen.add(q);
   c.seenQuestions.unshift({topic,q});
  }
  assert.equal(seen.size,limit);
 }
});
