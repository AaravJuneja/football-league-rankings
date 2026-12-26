import {test, expect} from 'bun:test';
import {rangeScale} from './src/format.ts';

test('the index includes both ends of every interval and centres on an even contest', () => {
  const rows = [{estimate: {low: .19, value: .48, high: .54}}, {estimate: {low:.52, value:.6, high:.74}}];
  const {ticks, x} = rangeScale('index', rows);
  expect(ticks).toEqual(['10%', '30%', '50%', '70%', '90%']);
  expect(parseFloat(x(.5))).toBe(50);
  expect(parseFloat(x(.19))).toBe(11.25);
  expect(parseFloat(x(.74))).toBe(80);
});

test('a narrow interval uses the same positions for clubs and groups, even when the index zooms in', () => {
  const rows = [{estimate: {low:.55, value:.6, high:.62}}];
  expect(parseFloat(rangeScale('index', rows).x(.6))).toBe(75);
  expect(parseFloat(rangeScale('shared', rows).x(.6))).toBe(60);
});

test('domestic charts show signed percentage points around the local median', () => {
  const {ticks, x} = rangeScale('own', [{estimate:{low:-.2, value:0, high:.2}}]);
  expect(ticks).toEqual(['-100 pp', '-50 pp', '0 pp', '50 pp', '100 pp']);
  expect([-1, -.2, 0, .2, 1].map(v => parseFloat(x(v)))).toEqual([0,40,50,60,100]);
});
