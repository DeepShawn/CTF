import { createWorkspace } from './python-worker.js';
import { installWorker } from './worker-api.js';

const PYODIDE = 'https://cdn.jsdelivr.net/pyodide/v314.0.8/full/';
const ready = (async () => {
  const { loadPyodide } = await import(PYODIDE + 'pyodide.mjs');
  const script = self.name === 'script';
  const workspace = self.name === 'workspace';
  const py = await loadPyodide({indexURL: PYODIDE, ...(script || workspace ? {jsglobals: Object.create(null)} : {})});
  const version = py.runPython('import sys; sys.version.split()[0]');
  if (script) return {py, version};
  const res = await fetch(new URL('py/ctfkit.zip', self.location.href));
  if (!res.ok) throw new Error('下载 ctfkit 失败，HTTP ' + res.status);
  py.unpackArchive(await res.arrayBuffer(), 'zip', { extractDir: '/home/pyodide/lib' });
  py.runPython('sys.path.insert(0, "/home/pyodide/lib")');
  if (workspace) {
    const session = await fetch(new URL('python-session.py', self.location.href));
    if (!session.ok) throw Error('无法载入 Python 工作台');
    return {py, version, workspace: await createWorkspace(py, await session.text())};
  }
  const registry = py.pyimport('ctfkit.registry');
  registry.all_tools();
  return {py, version, registry};
})();

installWorker(ready);
