// 最初の回答を書いている間にも、本人の操作でモデルを準備できる。
function submitCaption({cloud,signed,ready,loading,queued,hasText,final}){
 if(cloud&&!signed)return 'ログイン';
 if(!cloud&&!ready){
  if(queued)return '予約済み';
  if(loading)return hasText?'予約する':'準備中';
  if(!hasText)return 'AIを準備';
 }
 return final?'講評を見る':'回答する';
}
function syncComposer(){
 if(typeof document==='undefined')return;
 const ta=$('#answer'),send=$('#submit');
 if(!ta||!send||ta.readOnly)return;
 const hasText=!!ta.value.trim();
 const label=submitCaption({cloud:useGPT,signed:!!account,ready:!!activeModel,loading:!!preparing,
  queued:!!preparing?.queued,hasText,final:active.turns.length===2});
 if(send.textContent!==label)send.textContent=label;
 send.disabled=!useGPT&&!hasText&&!!preparing;
 const device=$('#answer-form [data-action=device]');
 if(device){
  const title=activeModel?modelName(activeModel)+' を使用中':preparing?'端末AIを準備中':'端末AIを選ぶ';
  device.title=title;device.setAttribute('aria-label',title);
  device.classList.toggle('loaded',!useGPT&&!!activeModel);
 }
}
function writeDraft(ta){
 const saved=save('current',active);
 const notice=$('#draft-note');
 if(notice)notice.textContent=saved?(remembered?'端末に保存済み':'このタブに保存済み'):'保存できません';
 syncComposer();
}
function fitAnswer(ta){
 // 入力中のカーソル位置とスクロールを保ち、長文だけを枠内でスクロールする。
 const top=ta.scrollTop;
 ta.style.height='0px';
 ta.style.height=ta.scrollHeight+'px';
 ta.scrollTop=document.activeElement===ta&&ta.selectionStart===ta.value.length?ta.scrollHeight:top;
}
function positionComposer(){
 const ta=document.querySelector('#answer');
 if(!ta)return;
 const win=window.visualViewport,height=win?.height||window.innerHeight;
 const small=window.innerWidth<=760&&height<=540&&(!win||win.scale===1);
 ta.closest('.interview').classList.toggle('compact-input',small);
 fitAnswer(ta);
 if(document.activeElement!==ta||window.innerWidth>760||win?.scale>1)return;
 const form=ta.form.getBoundingClientRect();
 const offset=win?.offsetTop||0,over=form.bottom-offset-height+10;
 if(over>0)window.scrollBy(0,Math.min(over,Math.max(0,form.top-offset)));
}
function bindComposer(ta){
 if(ta.value&&local)$('#draft-note').textContent=remembered?'端末に保存済み':'このタブに保存済み';
 syncComposer();
 ta.addEventListener('input',positionComposer);
 ta.addEventListener('focus',()=>requestAnimationFrame(positionComposer));
 positionComposer();
}
if(typeof window!=='undefined'){
 window.addEventListener('resize',positionComposer);
 window.visualViewport?.addEventListener('resize',positionComposer);
}

// 同じ処理の待ち表示を一か所にまとめる。途中の講評もこの領域だけを更新する。
function showReplyWait(label,controller){
 const box=$('#new-status'),ta=$('#answer');
 if(!ta?.readOnly||!box)return false;
 const form=ta.form;
 if(!form?.dataset.replyWait)return false;
 const first=!box.querySelector('.wait-line');
 if(first){
  form.hidden=true;
  const answer=document.createElement('details'),title=document.createElement('summary'),body=document.createElement('p');
  answer.className='sent-answer previous';
  title.textContent='いまの回答を読む';
  body.textContent=ta.value;
  answer.append(title,body);box.after(answer);
  box.innerHTML='<span class="wait-line"><span class="wait-pixels" aria-hidden="true"><i></i><i></i><i></i></span>'+
   '<strong></strong><span class="wait-time" aria-hidden="true"></span>'+
   '<button id="local-stop" class="hint" type="button"></button></span>';
  const started=performance.now(),out=box.querySelector('.wait-time');
  stopClock();
  aiClock=setInterval(()=>{
   if(!box.isConnected||!busy){stopClock();return}
   out.textContent=Math.floor((performance.now()-started)/1000)+'秒';
  },1000);
  box.scrollIntoView({block:'nearest'});
 }
 box.querySelector('strong').textContent=label.replace(/…+$/,'');
 const stop=box.querySelector('#local-stop');
 stop.textContent=controller?'待機をやめる':'中止';
 stop.onclick=()=>{
  if(controller)controller.abort();
  else releaseAI();
 };
 return true;
}
function restoreAnswer(ta){
 if(!ta.isConnected)return;
 const box=$('#new-status');
 if(box)box.replaceChildren();
 document.querySelector('.sent-answer')?.remove();
 delete ta.form.dataset.replyWait;ta.form.hidden=false;
 syncComposer();positionComposer();
}
function ensureReplyCurrent(signal){
 if(signal.aborted)throw Error(signal.reason?.name==='TimeoutError'?'timeout':'cancelled');
}

function stepMeter(step){
 return '<span class="step-meter" aria-hidden="true">'+[1,2,3].map(i=>
  '<i class="'+(i<step?'done':i===step?'here':'')+'"></i>').join('')+'</span>';
}
function priorTurns(row){
 if(!row.turns.length)return '';
 return '<details class="previous prior-turns"><summary>ここまでの回答</summary>'+transcript(row.turns)+'</details>';
}
function reviewActions(row,index){
 const last=row.turns.at(-1),topic=lookup(row.topic),attr='data-index="'+index+'"';
 const all=retryOptions(row,index)||'<details class="previous"><summary>3問のやり取りを読む</summary>'+transcript(row.turns)+'</details>';
 const record=compareResponse(row,true)+all;
 if(!topic?.questions?.[row.index])return record;
 const next=last.following?.question;
 const change=topic.questions.length>1?btn('continue','次の問題へ','cta',attr):btn('topic','テーマを選ぶ','cta');
 const primary=next?btn('next-created','次の問題へ','cta',attr):change;
 const sub=next?(topic.questions.length>1?btn('continue','別の固定問題へ','light',attr):''):
  '<details class="previous generate-more"><summary>AIで新問を作る</summary>'+oralButton(row,index)+'</details>';
 return record+(next?'<p class="next-question"><b>次の問い</b>'+e(next)+'</p>':'')+
  '<div class="review-actions">'+primary+btn('redo',icon('repeat')+'最初から答え直す','light',attr)+'</div>'+sub;
}
function finishFish(){
 const slot=$('.finish-fish');
 if(!slot)return;
 const fish=$('#fish').content.cloneNode(true);
 if(reduceMotion.matches)fish.querySelectorAll('animate,animateTransform').forEach(a=>a.remove());
 slot.replaceChildren(fish);
}
