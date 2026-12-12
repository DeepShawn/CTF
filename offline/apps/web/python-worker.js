// Each new script gets a fresh worker. Only the interactive console reuses it.
const MAX_OUTPUT = 96_000;
const MAX_BYTES = 16 * 1024 * 1024;

function readResults(fs, initial) {
  const files = [];
  let skipped = 0, total = 0;
  for (const name of fs.readdir('/work')) {
    const path = '/work/' + name;
    const stat = fs.lstat(path);
    if (!fs.isFile(stat.mode)) continue;
    if (stat.size + total > MAX_BYTES || files.length >= 100) {
      skipped++;
      continue;
    }
    const bytes = fs.readFile(path);
    const original = initial.get(name);
    if (original?.length === bytes.length && original.every((v, i) => bytes[i] === v)) continue;
    total += bytes.length;
    files.push({name, bytes});
  }
  return {files, skipped};
}

function streamOutput(py, id) {
  let remaining = MAX_OUTPUT, ended = false, pending = '', channel;
  let last = -Infinity;
  const send = () => {
    if (pending) self.postMessage({id, event: channel, text: pending});
    pending = '';
    last = performance.now();
  };
  function write(type, text) {
    if (ended || !text) return;
    if (channel !== type && pending) send();
    channel = type;
    pending += text.slice(0, remaining);
    remaining -= text.length;
    if (remaining < 0) {
      ended = true;
      pending += '\n… 终端只显示前 96,000 个字符。较长结果请写入文件。\n';
    }
    if (performance.now() - last > 40 || ended) send();
  }
  function writer(type) {
    const decoder = new TextDecoder();
    return {write(bytes) {
      if (!ended) write(type, decoder.decode(bytes, {stream: true}));
      return bytes.length;
    }};
  }
  py.setStdout(writer('stdout'));
  py.setStderr(writer('stderr'));
  return send;
}

export async function createWorkspace(py, source) {
  const fs = py.FS;
  fs.mkdir('/work');
  fs.chdir('/work');
  const globals = py.runPython('dict(__name__="ctfkit_session")');
  py.runPython(source, {globals});
  const live = await py.runPythonAsync('from pyodide.ffi import can_run_sync; can_run_sync()');
  const initial = new Map();
  let answer;
  return {
    live,
    reply(id, value) {
      if (answer?.id !== id) return;
      answer.resolve(value ?? undefined);
      answer = null;
    },
    async execute(id, params) {
      for (const {name, bytes} of params.files || []) {
        if (!name || name === '.' || name === '..' || /[\/\\\0]/.test(name)) throw Error('文件名不合法');
        fs.writeFile('/work/' + name, bytes);
        initial.set(name, bytes);
      }
      const flush = streamOutput(py, id);
      const ask = () => new Promise(resolve => {
        flush();
        answer = {id, resolve};
        self.postMessage({id, event: 'input'});
      });
      const {code, name, mode, stdin, args} = params;
      const wheels = (params.files || []).map(f => f.name).filter(path => path.endsWith('-none-any.whl'));
      globals.set('payload', JSON.stringify({code, name, mode, stdin, args, wheels}));
      globals.set('ask', live && params.live ? ask : undefined);
      try {
        const text = await py.runPythonAsync('await session.execute(payload, ask)', {globals});
        return {...JSON.parse(text), ...readResults(fs, initial)};
      } finally {
        flush();
        answer = null;
      }
    },
  };
}
