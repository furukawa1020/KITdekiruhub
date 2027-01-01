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
