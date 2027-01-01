import {test} from 'node:test';
import assert from 'node:assert/strict';
import {runInNewContext} from 'node:vm';
import {code} from './build.mjs';
import {integrate} from './integrate.mjs';

function setup(){
 const fresh=(topic='plan',index=0)=>({topic,index,turns:[],draft:''});
 const row={...fresh(),finished:20,turns:[
  {question:'研究は？',answer:'観察です。',next:'手法は？'},
  {question:'手法は？',answer:'<観察>',next:'指標は？'},
  {question:'指標は？',answer:'<心拍数>'}
 ]};
 const ctx={busy:false,fresh,active:fresh(),historyRows:[row],lastError:'error',
  lookup:id=>id==='plan'?{questions:[['研究は？']]}:undefined,
  save:(key,value)=>ctx.saved=[key,value],go:tab=>ctx.tab=tab,toast:v=>ctx.msg=v,
  dialog:(_t,_b,_o,confirm)=>ctx.confirm=confirm,e:s=>s.replaceAll('<','&lt;'),
  num:n=>'0'+n,btn:(a,label,cls,attrs)=>a+' '+attrs+' '+label};
 runInNewContext(code,ctx);
 return ctx;
}
test('2問目から再開しても履歴は変わらず、前の回答が新しい入力に混ざらない',()=>{
 const c=setup(),source=c.historyRows[0];
 assert.match(c.retryOptions(source,0),/data-turn="1"/);
 c.retryTurn(0,1);
 assert.equal(c.tab,'practice');assert.equal(c.saved[0],'current');
 assert.equal(c.active.turns.length,1);assert.equal(c.active.draft,'');
 assert.equal(c.active.turns[0].next,'手法は？');
 assert.doesNotMatch(JSON.stringify(c.active),/<観察>/);
 assert.match(c.compareResponse(c.active),/&lt;観察>/);
 c.active.turns[0].answer='別の答え';
 assert.equal(source.turns[0].answer,'観察です。');
 c.active.turns.push({question:'手法は？',answer:'別の手法'});
 assert.equal(c.compareResponse(c.active),'');
 assert.match(c.compareResponse(c.active,true),/別の手法/);
 c.historyRows=[];
 assert.equal(c.compareResponse(c.active,true),'');
});
test('生成された初問と2回答を保ち、3問目だけ空欄にする',()=>{
 const c=setup(),row=c.historyRows[0];
 row.generated={question:'生成された問い'};row.turns[0].question=row.generated.question;
 c.retryTurn(0,2);
 assert.equal(c.active.generated.question,row.generated.question);
 assert.notEqual(c.active.generated,row.generated);
 assert.equal(c.active.turns.length,2);assert.equal(c.active.turns[1].next,'指標は？');
 assert.match(c.compareResponse(c.active),/&lt;心拍数>/);
 assert.doesNotMatch(c.compareResponse(c.active),/<心拍数>/);
});
test('未送信の下書きと進行中の回答を保護し、確認中に資料が消えた場合は中止する',()=>{
 for(const current of [{draft:'下書き'},{turns:[{question:'問い'}]}]){
  const c=setup(),original=Object.assign(c.active,current);
  c.retryTurn(0,1);assert.equal(c.active,original);assert.equal(c.saved,undefined);
  c.lookup=()=>undefined;c.confirm();
  assert.ok(c.msg);assert.equal(c.active,original);assert.equal(c.saved,undefined);
  assert.equal(c.retryOptions(c.historyRows[0],0),'');
 }
});
test('範囲外の番号、設問の不一致、処理中には再開しない',()=>{
 const c=setup();
 for(const t of [0,-1,3,1.5,NaN])c.retryTurn(0,t);
 c.retryTurn(2,1);c.busy=true;c.retryTurn(0,2);c.busy=false;
 c.historyRows[0].turns[0].next='異なる問い';c.retryTurn(0,2);
 assert.equal(c.saved,undefined);
});
test('公開ページの再ビルドで、追質問の操作を重複させず、固定問題の再開を妨げない',async t=>{
 if(!process.env.INSHI_PAGES)return t.skip('公開HTML指定時に検証');
 const {readFileSync}=await import('node:fs');
 for(const file of ['index.html','gpt/index.html']){
  const s=integrate(readFileSync(process.env.INSHI_PAGES+'/'+file,'utf8'));
  assert.equal(integrate(s),s);assert.equal(s.split("if(a==='retry-turn')").length,2);
  assert.ok(s.includes("if(a==='next-created'&&next?.question&&row.topic===active.topic"));
  assert.ok(!s.includes('if(next?.question===active.generated?.question)'));
 }
});

test('回答のすぐ下に再開ボタンを置き、設問と回答を文字として扱う',()=>{
 const c=setup(),row=c.historyRows[0];
 row.turns[2].question=row.turns[1].next='<比較>？';
 const list=c.retryOptions(row,4);
 assert.match(list,/&lt;観察>[\s\S]*?data-index="4" data-turn="1"/);
 assert.match(list,/&lt;比較>？[\s\S]*?&lt;心拍数>[\s\S]*?data-turn="2"/);
 assert.doesNotMatch(list,/<心拍数>|<比較>|data-turn="0"/);
});
test('テーマに1問しかない場合も次の操作を選べて、新問がある場合はそちらを優先する',()=>{
 const c=setup(),row=c.historyRows[0];
 Object.assign(c,{icon:()=>'',oralButton:()=>'<mock/>',transcript:()=>''});
 const first=c.reviewActions(row,0);
 assert.match(first,/topic [^<]*テーマを選ぶ/);
 assert.doesNotMatch(first,/continue /);
 assert.match(first,/AIで新問を作る/);
 row.turns[2].following={question:'<次の問題>'};
 const next=c.reviewActions(row,0);
 assert.match(next,/next-created data-index="0"/);
 assert.match(next,/&lt;次の問題>/);assert.doesNotMatch(next,/AIで新問を作る/);
 c.lookup=()=>undefined;
 assert.doesNotMatch(c.reviewActions(row,0),/next-created|retry-turn|AIで新問を作る/);
});
test('各質問で現在の位置と完了済みの数が変わる',()=>{
 const c=setup();
 for(let step=1;step<=3;step++){
  const html=c.stepMeter(step);
  assert.equal(html.split('class="done"').length-1,step-1);
  assert.equal(html.split('class="here"').length-1,1);
 }
});
