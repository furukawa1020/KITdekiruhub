import test from 'node:test';
import assert from 'node:assert/strict';
import {features,train,parseRows,evaluate,scoreText} from './train.mjs';
const first='measure	測定	心拍変動を記録／安静時の心拍／発表中の心拍数／運動前の心拍	心拍を測ります	どう測る？	いつ測る？	何と比べる？	時点をそろえる	条件と時点';
const other='data	分割	訓練用に分割／データ分割／被験者で分割／分割の境界	分割で防ぎます	どう分ける？	何人で分ける？	誰を残す？	単位をそろえる	単位と理由';
const rows=parseRows(first+'\n'+other,'test');
test('表記ゆれ、反復、英単語と日本語を同じ抽出器で扱う',()=>{
 assert.deepEqual(features('ＡＵＲＯＣ'),features('auroc, AUROC'));
 assert.ok(features('安静時の心拍変動').has('心拍'));
 assert.ok(features('precision recall').has('recall'));
 assert.deepEqual(features('？はい。'),new Set());
});
test('評価文や同じ設問の混入を検出する',()=>{
 assert.throws(()=>parseRows(first.replace('どう測る？','いつ測る？'),'test'));
 assert.throws(()=>parseRows(first.replace('安静時の心拍／',''),'test'));
 assert.throws(()=>train([...rows,rows[0]]));
 assert.throws(()=>train([{...rows[0],check:rows[1].train[0]},rows[1]]));
});
test('学習結果を再現でき、量子化後の特徴数が上限に収まる',()=>{
 const model=train(rows,12);
 assert.deepEqual(model,train(rows,12));
 assert.ok(Object.keys(model.index).length<=24);
 for(const list of Object.values(model.index)){
  for(let i=1;i<list.length;i+=2)assert.ok(list[i]>0&&list[i]<=255&&Number.isInteger(list[i]));
 }
 assert.equal(evaluate(rows,model).correct,2);
 assert.deepEqual(scoreText(model,'心拍'),scoreText(model,'心拍、心拍'));
 assert.deepEqual(scoreText(model,'constructor'),new Float64Array(2));
});
