import { installWorker } from './worker-api.js';

const ROOT = 'https://ctfkit.invalid/runtime/';

self.onmessage = ({data}) => installWorker(initialize(data));

async function initialize({assets, kind}) {
  const read = (name) => Uint8Array.from(atob(assets[name]), (char) => char.charCodeAt(0));
  const localAssets = new Map([
    [ROOT + 'pyodide.asm.wasm', ['pyodide.asm.wasm', 'application/wasm']],
    [ROOT + 'python_stdlib.zip', ['python_stdlib.zip', 'application/zip']],
  ]);
  self.fetch = async (input) => {
    const asset = localAssets.get(typeof input === 'string' ? input : input.url || input.href);
    if (!asset) throw new Error('单文件运行环境未包含此资源');
    return new Response(read(asset[0]), {headers: {'Content-Type': asset[1]}});
  };

  const moduleURL = URL.createObjectURL(new Blob([read('pyodide.asm.mjs')], {type: 'text/javascript'}));
  let createPyodideModule;
  try {
    ({default: createPyodideModule} = await import(moduleURL));
  } finally {
    URL.revokeObjectURL(moduleURL);
  }
  const lockFileContents = JSON.parse(new TextDecoder().decode(read('pyodide-lock.json')));
  const py = await self.loadPyodide({indexURL: ROOT, packageBaseUrl: ROOT, createPyodideModule, lockFileContents});
  const version = py.runPython('import sys; sys.version.split()[0]');
  py.unpackArchive(read('ctfkit.zip'), 'zip', {extractDir: '/home/pyodide/lib'});
  py.runPython('sys.path.insert(0, "/home/pyodide/lib")');
  if (kind === 'script') return {py, version};
  const registry = py.pyimport('ctfkit.registry');
  registry.all_tools();
  return {py, version, registry};
}
