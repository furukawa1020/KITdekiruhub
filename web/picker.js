const mb=n=>Math.ceil(n/1e6)+' MB';
function progressText(job){
 const p=job.progress;
 if(p.stage==='gpu')return 'GPUの準備　'+Math.floor(100*(p.ratio||0))+'%';
 if(p.stage==='restore')return '保存分を確認中　'+mb(p.loaded);
 if(p.stage==='retry')return '接続を再試行中';
 if(p.stage==='init'||p.loaded&&p.loaded===p.total)return 'モデルを起動中';
 if(p.stage!=='transfer')return '起動準備中';
 const now=performance.now();
 if(!job.sample||job.sample.bytes>p.loaded)job.sample={time:now,bytes:p.loaded};
 const seconds=(now-job.sample.time)/1000;
 const speed=(p.loaded-job.sample.bytes)/seconds;
 const remaining=(p.total-p.loaded)/speed;
 let text=mb(p.loaded)+' / '+mb(p.total);
 if(seconds>=1&&speed>0){
  text+=' · '+(speed/1e6).toFixed(1)+' MB/s';
  if(seconds>=3&&Number.isFinite(remaining))text+=' · 残り約'+(remaining>=90?Math.ceil(remaining/60)+'分':Math.ceil(remaining)+'秒');
 }
 return text;
}
function paintPreparation(error){
 const bar=$('#ai-preparation');
 if(!bar)return;
 if(error){
  bar.innerHTML='<span role="alert">'+e(error)+'</span>'+btn('models','選び直す','hint')+btn('ai-stop','閉じる','hint');
  return;
 }
 if(!preparing){bar.replaceChildren();return}
 if(!$('#ai-detail')){
  bar.innerHTML='<div><div id="ai-detail"></div><progress aria-label="端末AIの準備" max="1"></progress></div>'+btn('ai-stop','中止','hint');
 }
 const p=preparing.progress,progress=bar.querySelector('progress');
 const ratio=p.total?p.loaded/p.total:p.ratio;
 if(Number.isFinite(ratio))progress.value=ratio;
 else progress.removeAttribute('value');
 $('#ai-detail').textContent=(preparing.queued?'準備後に実行　':'')+progressText(preparing);
}
async function modelPicker(resume,message=''){
 if(preparing){
  if(resume&&!useGPT){
   queueLocal(resume);toast('準備でき次第、実行します。編集や画面移動で取り消せます。');
  }else toast('端末AIを準備中です。変更するには「中止」を押してください。');
  return;
 }
 const ticket=++modelDialog;
 const info=message?'<p class="message" role="alert">'+e(message)+'</p>':'';
 const current=activeModel;
 const state={current,stored:{},economy:!!navigator.connection?.saveData};
 let manual='';
 dialog('端末AI',info+'<div class="model-list" id="variants"></div><p id="model-info"></p>'+
  '<p class="model-note">回答と資料は端末内で処理します。準備中も入力できます。</p>'+
  '<label class="short-option"><input type="checkbox" id="brief-mode"> 追質問のみで進める（講評は最後に）</label>'+
  '<div class="model-options">'+(current?btn('unload-ai','メモリ解放','light'):'')+btn('load-ai','準備する','cta','id="load-ai"')+'</div>'+
  '<button class="hint" id="clear-local" hidden>追加保存したCPUモデルと実行ファイルを削除</button>');
 const list=$('#variants'),start=$('#load-ai'),clear=$('#clear-local');
 const brief=$('#brief-mode');let changed=false;
 brief.onchange=()=>{changed=true;save('shortInterview',brief.checked)};
 const selected=()=>list.querySelector(':checked').value;
 function update(){
  const id=selected(),m=modelCatalog[id];
  if(!changed)brief.checked=shortMode(id);
  const note=m.vram?'4ビット量子化。GPUメモリの目安は '+m.vram+'。':
   id==='native'?'導入済みのブラウザAIを使用します。':
   (id==='lite'?'軽量版 · 4ビット。通信量を抑える分、精度は下がります。':'標準版 · 4ビット量子化。')+
   'CPUでの生成には時間がかかります。初回は実行ファイルも取得します。';
  $('#model-info').textContent=note;
  start.textContent=current===id||id==='native'?'使う':state.stored[id]&&state.stored[id]<m.bytes?'続きから取得':'準備する';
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
 list.onchange=()=>{manual=selected();update()};
 start.onclick=()=>{
  if(busy||ticket!==modelDialog)return;
  const id=selected();modal.close();
  prepareLocal(id,resume);
 };
 clear.onclick=async()=>{
  if(!confirm('追加保存したCPUモデルと実行ファイルを削除しますか？ 資料や回答は残ります。'))return;
  start.disabled=true;clear.disabled=true;
  try{
   await caches.delete(localCacheName);
   state.stored={};clear.hidden=true;render();toast('追加保存したファイルを削除しました。');
  }catch{toast('削除できませんでした。')}
  finally{start.disabled=false;clear.disabled=false}
 };
 render();
 const [gpu,native,snapshot]=await Promise.all([
  withinProbe(()=>navigator.gpu?.requestAdapter({powerPreference:'high-performance'}).then(Boolean)),
  nativeReady(),
  withinProbe(async()=>{
   if(!await caches.has(localCacheName))return;
   const cache=await caches.open(localCacheName);
   const [lite,cpu]=await Promise.all(['lite','cpu'].map(id=>weightStore(modelCatalog[id],cache).saved()));
   return {lite,cpu};
  })
 ]);
 if(!modal.open||ticket!==modelDialog||!list.isConnected)return;
 state.gpu=gpu;state.native=native;
 if(snapshot){state.stored=snapshot;clear.hidden=false}
 render();
}
