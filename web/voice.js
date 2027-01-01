// 音声は最大1分。この練習画面だけで再生する。端末ストレージや面接の送信データには入れない。
function voiceTimer(remaining){
 const seconds=Math.ceil(Math.min(60000,Math.max(0,remaining))/1000);
 return Math.floor(seconds/60)+':'+String(seconds%60).padStart(2,'0');
}
function voiceCapture({acquire,makeRecorder,now,tick,change,makeURL,dropURL,repeat,cancel}){
 let state='idle',started,interval,url='',stream,recorder,frames=[];
 const tell=(phase,message='')=>{state=phase;change(phase,{url,message})};
 const stopTracks=s=>s?.getTracks().forEach(track=>track.stop());
 function free(){
  cancel(interval);
  const current=recorder;
  recorder=null;
  if(current?.state==='recording')try{current.stop()}catch{}
  stopTracks(stream);stream=null;
 }
 function clear(){
  free();
  frames=[];
  if(url)dropURL(url);
  url='';
 }
 function error(){
  clear();
  tell('failed','録音できませんでした。マイクの許可を確認するか、タイマーのみで練習できます。');
 }
 function finish(){
  if(state==='requesting'){
   clear();tell('idle');return;
  }
  if(state!=='recording'&&state!=='timer')return;
  cancel(interval);
  tick(Math.max(0,60000-(now()-started)));
  if(state==='timer'){tell('done');return}
  tell('finishing');
  try{
   recorder.stop();
   stopTracks(stream);stream=null;
  }catch{error()}
 }
 function update(){
  if(!['recording','timer'].includes(state))return;
  const left=60000-(now()-started);
  if(left<=0)finish();
  else tick(left);
 }
 let ticket=0;
 async function start(mic){
  if(!['idle','ready','failed','done'].includes(state))return;
  const gen=++ticket;
  clear();
  if(mic){
   tell('requesting');
   try{
    const pending=await acquire();
    if(gen!==ticket||state!=='requesting'){stopTracks(pending);return}
    stream=pending;
    const rec=recorder=makeRecorder(stream);
    rec.ondataavailable=({data})=>{if(recorder===rec&&data?.size)frames.push(data)};
    rec.onerror=()=>{if(recorder===rec)error()};
    rec.onstop=()=>{
     if(recorder!==rec)return;
     free();
     if(!frames.length)return error();
     try{
      const clip=new Blob(frames,{type:rec.mimeType||frames[0].type});
      frames=[];url=makeURL(clip);
      tell('ready');
     }catch{error()}
    };
    rec.start();
   }catch{if(gen===ticket&&state==='requesting')error();return}
  }
  started=now();
  tell(mic?'recording':'timer');tick(60000);
  interval=repeat(update,200);
 }
 return {start,finish,dispose(){ticket++;state='closed';clear()}};
}

let voiceSession;
function voiceButton(){
 return '<button type="button" class="voice-open" aria-label="声で練習" aria-expanded="false" aria-controls="voice-panel">'+
  '<svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="M0 6h2v4H0zM4 2h2v12H4zM8 4h2v8H8zM12 0h2v16h-2z"/></svg>'+
  '<span>声で練習</span></button>';
}
function closeVoice(){
 voiceSession?.dispose();
 voiceSession=null;
}
function mountVoice(){
 const toggle=$('.voice-open'),panel=$('#voice-panel'),form=$('#answer-form');
 if(!toggle||!panel||!form)return;
 const mic=!!navigator.mediaDevices?.getUserMedia&&typeof MediaRecorder==='function';
 toggle.onclick=()=>{
  if(busy)return;
  if(voiceSession){closeVoice();return}
  cancelReservation(true);
  form.hidden=true;panel.hidden=false;
  toggle.setAttribute('aria-expanded','true');
  const meter=panel.querySelector('progress'),clock=panel.querySelector('time');
  const notice=panel.querySelector('[role=status]'),player=panel.querySelector('audio');
  const record=panel.querySelector('.voice-record'),timer=panel.querySelector('.voice-timer');
  const stop=panel.querySelector('.voice-stop'),back=panel.querySelector('.voice-back');
  const unplay=()=>{
   player.pause();player.removeAttribute('src');player.load();player.hidden=true;
  };
  const change=(phase,{url,message}={})=>{
   const working=['recording','timer','requesting','finishing'].includes(phase);
   const messages={
    idle:mic?'最長60秒。録音は送信せず、入力に戻ると消えます。':'録音は使えません。60秒で答える練習ができます。',
    recording:'録音中',timer:'タイマーのみ・録音なし',requesting:'マイクの許可を待っています',
    finishing:'録音を準備しています',ready:'聞き返したら、回答を文字で入力してください。',
    done:'おつかれさまでした。答えを短くまとめてみましょう。'
   };
   panel.dataset.phase=phase;
   notice.textContent=message||messages[phase];
   record.hidden=!mic||working;timer.hidden=working||phase==='ready';
   record.textContent=phase==='ready'?'録り直す':'録音する';
   stop.hidden=!working;stop.disabled=phase==='finishing';
   stop.textContent=phase==='requesting'?'取り消す':'止める';
   timer.className='voice-timer '+(mic?'light':'cta');
   back.textContent=phase==='ready'?'録音を消して入力へ':'入力に戻る';
   if(url){player.src=url;player.hidden=false}
   if(phase==='recording'||phase==='timer')stop.focus({preventScroll:true});
  };
  const capture=voiceCapture({
   acquire:()=>navigator.mediaDevices.getUserMedia({audio:true}),makeRecorder:s=>new MediaRecorder(s),
   now:()=>performance.now(),repeat:setInterval,cancel:clearInterval,
   makeURL:b=>URL.createObjectURL(b),dropURL:u=>URL.revokeObjectURL(u),
   tick:left=>{clock.textContent=voiceTimer(left);meter.value=(60000-left)/60000},change
  });
  record.onclick=()=>{unplay();capture.start(true)};
  timer.onclick=()=>capture.start(false);
  stop.onclick=capture.finish;
  back.onclick=()=>{closeVoice();toggle.focus({preventScroll:true})};
  voiceSession={stop(){player.pause();capture.finish()},dispose(){
   unplay();capture.dispose();panel.hidden=true;form.hidden=false;
   toggle.setAttribute('aria-expanded','false');
   meter.value=0;clock.textContent='1:00';positionComposer();
  }};
  change('idle');panel.scrollIntoView({block:'nearest'});
 };
}
function voicePanel(){
 return '<section id="voice-panel" aria-label="声で練習" hidden>'+
  '<div class="voice-meter"><time>1:00</time><progress value="0" max="1" aria-label="経過時間"></progress></div>'+
  '<audio controls preload="metadata" aria-label="録音した回答" hidden></audio>'+
  '<p role="status"></p><div class="voice-actions">'+
  '<button class="voice-record cta">録音する</button><button class="voice-timer light">タイマーのみ</button>'+
  '<button class="voice-stop cta">止める</button><button class="voice-back light">入力に戻る</button></div></section>';
}
if(typeof window!=='undefined'){
 window.addEventListener('pagehide',closeVoice);
 document.addEventListener('visibilitychange',()=>{if(document.hidden)voiceSession?.stop()});
}
