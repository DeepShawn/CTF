// Run npm ci && npm run build in this directory only when updating CodeMirror.
import { build } from 'esbuild';
import { readFile, writeFile } from 'node:fs/promises';

const target = '../../apps/web/vendor/';
const {metafile} = await build({
  stdin: { resolveDir: process.cwd(), contents: `
    export { basicSetup } from 'codemirror';
    export { python } from '@codemirror/lang-python';
    export { indentUnit, syntaxHighlighting, HighlightStyle } from '@codemirror/language';
    export { tags } from '@lezer/highlight';
    export { EditorView, keymap, Decoration } from '@codemirror/view';
    export { EditorState, Prec, StateField, StateEffect } from '@codemirror/state';
    export { indentWithTab, undo, redo } from '@codemirror/commands';
    export { openSearchPanel } from '@codemirror/search';
  ` },
  supported: {'template-literal': false},
  bundle: true, minify: true, format: 'esm', metafile: true, outfile: target+'codemirror.js',
});
const packages = new Set();
for (const path of Object.keys(metafile.inputs)) {
  const name = path.match(/^node_modules\/((?:@[^/]+\/)?[^/]+)\//)?.[1];
  if (name) packages.add(name);
}
const licenses = [];
for (const name of [...packages].sort()) {
  const base = 'node_modules/'+name+'/';
  const { version } = JSON.parse(await readFile(base+'package.json','utf8'));
  const license = await readFile(base+'LICENSE','utf8');
  licenses.push(name+' '+version+'\n'+license.trim());
}
await writeFile(target+'CodeMirror-LICENSES.txt', licenses.join('\n\n')+'\n');
