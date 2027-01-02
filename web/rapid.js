// 回答をローカルで分類し、候補から問う角度を選ぶ。文章の自由生成と正誤判定は行わない。
const rapidName='即答・端末内選択';
const generalTopic={
 id:'general',title:'説明の具体化',
 questions:['今の答えを具体的な一場面で説明できますか？','そう判断した一番の根拠は何ですか？',
  'どんな場合には別の答えになりますか？','他の案と比べて、何を優先しましたか？','その考えをどう確かめますか？',
  '初めて聞く人に一文で説明するとどうなりますか？'],
 advice:'結論に続けて、具体例を一つと、その例が根拠になる理由を加えましょう。',outline:'結論 → 根拠 → 具体例 → 当てはまる範囲'
};
function rapidSample(text){
 if(!text)return '';
 if(text.length<=1800)return text;
 const mid=Math.floor(text.length/2);
 return [text.slice(0,600),text.slice(mid-300,mid+300),text.slice(-600)].join('\n');
}
function rapidContext(row){
 const topic=lookup(row.topic);
 if(!topic?.custom)return '';
 const source=id=>rapidSample(docs.find(d=>d.id===id)?.text);
 return [topic.title,source(topic.id),topic.other?source(topic.other):''].join('\n');
}
function rapidRank(turns,source=''){
 const now=turns.at(-1)||{},prev=turns.at(-2);
 const vector=txt=>scoreText(rapidModel,txt||'');
 const answer=vector(now.answer),question=vector(now.question),prior=vector(prev?.answer);
 const notes=vector(rapidSample(source));
 // 直近の内容を優先し、短い返答では文脈も使う。長い資料の点数には上限を設ける。
 const confident=Math.max(...answer)>=155;
 return rapidBank.map((topic,i)=>{
  const context=Math.min(600,question[i])*.55+Math.min(600,prior[i])*.62+Math.min(850,notes[i])*.30;
  return {topic,score:answer[i]+context*(confident ? .20 : 1)};
 }).filter(x=>x.score>=88).sort((a,b)=>b.score-a.score);
}
function rapidPick(pool,used,recent){
 const excluded=new Set(used.map(questionKey));
 const age=new Map();
 recent.forEach((q,i)=>{const k=questionKey(q);if(!age.has(k))age.set(k,i)});
 let choice,oldest=-1;
 for(const topic of pool){
  for(const question of topic.questions){
   const key=questionKey(question);
   if(excluded.has(key))continue;
   const item={question,hint:topic.advice,device:true,rapid:true,model:rapidName};
   if(!age.has(key))return item;
   if(age.get(key)>oldest){choice=item;oldest=age.get(key)}
  }
 }
 if(!choice)throw Error('duplicate');
 return choice;
}
function rapidPast(row){
 return historyRows.filter(h=>h.topic===row.topic).slice(0,50).flatMap(h=>h.turns.map(t=>t.question));
}
function rapidStarter(row){
 const source=rapidContext(row);
 const rank=rapidRank([],source).map(x=>x.topic);
 const candidates=rapidBank.filter(t=>row.topic==='prior'?priorTopics.has(t.id):
  row.topic==='core'?t.section==='core'&&!priorTopics.has(t.id):t.section===row.topic);
 const pool=source?[...rank,generalTopic,...rapidBank]:candidates.length?candidates:[generalTopic];
 const recent=seenQuestions.filter(x=>x.topic===row.topic).map(x=>x.q);
 return rapidPick(pool,[starter(row)[0]],[...recent,...rapidPast(row)]);
}
const priorTopics=new Set(['related','conflict','replicate','surveyLit','baseline','limits']);
function rapidAnswer(row,turns){
 const source=rapidContext(row);
 const ranked=rapidRank(turns,source);
 const target=ranked[0]?.topic||generalTopic;
 const tag={rapid:true,model:rapidName,device:true,feedback:''};
 if(turns.length<3){
  const item=rapidPick([target],turns.map(t=>t.question),rapidPast(row));
  return {...tag,brief:true,next:item.question,hint:item.hint};
 }
 const first=rapidRank(turns.slice(0,1),source)[0]?.topic||generalTopic;
 const last=turns.at(-1).answer.trim();
 const quote=Array.from(last);
 return {...tag,compact:true,
  strength:'「'+quote.slice(0,95).join('')+(quote.length>95?'…':'')+'」',
  improvement:target.advice,
  example:first.outline};
}
