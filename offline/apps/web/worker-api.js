export function installWorker(start) {
  start.catch(() => {});
  self.onmessage = async ({data: {id, type, tool, params}}) => {
    try {
      const {py, version, registry, workspace} = await start;
      let result;
      switch (type) {
        case 'ping': result = {ok: true, version, live: workspace?.live}; break;
        case 'input': workspace.reply(id, params.value); return;
        case 'workspace': result = await workspace.execute(id, params); break;
        case 'run': result = JSON.parse(registry.run_json(tool, JSON.stringify(params))); break;
        case 'trace': result = JSON.parse(registry.trace_json(tool, JSON.stringify(params))); break;
        case 'source': result = {ok: true, source: registry.source(tool)}; break;
        case 'script': {
          if (registry) throw new Error('请在独立脚本环境中运行');
          result = await runScript(py, params.text);
          break;
        }
        default: result = {ok: false, error: '未知请求'};
      }
      self.postMessage({id, ...result});
    } catch (error) {
      self.postMessage({id, ok: false, error: String(error.message || error)});
    }
  };
}

async function runScript(py, code) {
  const MAX_OUTPUT = 40000;
  let output = '';
  let clipped = false;
  const record = (line) => {
    const remaining = MAX_OUTPUT - output.length;
    if (line.length + 1 > remaining) clipped = true;
    if (remaining > 0) output += (line + '\n').slice(0, remaining);
  };
  py.setStdout({batched: record});
  py.setStderr({batched: record});
  try {
    const last = await py.runPythonAsync(code);
    if (last !== undefined) record(String(last));
    last?.destroy?.();
    return {ok: true, output: output + (clipped ? '\n… 输出已截断' : '')};
  } catch (error) {
    return {ok: false, output, error: String(error.message || error).slice(0, MAX_OUTPUT)};
  }
}
