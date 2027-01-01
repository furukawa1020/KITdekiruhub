const mb=n=>Math.ceil(n/1e6)+' MB';
const sessionTime={};
const duration=ms=>(ms/1000).toFixed(1)+'秒';
function speedSample(job,p,now){
 if(!job.samples||p.stage!=='transfer'||job.samples.at(-1)?.bytes>p.loaded)job.samples=[];
 if(p.stage!=='transfer')return;
 const last=job.samples.at(-1);
 if(!last||last.bytes!==p.loaded){
  job.samples.push({time:now,bytes:p.loaded});
  while(job.samples.length>1&&job.samples[0].time<now-8000)job.samples.shift();
 }
 const first=job.samples[0],seconds=(now-first.time)/1000;
 if(now-job.samples.at(-1).time>8000)return '受信を待っています';
 if(seconds<1||job.samples.length<3)return '';
 const speed=(p.loaded-first.bytes)/seconds;
 if(!Number.isFinite(speed)||speed<=0)return '';
 let label=(speed/1e6).toFixed(1)+' MB/s';
 const remaining=(p.total-p.loaded)/speed;
 if(seconds>=3&&remaining>0&&Number.isFinite(remaining))
  label+=' · 残り約'+(remaining>=90?Math.ceil(remaining/60)+'分':Math.ceil(remaining)+'秒');
 return label;
}
function progressText(job){
 const p=job.progress;
 const rate=speedSample(job,p,performance.now());
 if(p.stage==='gpu')return 'GPUの準備　'+Math.floor(100*(p.ratio||0))+'%';
 if(p.stage==='verify')return '保存分を照合中　'+mb(p.loaded);
 if(p.stage==='lock')return '別のタブでの取得を待っています';
 if(p.stage==='retry')return '接続を再試行中';
 if(p.stage==='init'||p.loaded&&p.loaded===p.total)return 'モデルを起動中';
 if(p.stage!=='transfer')return '起動準備中';
 return [mb(p.loaded)+' / '+mb(p.total),rate].filter(Boolean).join(' · ');
}
let progressClock;
if(typeof window!=='undefined')window.addEventListener('online',()=>{
 if($('#ai-preparation [role=alert]')||$('#transfer-warning'))toast('接続が戻りました。端末AIを選んで再開できます。');
});
function paintPreparation(error){
 syncComposer();
 const bar=$('#ai-preparation');
 if(!bar)return;
 bar.setAttribute('role','group');bar.removeAttribute('aria-live');
 if(!preparing||error){
  clearInterval(progressClock);progressClock=undefined;
  bar.replaceChildren();
  if(error){
   bar.innerHTML='<span role="alert">'+e(error)+'</span>'+btn('models','選び直す','hint')+btn('ai-stop','閉じる','hint');
  }
  return;
 }
 if(!$('#ai-detail')){
  bar.innerHTML='<div class="ai-progress"><span id="ai-stage" role="status"></span><span id="ai-detail" aria-hidden="true"></span>'+
   '<progress aria-label="端末AIの準備" max="1"></progress></div>'+
   '<div class="ai-controls">'+btn('drop-queue','予約解除','hint')+btn('reselect-ai','変更','hint')+btn('ai-stop','中止','hint')+'</div>';
  clearInterval(progressClock);
  progressClock=setInterval(()=>paintPreparation(),1500);
 }
 const p=preparing.progress,progress=bar.querySelector('progress');
 const ratio=p.total?p.loaded/p.total:p.ratio;
 if(Number.isFinite(ratio))progress.value=ratio;
 else progress.removeAttribute('value');
 const queued=!!preparing.queued;
 bar.querySelector('[data-action=drop-queue]').hidden=!queued;
 const stage=queued?'準備後に自動送信':preparing.cacheOnly?'自動起動':'端末AI';
 const title=stage+' · '+({transfer:'受信中',verify:'保存分を照合中',init:'起動中',lock:'別タブの完了待ち',retry:'再接続中',runtime:'準備中',gpu:'GPUの準備中'}[p.stage]||'準備中');
 const label=$('#ai-stage');
 if(label.getAttribute('aria-label')!==title){
  label.setAttribute('aria-label',title);
  label.textContent=stage+'　';
 }
 $('#ai-detail').textContent=progressText(preparing);
}
function cancelReservation(announce=false){
 if(!preparing?.queued)return;
 preparing.queued.dispose();preparing.queued=null;paintPreparation();
 if(announce)toast('実行予約を解除しました。モデルの準備は続けます。');
}
function switchModel(){
 releaseAI();modelPicker();
}
function showSessionTime(){
 const el=$('#timing-info');
 if(!el)return;
 const times=[];
 for(const [key,title] of [['launch','起動'],['reply','生成']]){
  const entry=sessionTime[key];
  if(entry)times.push(title+' '+duration(entry.ms)+'（'+modelName(entry.id)+'）');
 }
 el.hidden=!times.length;
 el.textContent=times.length?'今回のタブでの直近の時間　'+times.join('　'):'';
}
async function modelPicker(resume,message=''){
 if(preparing){
  if(resume&&!useGPT){
   queueLocal(resume);
  }else toast('端末AIを準備中です。変更するには「中止」を押してください。');
  return;
 }
 const ticket=++modelDialog;
 const info=message?'<p class="message" role="alert">'+e(message)+'</p>':'';
 const current=activeModel;
 const state={current,stored:{},economy:!!navigator.connection?.saveData};
 let manual='',ready=false,free,removing=false;
 dialog('端末AI',info+'<div class="model-list" id="variants"></div><p id="model-info"></p>'+
  '<label class="short-option"><input type="checkbox" id="brief-mode"> 追質問を優先し、最後に講評</label>'+
  '<details id="ai-settings"><summary>起動と保存</summary>'+
  '<label class="short-option" id="warm-label"><input type="checkbox" id="auto-warm"> 次回から保存分を自動起動</label>'+
  '<label class="short-option" id="audit-label" hidden><input type="checkbox" id="audit-local"> 今回は全体を再検証し、破損分を取得</label>'+
  '<p class="model-note" id="warm-note"></p><p class="model-note" id="disk-info"></p>'+
  '<p class="model-note" id="timing-info" hidden></p>'+
  '<button class="hint" id="remove-model" hidden>選択中のモデルを削除</button>'+
  '<button class="hint" id="clear-local" hidden>CPUモデルと実行ファイルをすべて削除</button></details>'+
  '<p id="transfer-warning" role="status"></p>'+
  '<div class="model-options">'+(current?btn('unload-ai','メモリ解放','light'):'')+btn('load-ai','準備する','cta','id="load-ai"')+'</div>');
 const list=$('#variants'),start=$('#load-ai'),clear=$('#clear-local'),remove=$('#remove-model');
 const warm=$('#auto-warm'),warmLabel=$('#warm-label'),note=$('#warm-note'),disk=$('#disk-info'),warning=$('#transfer-warning');
 showSessionTime();
 const audit=$('#audit-local');
 const brief=$('#brief-mode');let changed=false;
 brief.onchange=()=>{changed=true;save('shortInterview',brief.checked);update()};
 const selected=()=>list.querySelector(':checked').value;
 const valid=()=>modal.open&&ticket===modelDialog&&list.isConnected;
 function update(){
  const id=selected(),m=modelCatalog[id],stored=state.stored[id]||0,chosen=warmId();
  const need=m.bytes?m.bytes-stored:0;
  if(!changed)brief.checked=shortMode(id);
  $('#model-info').textContent=m.vram?'4ビット量子化。GPUメモリの目安は '+m.vram+'。':
   id==='native'?'導入済みの内蔵AIで処理します。':
   (id==='lite'?'軽量版。':'標準版。')+
   (need?'初回は実行ファイルも取得します。':'保存したモデルを確認して起動します。');
  if(resume)$('#model-info').textContent+=' 準備が終わると自動で練習を続けます。';
  else if(!current&&view==='practice')$('#model-info').textContent+=' 準備中も回答を書けます。';
  warmLabel.hidden=!m.bytes;
  $('#audit-label').hidden=!stored;
  if(!stored)audit.checked=false;
  warm.checked=chosen===id;
  note.textContent=(chosen?'自動起動は '+modelName(chosen)+'。':'')+
   '自動起動は通常版で保存が完了したCPUモデルのみ。追加通信は行いません。';
  disk.textContent=[m.bytes&&ready?'本体の保存済み '+mb(stored)+' / '+mb(m.bytes):'',
   Number.isFinite(free)?'保存の空き 約 '+mb(free):'',
   state.economy?'データ節約中のため直列取得':'','資料と回答は端末内で処理します。'].filter(Boolean).join('　');
  remove.hidden=!stored;
  remove.textContent=modelName(id)+' の保存分を削除';
  clear.hidden=!state.hasCache;
  const offline=navigator.onLine===false&&id!==current&&ready&&need>0;
  warning.textContent=offline?'オフラインです。未保存の分を取得するには接続が必要です。':
   id!==current&&need&&free<need+16e6?'空き容量が少ないため、保存できない場合があります。':'';
  start.disabled=removing||(offline&&id==='lite');
  start.textContent=audit.checked?'検証して起動':current===id||id==='native'?'使う':stored&&need?'続きから取得':stored?'起動する':'準備する';
 }
 function render(){
  const {first,ids}=localCandidates(state);
  const focus=list.contains(document.activeElement);
  list.innerHTML=ids.map(id=>{
   const m=modelCatalog[id],stored=state.stored[id]||0;
   const size=current===id?'使用中':!m.bytes?(m.vram?'約 ':'')+m.size:
    stored===m.bytes?'本体保存済み':(stored?'残り ':'約 ')+mb(m.bytes-stored);
   return '<label><input type="radio" name="variant" value="'+id+'" '+((manual||first)===id?'checked':'')+'><b>'+m.name+'</b><small>'+size+'</small></label>';
  }).join('');
  if(focus)list.querySelector(':checked').focus();
  update();
 }
 audit.onchange=update;
 list.onchange=()=>{audit.checked=false;manual=selected();update()};
 warm.onchange=()=>{
  if(!setWarm(warm.checked?selected():''))toast('このブラウザでは設定を保存できません。');
  update();
 };
 start.onclick=()=>{
  if(busy||!valid()||removing)return;
  const id=selected();modal.close();
  prepareLocal(id,resume,false,audit.checked);
 };
 async function inspect(){
  const [snapshot,storage]=await Promise.all([
   withinProbe(async()=>{
    if(!await caches.has(localCacheName))return;
    const cache=await caches.open(localCacheName);
    const [lite,cpu]=await Promise.all(['lite','cpu'].map(id=>weightStore(modelCatalog[id],cache).saved()));
    return {lite,cpu};
   },1800),
   withinProbe(()=>navigator.storage?.estimate?.())
  ]);
  if(!valid())return;
  state.hasCache=!!snapshot;state.stored=snapshot||{};
  free=storage?Math.max(0,storage.quota-storage.usage):undefined;ready=true;
  render();
 }
 async function erase(all){
  const id=selected();
  if(removing||!confirm((all?'追加保存したCPUモデルと実行ファイル':modelName(id)+' の保存分')+'を削除しますか？ 資料と回答は残ります。'))return;
  removing=true;remove.disabled=clear.disabled=start.disabled=true;
  try{
   if(all)await caches.delete(localCacheName);
   else await weightStore(modelCatalog[id],await caches.open(localCacheName)).remove();
   if(all||warmId()===id)setWarm('');
   await inspect();toast('保存分を削除しました。');
  }catch(err){toast(err.message==='busy'?'別のタブで取得中です。':'削除できませんでした。')}
  finally{removing=false;remove.disabled=clear.disabled=false;if(valid())update()}
 }
 clear.onclick=()=>erase(true);remove.onclick=()=>erase(false);
 const connection=()=>{if(valid())update()};
 window.addEventListener('online',connection);
 window.addEventListener('offline',connection);
 modal.addEventListener('close',()=>{
  window.removeEventListener('online',connection);window.removeEventListener('offline',connection);
 },{once:true});
 render();
 const [gpu,native]=await Promise.all([
  withinProbe(()=>navigator.gpu?.requestAdapter({powerPreference:'high-performance'}).then(Boolean)),
  nativeReady(),inspect()
 ]);
 if(!valid())return;
 state.gpu=gpu;state.native=native;render();
}
