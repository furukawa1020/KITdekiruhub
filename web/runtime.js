// コードの検証は初回・キャッシュの両方で行う。モデルの重みとは別に管理する。
function inferenceAssets(cache,raw){
 const cdn='https://cdn.jsdelivr.net/npm/';
 const cpu=cdn+'@wllama/wllama@4.1.0/esm/index.js';
 const gpu=cdn+'@mlc-ai/web-llm@0.2.89/lib/index.js';
 const wasm=cdn+'@wllama/wllama@4.1.0/esm/wasm/wllama.wasm';
 const hashes=new Map([
  [cpu,'Gt9OdIzKT3fWa8iVFJXzPBLdUtdTPMf3qbHhxrJAG9xZPBfp5kLfRktln9MXCMwQ'],
  [gpu,'Ref84b4rj3w459Bs/OGwaU2/d/XWiolN9Bp7MM/4sEPtBCVvkEGEHGmJ5NbiNj/A'],
  [wasm,'fTPrE/yOX/LDzbbPAhl2pgdbnUrPuFEgZEmRPZy4MxPKCJjQ+m+0LGQr5KqXUe1z'],
  [cdn+'@wllama/wllama-compat@4.1.0/wasm/wllama.wasm','8QpGjv+t1/gqcx8M2pm2QIAgFgKrqqQsz0hGPy35Ej+xsA3XZ43ENPpHk0gaBxKP']
 ]);
 const inFlight=new Map();
 const get=(url,opt={})=>raw(url,{...opt,credentials:'omit',referrerPolicy:'no-referrer'});
 async function verified(url){
  const hash=hashes.get(url);
  async function check(response){
   if(!response?.ok)return null;
   const data=await response.arrayBuffer();
   const digest=new Uint8Array(await crypto.subtle.digest('SHA-384',data));
   if(btoa(String.fromCharCode(...digest))!==hash)return null;
   return new Blob([data],{type:url.endsWith('.wasm')?'application/wasm':'text/javascript'});
  }
  try{
   const cached=await cache?.match(url);
   if(cached){
    const blob=await check(cached);
    if(blob)return blob;
    await cache.delete(url);
   }
  }catch{}
  const blob=await check(await get(url,{integrity:'sha384-'+hash}));
  if(!blob)throw Error('download');
  try{await cache?.put(url,new Response(blob))}catch{}
  return blob;
 }
 async function fetchAsset(input,options){
  const url=typeof input==='string'?input:input.url||String(input);
  if(!hashes.has(url))return get(input,options);
  if(!inFlight.has(url))inFlight.set(url,verified(url).finally(()=>inFlight.delete(url)));
  return new Response(await inFlight.get(url));
 }
 async function library(url){
  const tmp=URL.createObjectURL(await (await fetchAsset(url)).blob());
  try{return await import(tmp)}finally{URL.revokeObjectURL(tmp)}
 }
 return {library,fetchAsset,cpu,gpu,wasm};
}
