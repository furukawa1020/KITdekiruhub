import assert from 'node:assert/strict';
import test from 'node:test';
import {readdirSync} from 'node:fs';
import {readRows,train,evaluate} from './train.mjs';

const folder=new URL('.',import.meta.url);
const paths=readdirSync(folder).filter(f=>f.endsWith('.tsv')).sort().map(f=>new URL(f,folder));
const rows=readRows(paths),model=train(rows);
test('論点別の質問と助言を学習例・評価例から分離する',()=>{
 assert.ok(rows.length>=15);
 for(const row of rows){
  assert.equal(row.questions.length,3);
  assert.equal(row.train.length,4);
  assert.ok(row.outline.includes('→')&&row.advice.length>12);
  assert.ok(!JSON.stringify(model).includes(row.check));
 }
});
test('手作りの確認用回答で取り違えを点検する（実利用の精度保証ではない）',()=>{
 const report=evaluate(rows,model);
 assert.deepEqual(report.wrong,[]);
});
