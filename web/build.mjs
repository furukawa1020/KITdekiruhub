import {train,features,scoreText,readRows} from './train.mjs';
import {integrate} from "./integrate.mjs";
// node web/build.mjs upstream dist
// upstream は gh-pages のチェックアウト。元のHTMLと静的資材を残し、端末AIの範囲のみ更新する。
import {readFileSync,writeFileSync,cpSync} from 'node:fs';
import {resolve,basename,sep,join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {Script} from 'node:vm';

const rows=readRows(['core','plan','reason'].map(name=>new URL(name+'.tsv',import.meta.url)));
const inference=[features.toString(),scoreText.toString(),
 'const rapidModel='+JSON.stringify(train(rows))+';',
 'const rapidBank='+JSON.stringify(rows.map(({train,check,...item})=>item))+';'].join('\n');
const modules=['policy','hashes','weights','runtime','native','worker','session','warm','interview','compact','rehearsal','voice','practice','rapid','picker'];
export const code=inference+'\n'+modules.map(name=>readFileSync(new URL(name+'.js',import.meta.url),'utf8')).join('\n');
const from='// BEGIN inshi local inference';
const to='// END inshi local inference';
const css='<style id="ai-loading-style">\n'+
 '#ai-preparation:not(:empty){display:flex;align-items:center;gap:12px;max-width:960px;padding:10px 0 0;font-size:.82rem;color:var(--soft)}\n'+
 '#ai-preparation>div{flex:1}#ai-preparation button{white-space:nowrap;min-height:36px}\n'+
 '#ai-preparation progress{display:block;width:100%;height:4px;margin-top:6px;accent-color:var(--green)}\n'+
 '#inside #clear-local{font-size:.78rem;margin-top:18px;text-align:left}#clear-local[hidden]{display:none}\n'+
 '#inside .model-list label{gap:8px}#inside .model-list b{font-size:.93rem}#inside .model-list small{white-space:nowrap}\n'+
 '#inside .short-option{display:flex;align-items:center;gap:9px;margin-top:14px;font-size:.86rem;line-height:1.6}#inside .short-option input{accent-color:var(--green);width:17px;height:17px;margin:0;flex:none}\n'+
 '#ai-settings{margin-top:16px;border-top:1px solid var(--line);padding-top:13px}#ai-settings summary{font-size:.9rem;cursor:pointer;color:var(--soft)}#ai-settings [hidden]{display:none!important}\n'+
 '#inside #ai-settings .hint{display:block;padding:6px 0;white-space:normal;margin:6px 0}#inside #ai-settings p{font-size:.82rem;line-height:1.6;margin-top:10px}#transfer-warning:empty{display:none}\n'+
 '#inside #transfer-warning{font-size:.86rem;color:var(--green);margin-top:12px}#inside #model-info{font-size:.84rem;line-height:1.55}#inside .model-list b{overflow-wrap:anywhere}\n'+
 '@media(max-width:390px){#inside .model-list b,#inside .model-list small{font-size:.8rem}#inside .model-options{flex-wrap:wrap;gap:8px}#inside .model-list label{gap:6px}}\n'+
 '#ai-preparation .ai-controls{display:flex;flex:0 0 auto;gap:14px;flex-wrap:wrap}#ai-preparation .ai-controls button[hidden]{display:none}#ai-preparation .ai-controls button{font-size:.82rem;padding:0}#ai-preparation .ai-progress{min-width:0;line-height:1.6}\n'+
 '@media(max-width:640px){#ai-preparation:not(:empty){flex-wrap:wrap;gap:4px}#ai-preparation .ai-progress{flex-basis:100%}#ai-preparation .ai-controls{margin-left:auto;gap:20px}#ai-preparation .ai-controls button{min-height:40px}}\n'+
 '.interview #new-status .review-progress{display:block;color:var(--white);font-size:.94rem;line-height:1.65;text-align:left;white-space:pre-wrap;overflow-wrap:anywhere}.review-progress>span{display:block;padding:8px 0;border-top:1px solid var(--line)}.review-progress strong{color:var(--green);font-size:.78rem;margin-right:10px}\n'+
 '.rehearsal{font-size:.94rem;line-height:1.65;text-align:left;overflow-wrap:anywhere}.rehearsal summary{cursor:pointer;color:var(--soft);padding:10px 0}.rehearsal .entry{padding:16px 0;justify-content:flex-start;align-items:baseline}.rehearsal p{white-space:pre-wrap;margin:4px 0 16px}.rehearsal strong{font-size:.82rem;color:var(--green)}.rehearsal h3{margin:10px 0 14px}.interview .rehearsal{margin-bottom:10px}\n'+
 readFileSync(new URL('./practice.css',import.meta.url),'utf8')+
 '</style>';
const bar='<div class="wrap" id="ai-preparation" role="status" aria-live="polite"></div>';
export const digest=src=>createHash('sha256').update(src).digest('base64');
function single(html,needle){
 const idx=html.indexOf(needle);
 if(idx<0||idx!==html.lastIndexOf(needle))throw Error('置換位置を確認してください '+needle);
 return idx;
}
export function transform(html){
 const patch=html.includes(from);
 const a=single(html,patch?from:'function inferenceWorker(){');
 const b=single(html,patch?to:'function excerpt(v,n){');
 if(a>=b)throw Error('端末AIの境界が不正です');
 html=html.slice(0,a)+from+'\n'+code+to+(patch?html.slice(b+to.length):'\n\n'+html.slice(b));
 if(patch){
  const styles=single(html,'<style id="ai-loading-style">');
  html=html.slice(0,styles)+css+html.slice(html.indexOf('</style>',styles)+8);
  single(html,bar);
 }else{
  single(html,'</head>');single(html,'<main id="main"');
  html=html.replace('</head>',()=>css+'\n</head>').replace('<main id="main"',()=>bar+'\n<main id="main"');
 }
 html=integrate(html);
 const start=single(html,'<script>')+8;
 const end=single(html,'</script>');
 const src=html.slice(start,end);
 new Script(src);
 single(html,"'sha256-");
 return html.replace(/'sha256-[^']+'/,()=>"'sha256-"+digest(src)+"'");
}
export function build(input,output){
 if(input===output||output.startsWith(input+sep)||input.startsWith(output+sep))
  throw Error('入力と出力には別々のディレクトリを使ってください');
 const pages=['index.html','gpt/index.html'].map(page=>[page,transform(readFileSync(join(input,page),'utf8'))]);
 cpSync(input,output,{recursive:true,filter:path=>basename(path)!=='.git'});
 for(const [page,html] of pages)writeFileSync(join(output,page),html);
}
if(process.argv[1]===fileURLToPath(import.meta.url)){
 if(process.argv.length!==4)throw Error('node web/build.mjs upstream dist');
 build(resolve(process.argv[2]),resolve(process.argv[3]));
}
