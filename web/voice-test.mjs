import test from 'node:test';
import assert from 'node:assert/strict';
import {runInNewContext} from 'node:vm';
import {code} from './build.mjs';

function setup(options={}){
 const env={Blob};
 runInNewContext(code,env);
 let time=0,update;
 const log={phases:[],times:[],stops:0,dropped:[],clips:[]};
 const stream={getTracks:()=>[{stop(){log.stops++}}]};
 const rec={start(){this.state='recording'},stop(){this.state='inactive'}};
 const capture=env.voiceCapture({
  acquire:async()=>stream,makeRecorder:()=>rec,now:()=>time,tick:left=>log.times.push(env.voiceTimer(left)),
  change:phase=>log.phases.push(phase),makeURL:clip=>{log.clips.push(clip);return 'blob:test'},
  dropURL:u=>log.dropped.push(u),repeat:fn=>{update=fn},cancel:()=>{},...options
 });
 return {capture,log,stream,rec,advance(t){time+=t;update()}};
}
test('1分で録音を停止し、最後の断片を含めて再生してからURLを破棄する',async()=>{
 const {capture,rec,advance,log}=setup();
 await capture.start(true);
 advance(200);advance(59000);advance(800);
 assert.deepEqual(log.times,['1:00','1:00','0:01','0:00']);
 assert.equal(log.stops,1);assert.equal(log.phases.at(-1),'finishing');
 rec.ondataavailable({data:new Blob(['音声'])});rec.onstop();
 assert.equal(await log.clips[0].text(),'音声');assert.equal(log.phases.at(-1),'ready');
 capture.dispose();capture.dispose();assert.deepEqual(log.dropped,['blob:test']);
});
test('許可を待っている間に練習を閉じたら、後から取得したマイクも解放する',async()=>{
 let resolve;
 const {capture,log,stream}=setup({acquire:()=>new Promise(r=>resolve=r)});
 const wait=capture.start(true);capture.dispose();resolve(stream);await wait;
 assert.equal(log.stops,1);assert.deepEqual(log.phases,['requesting']);
});
test('許可を取り消して新しく開始したとき、古い要求が完了しても録音を奪わない',async()=>{
 const callbacks=[];
 const {capture,stream,log}=setup({acquire:()=>new Promise(r=>callbacks.push(r))});
 const first=capture.start(true);capture.finish();
 const next=capture.start(true);callbacks[0](stream);await first;
 assert.equal(log.phases.at(-1),'requesting');assert.equal(log.stops,1);
 callbacks[1](stream);await next;
 assert.equal(log.phases.at(-1),'recording');capture.dispose();assert.equal(log.stops,2);
});
test('録音中の画面遷移後は遅れて届いた音声を使わない',async()=>{
 const {capture,rec,log}=setup();await capture.start(true);
 capture.dispose();rec.ondataavailable({data:new Blob(['破棄'])});rec.onstop();
 assert.equal(log.clips.length,0);assert.equal(log.stops,1);
});
test('許可拒否後はマイクを開かずにタイマーを使える',async()=>{
 let accesses=0;
 const {capture,log,advance}=setup({acquire:async()=>{accesses++;throw Error('denied')}});
 await capture.start(true);await capture.start(false);advance(60200);
 assert.deepEqual(log.phases,['requesting','failed','timer','done']);
 assert.equal(accesses,1);assert.equal(log.times.at(-1),'0:00');
});
