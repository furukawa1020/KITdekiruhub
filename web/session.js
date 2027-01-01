const localErrors={
 checksum:'モデルの内容を確認できません。再試行すると不足分だけを取り直します。',
 native:'内蔵AIを使えません。別のモデルを選んでください。',
 memory:'メモリが足りません。小さいモデルを選んでください。',
 space:'保存領域が足りません。空きを増やすか、小さいモデルを選んでください。',
 gpu:'このブラウザでWebGPUを使えません。CPU版を選べます。',
 download:'モデルを読み込めませんでした。通信や空き容量を確認するか、別のモデルを選んでください。',
 infer:'端末AIの処理が止まりました。再試行するか、小さいモデルを選んでください。',
 context:'回答がモデルの上限を超えました。少し短くしてください。',
 shape:'端末AIの回答を読み取れませんでした。もう一度お試しください。',
 duplicate:'直前と同じ設問でした。もう一度お試しください。',
 cancelled:'中止しました。',timeout:'端末AIの処理がタイムアウトしました。小さいモデルをお試しください。'
};

let aiWorker=null,activeModel='',pendingAI=null,modelDialog=0,preparing=null;
function releaseAI(){
 const current=aiWorker;
 preparing?.queued?.dispose();
 aiWorker=null;activeModel='';preparing=null;
 if(pendingAI)pendingAI.reject(Error('cancelled'));
 current?.terminate();
 paintPreparation();
}
function exchangeAI(payload,report){
 const worker=aiWorker,started=performance.now(),id=payload.model||activeModel;
 if(!worker||pendingAI)return Promise.reject(Error('infer'));
 return new Promise((resolve,reject)=>{
  let timer;
  const live=()=>pendingAI?.reject===cancel;
  const finish=(reason,value)=>{
   if(!live())return;
   clearTimeout(timer);pendingAI=null;
   worker.onmessage=worker.onerror=null;
   if(reason)reject(reason);
   else{
    if(id)sessionTime[payload.model?'launch':'reply']={id,ms:performance.now()-started};
    resolve(value);
   }
  };
  const cancel=err=>finish(err);
  pendingAI={reject:cancel};
  const reset=()=>{
   clearTimeout(timer);
   timer=setTimeout(()=>{if(live()){cancel(Error('timeout'))}},payload.model?120000:300000);
  };
  reset();
  worker.onmessage=({data})=>{
   if(!live())return;
   if(data.error)return cancel(Error(data.error));
   if(data.progress){reset();report?.(data.progress);return}
   finish(null,data);
  };
  worker.onerror=()=>{if(live())cancel(Error(payload.model?'download':'infer'))};
  try{worker.postMessage(payload)}catch{cancel(Error('infer'))}
 });
}
function selectLocal(){
 const previous=useGPT;
 useGPT=false;save('engine','device');lastError='';
 if(previous&&view==='practice')practice();
}
// 回答を編集したり、画面やプロフィールを切り替えたりした場合は送信予約を取り消す。
function queuedAction(resume){
 if(!resume)return;
 const field=$('#answer'),value=field?.value,screen=main.firstElementChild,row=active,owner=prefix;
 let changed=false;
 const edited=()=>{
  changed=true;
  if(preparing?.queued?.run===run)cancelReservation(true);
 };
 field?.addEventListener('input',edited,{once:true});
 function run(){
   if(busy||modal.open||useGPT||changed||row!==active||prefix!==owner||screen!==main.firstElementChild||
     field!==$('#answer')||value!==field?.value)return false;
   resume();return true;
 }
 return {run,dispose(){field?.removeEventListener('input',edited)}};
}
function queueLocal(resume){
 preparing.queued?.dispose();
 preparing.queued=queuedAction(resume);
 paintPreparation();
}
async function prepareLocal(id,resume,cacheOnly=false,audit=false){
 if(busy)return;
 if(preparing?.id===id){if(resume)queueLocal(resume);return}
 if(activeModel===id&&!audit){selectLocal();if(resume)resume();return}
 releaseAI();if(!cacheOnly)selectLocal();
 const job=preparing={id,cacheOnly,queued:queuedAction(resume),progress:{stage:'runtime'}};
 paintPreparation();
 try{
  aiWorker=id==='native'?nativeBridge():localWorker();
  const result=await exchangeAI({model:id,spec:{...modelCatalog[id],cacheOnly,audit,economy:!!navigator.connection?.saveData},cacheName:localCacheName},p=>{
   if(preparing!==job)return;
   job.progress=p;paintPreparation();
  });
  if(job!==preparing)return;
  if(!result.ready)throw Error('download');
  activeModel=id;preparing=null;
  paintPreparation();
  if(result.temporary)toast('端末AIの準備完了。空き容量不足などのため一時利用です。');
  if(!job.queued?.run()&&!result.temporary&&!cacheOnly)toast(modelName(id)+' の準備ができました。');
 }catch(err){
  if(preparing!==job)return;
  releaseAI();
  if(cacheOnly&&!job.queued)return;
  paintPreparation(localErrors[err.message]||localErrors.download);
 }finally{job.queued?.dispose()}
}
const stopAIButton=()=>btn('ai-stop','中止','hint','id="local-stop" type="button"');
let aiClock;
function stopClock(){clearInterval(aiClock);aiClock=undefined}
function workingAI(label,controller){
 if(showReplyWait(label,controller))return;
 stopClock();
 const box=$('#new-status');
 if(!box)return;
 box.innerHTML='<span>'+e(label)+'</span>'+stopAIButton();
 const status=box.firstElementChild,started=Date.now();
 if(!status)return;
 aiClock=setInterval(()=>{
  if(!status.isConnected||!busy){stopClock();return}
  const elapsed=Math.floor((Date.now()-started)/1000);
  if(elapsed>=2)status.textContent=label+' '+elapsed+'秒'
 },1000);
}

