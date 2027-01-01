// 既存の公開画面のうち端末AIとの接続部だけを更新する。
export function integrate(html){
 if(!html.includes('async function localAnswer(')){
  if(html.includes('id="answer-form"'))throw Error('面接画面の構造が変わっています');
  return html;
 }
 const once=(before,after)=>{
  if(html.includes(after))return;
  if(!html.includes(before)||html.indexOf(before)!==html.lastIndexOf(before))
   throw Error('接続位置を確認してください '+before);
  html=html.replace(before,()=>after);
 };
 once('\nstartPages();','\nstartPages().then(scheduleWarm);');
 const start='async function localAnswer(row,turns){';
 once(start,start+'\n if(turns.length<3&&shortMode(activeModel))return briefInterview(row,turns);');
 const short='if(turns.length<3&&shortMode(activeModel))return briefInterview(row,turns);';
 once(short,short+'\n if(turns.length===3&&modelCatalog[activeModel]?.bytes&&shortMode(activeModel))return compactReview(row,turns);');
 once('const data=final?await localJSON(', 'ctx.資料=interviewMaterial(row,turns.at(-1),turns.length===1?900:680);\n const data=final?await localJSON(');
 once('${prev?`<div class="feedback">','${prev&&!prev.brief?`<div class="feedback">');
 once("${btn('hint',icon('bulb')", "${prev?.brief?'':btn('hint',icon('bulb')");
 if(!html.includes("r.compact?'講評は上の3項目にまとめました'"))once("${e(r.feedback)}</p>", "${r.brief?'追質問のみ':e(r.feedback)}</p>");
 once("r.brief?'追質問のみ':e(r.feedback)", "r.compact?'講評は上の3項目にまとめました':r.brief?'追質問のみ':e(r.feedback)");
 once('function go(tab,idx){','function go(tab,idx){\n cancelReservation();');
 const actions="if(a==='ai-stop'||(a==='close'&&busy&&pendingAI))return releaseAI();";
 once(actions,actions+"\n if(a==='drop-queue')return cancelReservation(true);\n if(a==='reselect-ai'&&!busy)return switchModel();\n if(['gpt','more','disconnect'].includes(a))cancelReservation();");
 once('if(next?.question===active.generated?.question)return go(\'practice\');',
  "if(a==='next-created'&&next?.question&&row.topic===active.topic&&row.index===active.index&&next.question===active.generated?.question)return go('practice');");
 if(!html.includes('${reviewActions(row,i)}')){
  const a=html.indexOf('<details><summary>3問のやり取りを読む</summary>${transcript(row.turns)}</details>');
  const b=html.indexOf('<p class="footnote">${r.model?',a);
  if(a<0||b<a||!html.slice(a,b).includes('oralButton(row,i)'))throw Error('講評下の操作を確認してください');
  once(html.slice(a,b),'${reviewActions(row,i)}\n ');
 }
 const hint='<div id="hint" class="hinttext"';
 once(hint,'${compareResponse(active)}\n '+hint);
 const disconnect="if(a==='disconnect'&&!busy)";
 once(disconnect,"if(a==='retry-turn')return retryTurn(idx,Number(b.dataset.turn));\n "+disconnect);
 const counter='<span class="counter"><span id="length">0</span> / 1500</span>';
 const footer='<div class="compose-bottom">';
 if(!html.includes('id="draft-note"')){
  if(html.split(counter).length!==2)throw Error('文字数の表示位置を確認してください');
  html=html.replace(counter,'');
  once(footer,'<div class="draft-meta"><span id="draft-note"></span>'+counter+'</div>\n '+footer);
 }
 once("ta.oninput=()=>{active.draft=ta.value;save('current',active);","bindComposer(ta);\n ta.oninput=()=>{active.draft=ta.value;writeDraft(ta);");
 once("if(!answer){$('#error').textContent=","if(!answer&&!useGPT&&!activeModel&&!preparing)return modelPicker();\n if(!answer){$('#error').textContent=");
 once("if(!useGPT&&!activeModel)return modelPicker(()=>submit(question));","if(!useGPT&&preparing?.queued)return toast('準備ができると自動で送信します。編集すると予約を解除できます。');\n if(!useGPT&&!activeModel)return modelPicker(()=>submit(question));");
 once("img-src data:; object-src 'none'","img-src data:; media-src blob:; object-src 'none'");
 const turnCount='<small>/ 03</small></span></div>';
 once(turnCount,turnCount+'\n ${voiceButton()}');
 const form='<form id="answer-form">';
 once(form,'${voicePanel()}\n '+form);
 once('bindComposer(ta);\n ta.oninput=', 'mountVoice();\n bindComposer(ta);\n ta.oninput=');
 once('function go(tab,idx){\n cancelReservation();','function go(tab,idx){\n cancelReservation();\n closeVoice();');
 once('function practice(){','function practice(){\n closeVoice();');
 once('function practiceMenu(){','function practiceMenu(){\n closeVoice();');
 once("busy=true;ta.readOnly=true;ta.blur();send.disabled=true;send.innerHTML='<i class=\"progressive\"></i> 確認中';",
  "busy=true;ta.readOnly=true;ta.blur();send.disabled=true;ta.form.dataset.replyWait='true';");
 once("const ctrl=new AbortController(),timer=setTimeout(()=>ctrl.abort(),50000);\n try{\n  let data;",
  "const ctrl=new AbortController(),timer=setTimeout(()=>ctrl.abort(new DOMException('timeout','TimeoutError')),50000);\n try{\n  let data;");
 const call="const resp=await pagesConnection.call('answer',";
 once(call,"workingAI(turns.length===3?'GPTが講評を作成中':'GPTが追質問を作成中',ctrl);\n  "+call);
 once('data=await resp.json().catch(()=>null);reportUsage(data?.remaining);',
  'data=await resp.json().catch(()=>null);ensureReplyCurrent(ctrl.signal);reportUsage(data?.remaining);');
 once("workingAI(turns.length===3?'講評を作成中…':'回答を確認中…');",
  "workingAI(turns.length===3?'講評をまとめています':'追質問を考えています');");
 const afterError="if(!useGPT){lastError=aiFailure(err);const st=$('#new-status');if(st)st.textContent=''}";
 once(afterError,afterError+"\n  else if(ctrl.signal.aborted)lastError=ctrl.signal.reason?.name==='TimeoutError'?errors.timeout:'待機をやめました。送信済みの分は利用回数に含まれる場合があります。';");
 once('}finally{stopClock();busy=false;clearTimeout(timer)}','}finally{stopClock();busy=false;clearTimeout(timer);restoreAnswer(ta)}');
 once('<span>${num(n+1)} <small>/ 03','${stepMeter(n+1)}<span>${num(n+1)} <small>/ 03');
 once('<div class="message" role="alert" id="error">${e(lastError)}</div></section>',
  '<div class="message" role="alert" id="error">${e(lastError)}</div>\n ${priorTurns(active)}</section>');
 once('<p class="over">REVIEW</p>','<div class="finish-heading"><span class="finish-fish" aria-hidden="true"></span><span>3問の講評</span></div>');
 const follow='\n}\n\nfunction literature(t){';
 once(follow,'\n finishFish();'+follow);
 once("reduceMotion.addEventListener('change',mountFish);","reduceMotion.addEventListener('change',mountFish);\nreduceMotion.addEventListener('change',finishFish);");
 return html;
}
