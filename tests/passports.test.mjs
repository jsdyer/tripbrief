import { challenge, matchingYears, compare } from '../web/passport-model.mjs';
import test from 'node:test';
import assert from 'node:assert/strict';
test('A new edition with equal counts, an unlisted destination and a different metric',()=>{
  const next={year:'2027',measure:'issued',rows:[['Example A',42],['Example B',42],['Example C',19]]};
  assert.equal(challenge(next,1,'Example B').correct,true);
  assert.equal(compare(next,'Example C').rank,3);
  assert.equal(compare(next,'Example D'),null);
  assert.deepEqual(matchingYears([next,{year:'2024',measure:'services'}],next),[next]);
});
