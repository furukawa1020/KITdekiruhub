// 言語パックの導入が必要な場合には「内蔵AI」を勧めない。
function nativeOptions(){
 return {expectedInputs:[{type:'text',languages:['ja','en']}],
  expectedOutputs:[{type:'text',languages:['ja','en']}]};
}
function nativeReady(){
 return withinProbe(async()=>await globalThis.LanguageModel?.availability(nativeOptions())==='available');
}
function nativeBridge(){
 let active,session;
 return {
  terminate(){active?.abort();session?.destroy();session=null},
  async postMessage({model,request,schema}){
   const ctrl=active=new AbortController();
   const {signal}=ctrl;
   try{
    if(!await nativeReady())throw Error('native');
    if(signal.aborted)return;
    if(model){this.onmessage({data:{ready:true}});return}
    const initialPrompts=request.messages.filter(m=>m.role==='system');
    const messages=request.messages.filter(m=>m.role!=='system');
    session=await globalThis.LanguageModel.create({...nativeOptions(),initialPrompts,signal});
    if(signal.aborted)return;
    if(session.measureInputUsage&&await session.measureInputUsage(messages)>session.inputQuota-session.inputUsage)
     throw Error('context');
    const reply=await session.prompt(messages,{responseConstraint:schema,signal});
    if(!signal.aborted)this.onmessage({data:{reply}});
   }catch(err){
    const error=err.name==='QuotaExceededError'||err.message==='context'?'context':'native';
    if(!signal.aborted)this.onmessage({data:{error}});
   }finally{
    session?.destroy();session=null;
    if(active===ctrl)active=null;
   }
  }
 };
}
