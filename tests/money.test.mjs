import test from 'node:test';
import assert from 'node:assert/strict';
import {quote,currencyFor} from '../web/money-model.mjs';
const days={'2026-11-10':{EUR:1,CAD:1.5,GBP:.75},'2026-12-11':{EUR:1,CAD:1.6,GBP:.88}};
test('the same dated EUR base is used for both sides, without intermediate rounding',()=>{
  const result=quote(days,'CAD','GBP',1000,5,30);
  assert.equal(result.total,550);
  assert.equal(result.daily,110);
  assert.ok(Math.abs(result.change-10)<1e-7);
  assert.equal(quote(days,'GBP','CAD',550,1,30).total,1000);
  assert.equal(quote(days,'CAD','CAD',99,1,30).total,99);
});
test('reject missing or invalid budget inputs and unsupported codes',()=>{
  assert.equal(quote(days,'CAD','XYZ',100,5,30),null);
  assert.equal(quote(days,'CAD','GBP',NaN,5,30),null);
  assert.equal(quote(days,'CAD','GBP',100,0,30),null);
  assert.equal(currencyFor('PT-20'),'EUR');
  assert.equal(currencyFor('GB'),'GBP');
  assert.equal(currencyFor('NO'),'NOK');
  assert.equal(currencyFor('ZZ'),undefined);
});
