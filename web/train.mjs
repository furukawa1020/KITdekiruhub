// node web/train.mjs web/plan.tsv web/core.tsv web/reason.tsv
// 公開時にだけ学習する。受験者の回答を学習や外部通信に使わない。
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {resolve} from 'node:path';

// ビルド時とブラウザで同一の特徴抽出・内積計算を使う。
export function features(text){
 const normalized=String(text).normalize('NFKC').toLowerCase();
 const out=new Set();
 for(const word of normalized.match(/[a-z0-9]+|[\p{Script=Han}ぁ-ゖァ-ヺー]+/gu)||[]){
  if(/^[a-z0-9]/.test(word)){if(word.length>=2)out.add(word);continue}
  const chars=Array.from(word);
  for(let i=0;i<chars.length;i++){
   for(let size=2;size<=3&&i+size<=chars.length;size++){
    const part=chars.slice(i,i+size).join('');
    if(!/^[ぁ-ゖ]+$/u.test(part))out.add(part);
   }
  }
 }
 return out;
}
export function scoreText(model,text){
 const scores=new Float64Array(model.count);
 for(const term of features(text)){
  const terms=model.index[term];
  // 日本語の専門語は複数の部分文字列が一致する。単一の特徴になる英単語も同程度に扱う。
  const factor=/^[a-z][a-z0-9]{2,}$/.test(term)?3:1;
  if(Array.isArray(terms))for(let i=0;i<terms.length;i+=2)scores[terms[i]]+=terms[i+1]*factor;
 }
 return scores;
}
export function parseRows(source,section){
 return source.trim().split(/\r?\n/).filter(Boolean).map(line=>{
  const [id,title,examples,check,q1,q2,q3,advice,outline,...more]=line.trim().split('\t');
  const train=examples?.split('／')||[];
  const questions=[q1,q2,q3];
  if(!id||!title||!check||!advice||!outline||more.length||train.length<4||
   new Set(train).size!==train.length||train.some(s=>!features(s).size)||train.includes(check)||
   questions.some(s=>!s?.endsWith('？')&&!s?.endsWith('?'))||new Set(questions).size!==3)
   throw Error('学習用の行を確認してください '+section+'/'+id);
  return {id,title,section,train,check,questions,advice,outline};
 });
}
export function train(rows,limit=48){
 const count=rows.length,keys=new Set(),questions=new Set(),examples=new Set();
 if(count<2)throw Error('分類数が足りません');
 const vocab=new Map(),samples=[];
 for(const [label,row] of rows.entries()){
  if(keys.has(row.id))throw Error('IDの重複 '+row.id);
  keys.add(row.id);
  for(const q of row.questions){
   if(questions.has(q))throw Error('設問の重複 '+q);
   questions.add(q);
  }
  for(const s of row.train){
   if(examples.has(s))throw Error('例文の重複 '+s);
   examples.add(s);
   const x=Array.from(features(s),term=>{
    if(!vocab.has(term))vocab.set(term,vocab.size);
    return vocab.get(term);
   });
   samples.push({x,label});
  }
 }
 if(rows.some(row=>examples.has(row.check)))throw Error('学習用と評価用の文が重複しています');
 // L2正則化つき多クラスロジスティック回帰。各入力の長さで正規化する。
 const weights=new Float64Array(vocab.size*count);
 const z=new Float64Array(count);
 for(let epoch=0;epoch<36;epoch++){
  const rate=1.5/(1+epoch*.075);
  for(let j=0;j<weights.length;j++)weights[j]*=1-.009*rate;
  for(const {x,label} of samples){
   const scale=1/Math.sqrt(x.length);
   z.fill(0);
   for(const f of x)for(let j=0;j<count;j++)z[j]+=weights[f*count+j]*scale;
   const max=Math.max(...z);
   let sum=0;
   for(let j=0;j<count;j++){z[j]=Math.exp(z[j]-max);sum+=z[j]}
   for(let j=0;j<count;j++)z[j]=((j===label?1:0)-z[j]/sum)*rate*scale;
   for(const f of x)for(let j=0;j<count;j++)weights[f*count+j]+=z[j];
  }
 }
 // 順位付けに使う正の重みだけを残し、全クラス共通の倍率で量子化。
 const words=Array.from(vocab.keys()),index=Object.create(null);
 const max=weights.reduce((m,v)=>Math.max(m,v),0);
 for(let j=0;j<count;j++){
  const ranked=words.map((term,f)=>({term,value:weights[f*count+j]}))
   .sort((a,b)=>b.value-a.value).slice(0,limit);
  for(const {term,value} of ranked){
   const q=Math.round(value*255/max);
   if(q>0)(index[term]??=[]).push(j,q);
  }
 }
 return {index,count};
}
export function evaluate(rows,model){
 const wrong=[];
 for(const [i,row] of rows.entries()){
  const scores=scoreText(model,row.check);
  const best=scores.indexOf(Math.max(...scores));
  if(!scores[i]||i!==best)wrong.push([row.id,rows[best].id]);
 }
 return {total:rows.length,correct:rows.length-wrong.length,wrong};
}
export function readRows(paths){
 return paths.flatMap(file=>parseRows(readFileSync(file,'utf8'),String(file).split('/').pop().split('.')[0]));
}
if(process.argv[1]===fileURLToPath(import.meta.url)){
 const rows=readRows(process.argv.slice(2).map(p=>resolve(p)));
 const model=train(rows);
 console.log({...evaluate(rows,model),bytes:Buffer.byteLength(JSON.stringify(model))});
}
