import test from 'node:test';
import assert from 'node:assert/strict';
import {runInNewContext} from 'node:vm';
import {code} from './build.mjs';

function setup(extra={}){
 const scope={...extra};
 runInNewContext(code,scope);
 return scope;
}

test('入力の前から準備でき、待機中は予約と通常の送信を区別できる',()=>{
 const {submitCaption}=setup();
 assert.equal(submitCaption({}),'AIを準備');
 assert.equal(submitCaption({loading:true}),'準備中');
 assert.equal(submitCaption({loading:true,hasText:true}),'予約する');
 assert.equal(submitCaption({loading:true,hasText:true,queued:true}),'予約済み');
 assert.equal(submitCaption({ready:true}),'回答する');
 assert.equal(submitCaption({ready:true,final:true}),'講評を見る');
 assert.equal(submitCaption({cloud:true,queued:true}),'ログイン');
 assert.equal(submitCaption({cloud:true,signed:true,loading:true,final:true}),'講評を見る');
});
test('長文を貼り付けたときは末尾を表示し、文中の編集中は勝手にスクロールしない',()=>{
 const ta={style:{},scrollHeight:265,scrollTop:45,value:'原稿',selectionStart:1};
 const {fitAnswer}=setup({document:{activeElement:ta}});
 fitAnswer(ta);assert.equal(ta.scrollTop,45);
 ta.selectionStart=2;fitAnswer(ta);
 assert.equal(ta.scrollTop,265);assert.equal(ta.style.height,'265px');
});
test('保存が拒否されたときに保存済みと表示しない',()=>{
 const notice={};
 const {writeDraft}=setup({$:()=>notice,active:{},save:()=>false,remembered:true});
 writeDraft({});assert.equal(notice.textContent,'保存できません');
});

test('GPTの待機をやめた後に届いた結果と、期限切れの結果を区別して破棄する',()=>{
 const {ensureReplyCurrent}=setup();
 const ctrl=new AbortController();
 assert.doesNotThrow(()=>ensureReplyCurrent(ctrl.signal));
 ctrl.abort();
 assert.throws(()=>ensureReplyCurrent(ctrl.signal),/cancelled/);
 const timeout=new AbortController();
 timeout.abort(new DOMException('timeout','TimeoutError'));
 assert.throws(()=>ensureReplyCurrent(timeout.signal),/timeout/);
});

test('待ち時間に送信した文章を安全に見返せて、再試行では表示も時計も増えない',()=>{
 const seconds=[],panels=[];
 const element=()=>({children:[],append(...nodes){this.children.push(...nodes)}});
 const form={dataset:{replyWait:'true'}},ta={form,readOnly:true,value:'<img src=x>'};
 const stop={},title={},box={isConnected:true,scrollIntoView(){},after:panel=>panels.push(panel),
  querySelector:sel=>sel==='.wait-line'?box.innerHTML:sel==='#local-stop'?stop:title};
 const env=setup({document:{createElement:element},$:s=>s==='#answer'?ta:box,
  performance:{now:()=>10},clearInterval(){},setInterval:fn=>seconds.push(fn)});
 assert.equal(env.showReplyWait('生成中'),true);
 assert.equal(env.showReplyWait('再試行'),true);
 assert.equal(title.textContent,'再試行');
 assert.equal(stop.textContent,'中止');assert.equal(form.hidden,true);
 assert.equal(seconds.length,1);assert.equal(panels.length,1);
 const body=panels[0].children[1];
 assert.equal(body.textContent,ta.value);assert.equal(body.innerHTML,undefined);
 const ctrl=new AbortController();env.showReplyWait('GPT',ctrl);
 assert.equal(stop.textContent,'待機をやめる');stop.onclick();assert.equal(ctrl.signal.aborted,true);
});
