import test from 'node:test';
import assert from 'node:assert/strict';
import {makeTimeline, getWords, wordGroups} from '../scripts/lib/reel_timing.js';

test('scene boundaries cover the audio without gaps', () => {
  const t = makeTimeline([{duration_sec:5},{duration_sec:7},{duration_sec:9},{duration_sec:5}], 24);
  assert.equal(t[0].start, 0);
  assert.equal(t.at(-1).end, 24);
  assert.ok(t[0].end <= 2.2);
  for (let i=1; i<t.length; i++) assert.equal(t[i].start, t[i-1].end);
});
test('word timings use speech boundaries or a bounded fallback', () => {
  const words = [{word:'Hello',start:0,end:0.4}];
  assert.deepEqual(getWords(words,'',1),words);
  const fallback = getWords(null,'Rush hour mein enquiry miss hui',3);
  assert.equal(fallback.length,6);
  assert.ok(Math.abs(fallback.at(-1).end-3)<0.001);
  assert.equal(wordGroups(fallback).length,2);
});
