// 完了した記録は変更せず、選んだ問いの直前までを新しい練習に引き継ぐ。
function canRetryTurn(row,turn){
 if(![1,2].includes(turn)||!Number.isFinite(row?.finished)||row.turns?.length!==3)return false;
 const question=lookup(row.topic)?.questions?.[row.index]?.[0];
 if(!question||(row.generated?.question||question)!==row.turns[0]?.question)return false;
 for(let i=1;i<=turn;i++){
  const current=row.turns[i],prior=row.turns[i-1];
  if(!current?.question||prior?.next!==current.question||!prior.answer||!current.answer)return false;
 }
 return true;
}
function retryOptions(row,index){
 if(![1,2].some(t=>canRetryTurn(row,t)))return '';
 const pairs=row.turns.map((r,t)=>{
  const label='Q.'+num(t+1);
  const retry=canRetryTurn(row,t)?btn('retry-turn','ここから答え直す','hint',
   'data-index="'+index+'" data-turn="'+t+'" aria-label="'+label+' から答え直す"'):'';
  const comment=r.brief||r.compact||!r.feedback?'':'<p class="note">'+e(r.feedback)+'</p>';
  const model=r.model?e(r.model):r.device?'端末内':'GPT';
  return '<section class="pair"><h3><span class="number">'+label+'</span>　'+e(r.question)+'</h3>'+
   '<p>'+e(r.answer)+'</p>'+comment+'<div class="pair-tools"><small>'+model+'</small>'+retry+'</div></section>';
 }).join('');
 return '<details class="rehearsal previous"><summary>3問の回答を見る・答え直す</summary>'+pairs+'</details>';
}
function retryTurn(index,turn){
 const row=historyRows[index],previous=active;
 const start=()=>{
  if(busy||active!==previous||historyRows[index]!==row||!canRetryTurn(row,turn))
   return toast('元の問題または資料が変わりました。練習記録を確認してください。');
  const next=fresh(row.topic,row.index);
  if(row.generated)next.generated={...row.generated};
  next.turns=row.turns.slice(0,turn).map(t=>({...t}));
  next.rehearsal={finished:row.finished,turn};
  active=next;
  save('current',active);
  lastError='';
  go('practice');
 };
 if(busy||!Number.isInteger(index)||!canRetryTurn(row,turn))return;
 if(active.draft?.trim()||active.turns.length)return dialog('今の練習を終了しますか？',
  '<p>進行中の回答と下書きは消えます。完了した練習の記録は残ります。</p>','答え直す',start);
 start();
}
// 前回の回答は端末の履歴から表示時に参照する。新しい下書きや生成用の入力に含めない。
function compareResponse(row,completed=false){
 const ref=row.rehearsal;
 if(!ref||![1,2].includes(ref.turn)||(!completed&&row.turns.length!==ref.turn))return '';
 const prev=historyRows.find(r=>r.finished===ref.finished&&r.topic===row.topic&&r.index===row.index);
 if(!canRetryTurn(prev,ref.turn)||prev.turns[ref.turn].question!==row.turns[ref.turn-1]?.next)return '';
 const prior=prev.turns[ref.turn],current=row.turns[ref.turn];
 if(completed&&prior.question!==current?.question)return '';
 const title=completed?'Q.'+num(ref.turn+1)+' の回答を比べる':'前回の回答を見る';
 const before='<p>'+e(prior.answer)+'</p>';
 return '<details class="rehearsal"><summary>'+title+'</summary>'+
  (completed?'<h3>'+e(prior.question)+'</h3><strong>前回</strong>'+before+
   '<strong>今回</strong><p>'+e(current.answer)+'</p>':before)+'</details>';
}
