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
 const transcriptEnd='${transcript(row.turns)}</details>';
 once(transcriptEnd,transcriptEnd+'\n ${compareResponse(row,true)}\n ${retryOptions(row,i)}');
 const hint='<div id="hint" class="hinttext"';
 once(hint,'${compareResponse(active)}\n '+hint);
 const disconnect="if(a==='disconnect'&&!busy)";
 once(disconnect,"if(a==='retry-turn')return retryTurn(idx,Number(b.dataset.turn));\n "+disconnect);
 return html;
}
