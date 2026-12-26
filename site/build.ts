import { readFileSync, readdirSync, rmSync } from 'node:fs';
import { load } from './src/export.ts';
import { example } from './example.ts';
import { covers } from './src/posters.ts';

const [kind, file, ...extra] = process.argv.slice(2);
if (kind === 'release' || kind === 'findings') rmSync('dist', {force: true, recursive: true});
if (extra.length || !(((kind === 'release' || kind === 'findings') && file) || (kind === 'example' && !file))) {
  throw new Error('Use bun run build, bun run release <export.json> or bun run findings <findings.json>');
}
const input = file ? JSON.parse(readFileSync(file, 'utf8')) : example();
const data = load(input, kind);

process.env.ASTRO_TELEMETRY_DISABLED = '1';
const { build } = await import('astro');
try {
  // Pass the validated snapshot to the templates once. Never copy the export to dist.
  await build({vite: {define: {__WHOLE_TABLE__: JSON.stringify(data)}}});
  const required = new Set(['_headers', 'index.html', 'method/index.html', 'data/index.html', '404.html',
    'checks/index.html', 'posters/index.html',
    ...covers.flatMap(c => [`posters/${c}/index.html`, `art/${c}.css`, `art/${c}-print.webp`]),
    ...(kind === 'findings' ? data.divisions.flatMap(d => [`art/scarf-${d.id}.webp`, `art/logo-${d.id}.svg`]) : []),
    'art/leather.webp', 'art/dust.webp', 'art/motion.css', 'fonts/barlowcondensed0.ttf', 'fonts/barlowcondensed.txt',
    'fonts/dmsans0.ttf', 'fonts/dmsans1.ttf', 'fonts/dmsans.txt',
    ...data.divisions.map(d => `leagues/${d.id}/index.html`)]);
  for (const path of readdirSync('dist', {recursive: true, encoding: 'utf8'})) {
    if (/^(?:_astro|fonts|data|method|checks|art|(?:posters|leagues)(?:\/[\w-]+)?)$/.test(path)) continue;
    if (!required.delete(path) && !/^_astro\/[\w.-]+\.[\w-]+\.(woff2|css)$/.test(path) && !/^(?:fonts\/[\w-]+\.txt|art\/(?:scarf-[\w-]+|knit\d)\.webp|art\/logo-[\w-]+\.svg)$/.test(path)) {
      throw new Error(`Unexpected public file: ${path}`);
    }
    if (path.endsWith('.html') && /<script\b|<style\b|\sstyle=/i.test(readFileSync(`dist/${path}`, 'utf8'))) {
      throw new Error(`Script or inline style in ${path}`);
    }
  }
  if (required.size) throw new Error(`Missing files: ${[...required].join(', ')}`);
} catch (error) {
  rmSync('dist', {force: true, recursive: true});
  throw error;
}
