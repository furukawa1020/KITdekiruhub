// この設定で記録するのはCPUモデル名だけ。起動予約には回答も資料も含めない。
const warmPreference='KITdekiruhub.local-warm.v1';
function warmId(){
 try{
  const id=localStorage.getItem(warmPreference);
  return ['lite','cpu'].includes(id)?id:'';
 }catch{return ''}
}
function setWarm(id){
 try{
  if(['lite','cpu'].includes(id))localStorage.setItem(warmPreference,id);
  else localStorage.removeItem(warmPreference);
  return true;
 }catch{return false}
}
function scheduleWarm(){
 if(ghGPT||useGPT||account||location.hash.startsWith('#connect=')||document.hidden||modelDialog||view!=='practice')return;
 const id=warmId();
 if(!id)return;
 const start=async()=>{
  const ok=()=>warmId()===id&&!modelDialog&&!activeModel&&!preparing&&!busy&&!useGPT&&
   !account&&!document.hidden&&!modal.open&&view==='practice';
  if(!ok())return;
  try{
   if(!await caches.has(localCacheName))return;
   const cache=await caches.open(localCacheName),spec=modelCatalog[id];
   if(await weightStore(spec,cache).saved()===spec.bytes&&ok())await prepareLocal(id,null,true);
  }catch{} // ストレージを拒否したブラウザでも手動選択は可能
 };
 requestAnimationFrame(()=>{
  if(globalThis.requestIdleCallback)requestIdleCallback(start,{timeout:1600});
  else setTimeout(start,250);
 });
}
