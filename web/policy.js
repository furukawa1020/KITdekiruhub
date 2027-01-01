// 初回取得は0.8B以下。大きいモデルは利用者が選択する。
const localCacheName='KITdekiruhub-inference-v1';
const modelCatalog={
 native:{name:'ブラウザ内蔵AI',size:'追加取得なし'},
 lite:{name:'Qwen3 0.6B',bytes:382156480,rev:'50968a4468ef4233ed78cd7c3de230dd1d61a56b',
  path:'Qwen3-0.6B-GGUF',file:'Qwen3-0.6B-Q4_0.gguf'},
 cpu:{name:'Qwen3.5 0.8B · CPU',bytes:532517120,rev:'6ab461498e2023f6e3c1baea90a8f0fe38ab64d0',
  path:'Qwen3.5-0.8B-GGUF',file:'Qwen3.5-0.8B-Q4_K_M.gguf'},
 '0.8B':{name:'Qwen3.5 0.8B',size:'460 MB',vram:'1.7〜1.9 GB'},
 '2B':{name:'Qwen3.5 2B',size:'1.1 GB',vram:'2.3〜2.6 GB'},
 '4B':{name:'Qwen3.5 4B',size:'2.4 GB',vram:'3.9〜4.7 GB'},
 '9B':{name:'Qwen3.5 9B',size:'5.1 GB',vram:'6.5〜7.6 GB'}
};
const modelName=id=>modelCatalog[id].name;
function withinProbe(check,ms=900){
 let timer;
 return Promise.race([Promise.resolve().then(check).catch(()=>false),
  new Promise(resolve=>{timer=setTimeout(()=>resolve(false),ms)})
 ]).finally(()=>clearTimeout(timer));
}
function localCandidates({current,native,gpu,stored={},economy=false}){
 const ids=['lite','cpu'];
 if(native)ids.unshift('native');
 if(gpu)ids.push('0.8B','2B','4B','9B');
 if(current&&Object.hasOwn(modelCatalog,current)&&!ids.includes(current))ids.push(current);
 const complete=id=>stored[id]===modelCatalog[id].bytes;
 const first=current|| (native?'native':complete('cpu')&&!economy?'cpu':
  complete('lite')?'lite':complete('cpu')?'cpu':gpu&&!economy?'0.8B':'lite');
 return {ids,first};
}
