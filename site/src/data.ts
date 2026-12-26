import type { Export } from './export';

declare const __WHOLE_TABLE__: Export;
export const data = __WHOLE_TABLE__;
export const isExample = data.kind === 'example';
export const isFindings = data.kind === 'findings';
