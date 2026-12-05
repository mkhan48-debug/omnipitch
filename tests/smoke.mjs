import { readFile } from 'node:fs/promises';
import { resolve } from 'node:path';

const root = resolve(import.meta.dirname, '..');
const [html, css, js] = await Promise.all([
  readFile(resolve(root, 'dist/index.html'), 'utf8'),
  readFile(resolve(root, 'dist/styles.css'), 'utf8'),
  readFile(resolve(root, 'dist/app.js'), 'utf8')
]);

const checks = [
  ['OmniPitch title', html.includes('<title>OmniPitch')],
  ['interactive pitch canvas', html.includes('id="pitchCanvas"')],
  ['import workflow', html.includes('id="importModal"') && js.includes('validateDraft')],
  ['no null-to-zero validation', js.includes("const present=value=>value!==''&&value!==null&&value!==undefined")],
  ['club library route', html.includes('data-route="teams"') && js.includes("name:'Arsenal'")],
  ['requested European clubs', ['FC Barcelona','Real Madrid CF','Paris Saint-Germain','FC Bayern München','Juventus','Inter Milan'].every(name => js.includes(name))],
  ['all 20 Premier League presets', (js.match(/league:'Premier League'/g) || []).length === 20],
  ['responsive styles', css.includes('@media (max-width: 680px)')],
  ['reduced motion', css.includes('prefers-reduced-motion')]
];

const ids = [...html.matchAll(/\sid="([^"]+)"/g)].map(match => match[1]);
checks.push(['unique HTML IDs', new Set(ids).size === ids.length]);

const failed = checks.filter(([, pass]) => !pass);
for (const [name, pass] of checks) console.log(`${pass ? 'PASS' : 'FAIL'}  ${name}`);
if (failed.length) process.exitCode = 1;
else console.log(`\n${checks.length} smoke checks passed.`);
