import type { Estimate, Placed } from './export';

const percent = new Intl.NumberFormat('en-GB', {style: 'percent', minimumFractionDigits: 1});
export const share = (v: number) => percent.format(v);
export const points = (v: number) => `${(v * 100).toFixed(1)} pp`;
export const date = (iso: string) => new Date(iso).toLocaleDateString('en-GB', {dateStyle: 'long', timeZone: 'UTC'});

// Only the index zooms in. Groups and clubs on a profile share one scale.
export function rangeScale(scale: 'index' | 'shared' | 'own', rows: {estimate: Estimate}[]) {
  const centre = scale === 'own' ? 0 : 50;
  const span = scale === 'index'
    ? Math.max(20, ...rows.map(({estimate: {low, high}}) =>
        10 * Math.ceil(Math.max(50 - low * 100, high * 100 - 50) / 10)))
    : scale === 'own' ? 100 : 50;
  const ticks = [-1, -.5, 0, .5, 1].map(step => `${centre + step * span}${scale === 'own' ? ' pp' : '%'}`);
  const x = (value: number) => `${(50 + 50 * (value * 100 - centre) / span).toFixed(4)}%`;
  return {ticks, x};
}

export function position({best, worst, of}: Placed['rank']) {
  const ordinal = (n: number) => n + (['', 'st', 'nd', 'rd'][n] || 'th');
  const range = best === worst ? ordinal(best) : `${ordinal(best)} to ${ordinal(worst)}`;
  return `${range} of ${of}`;
}
