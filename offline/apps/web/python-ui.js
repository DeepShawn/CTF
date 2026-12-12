import { esc } from './md.js';
import { Python } from './runtime.js';
import { saveStep } from './trace.js';
import { layout } from './python-layout.js';
import { download, mountProject, starters } from './python-project.js';

const hints = {
  SyntaxError: '检查提示行和上一行的冒号、引号与括号，标点请使用英文半角。',
  IndentationError: '检查代码块缩进。冒号后另起一行，向右缩进 4 个空格。',
  TabError: '同一段代码请统一使用空格缩进。',
  NameError: '使用变量前先给它赋值。检查拼写和大小写，字符串需要引号。',
  TypeError: '检查运算两边的类型。input() 返回文字，需要数值时可用 int() 转换。',
  ValueError: '检查输入内容和格式，例如 int("3.5") 不能直接转换为整数。',
  IndexError: '索引从 0 开始。先打印 len(序列) 核对范围。',
  KeyError: '检查字典中是否存在这个键，可以先打印字典的 keys()。',
  ZeroDivisionError: '除法或取余的右边为 0。先检查分母是怎样算出的。',
  FileNotFoundError: '请先导入文件，再重新运行脚本。检查名称、大小写和扩展名。',
  ModuleNotFoundError: '检查模块名。可把纯 Python 模块作为 .py 文件导入后重新运行。离线环境只包含部分标准库和内置工具库。',
  EOFError: '输入已经读完。展开「运行设置」，每个 input() 预填一行，再重新运行。',
  RecursionError: '函数嵌套太深，请检查递归的结束条件。',
  UnicodeDecodeError: '字节与文字编码不匹配，可以先以 rb 模式读取原始字节。',
};

function variables(rows = [], prev = null) {
  if (!rows.length) return '<p>还没有可显示的变量。运行 <code>x = 2 + 3</code> 后可在这里看到 x 的值。</p>';
  const previous = new Map(prev?.map(([key,, value]) => [key, value]));
  return '<dl class="py-values">' + rows.map(([key, type, value]) =>
    `<div${prev && previous.get(key) !== value ? ' class="py-changed"' : ''}><dt>${esc(key)} <small>${esc(type)}</small></dt><dd>${esc(value)}</dd></div>`
  ).join('') + '</dl>';
}

export function renderPython(root, scripts, draft) {
  root.innerHTML = layout(scripts);
  const $ = key => root.querySelector('#py-' + key);
  const status = $('session-status'), cmd = $('command'), output = $('output'), log = output.parentElement;
  const history = [];
  let index = 0, historyDraft = '', sequence = 0, python, timer, busy = false, waiting = null;
  let started, remaining, hasLive, recording = null, project, changed = false;
  const setStatus = (text, state = '') => { status.textContent = text; status.dataset.state = state; };
  const warn = (text = '') => { $('warn').hidden = !text; $('warn').textContent = text; };

  function panel(id) {
    root.querySelectorAll('[data-py-view]').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.pyView === id)));
    root.querySelectorAll('[data-py-pane]').forEach(el => el.hidden = el.dataset.pyPane !== id);
    if (id === 'terminal') log.scrollTop = log.scrollHeight;
    if (id === 'steps' && recording) frame(Number($('slider').value));
  }
  root.querySelectorAll('[data-py-view]').forEach(b => b.onclick = () => panel(b.dataset.pyView));

  function frame(i) {
    const {steps, lines, name, truncated} = recording;
    const step = steps[i];
    const code = lines[step.line - 1] || '';
    const event = {line: '即将执行', return: '离开当前作用域', exception: '发生异常'}[step.event];
    const title = '第 ' + step.line + ' 行 · ' + event;
    project.open(name);
    project.editor.mark(step.line);
    $('index').textContent = (i + 1) + ' / ' + steps.length;
    $('slider').value = i;
    $('prev').disabled = i === 0;
    $('next').disabled = i === steps.length - 1;
    $('frame').innerHTML = `<strong>${title}</strong><small>${esc(step.scope === '<module>' ? name : step.scope + '()')}</small>
      <pre>${esc(code)}</pre>` + variables(step.values, steps[i-1]?.values || []) +
      (truncated ? '<p>仅记录前 240 步，最终值在「变量」中查看。</p>' : '');
    $('snapshot').onclick = () => saveStep(root, {id: 'python', title: 'Python · ' + name},
      {title, algorithm: code.slice(0, 300), variables: step.values.map(([k,t,v])=>[k+' · '+t,v])}, i, steps.length);
  }
  $('slider').oninput = e => frame(+e.target.value);
  $('prev').onclick = () => frame(+$('slider').value - 1);
  $('next').onclick = () => frame(+$('slider').value + 1);
  function clearSteps() {
    recording = null;
    $('trace-empty').hidden = false;
    $('player').hidden = true;
    $('snapshot').onclick = null;
    project?.editor.mark(null);
  }
  function edited() {
    clearSteps();
    changed = true;
    if (python && !busy) setStatus('代码或文件已改变，请重新运行');
  }

  function controls() {
    for (const id of ['run','trace','selection']) $(id).disabled = busy;
    $('stop').disabled = !busy;
    cmd.disabled = $('send').disabled = busy && !waiting;
    $('eof').hidden = !waiting;
    $('prompt').textContent = waiting ? '输入' : '>>>';
    cmd.placeholder = waiting ? '输入一行数据，回车提交' : '输入表达式，回车执行';
  }

  function stop(reason) {
    sequence++;
    clearTimeout(timer);
    python?.close();
    python = null;
    busy = false;
    waiting = null;
    controls();
    $('variables').innerHTML = variables();
    setStatus(reason);
  }

  function clear() {
    output.replaceChildren();
    $('help').hidden = true;
    $('empty').hidden = true;
  }
  function append(text, kind = '') {
    $('empty').hidden = true;
    const last = output.lastChild;
    if (last && last.className === kind && last.textContent.length < 4000) last.append(text);
    else {
      const node = document.createElement('span');
      node.className = kind;
      node.textContent = text;
      output.append(node);
    }
    // Bound the scrollback across interactive commands as well as within a run.
    while (output.childElementCount > 1 && output.textContent.length > 200000) output.firstElementChild.remove();
    log.scrollTop = log.scrollHeight;
  }
  function timeout() {
    started = performance.now();
    timer = setTimeout(() => stop('超过运行限时，已停止'), Math.max(1, remaining));
  }
  function handleEvent({id, event, text}) {
    if (event !== 'input') return append(text, event);
    clearTimeout(timer);
    remaining -= performance.now() - started;
    waiting = id;
    panel('terminal');
    controls();
    setStatus('等待输入，按回车提交一行', 'waiting');
    cmd.focus({preventScroll: true});
  }
  function respond(value) {
    append(value === null ? '⟨输入结束⟩\n' : value + '\n', 'stdin');
    python.input(waiting, value);
    waiting = null;
    cmd.value = '';
    controls();
    setStatus('正在运行', 'busy');
    timeout();
  }
  $('eof').onclick = () => respond(null);

  function settingsNote() {
    const data = $('stdin').value;
    $('settings-note').textContent = (data ? '预填 ' + data.split('\n').length + ' 行' :
      $('live').checked ? '现场输入' : '无预填输入') + ($('args').value ? ' · 已设置参数' : '') +
      ' · 限时 ' + $('limit').value + ' 秒';
  }
  $('settings').oninput = settingsNote;
  function support(live) {
    hasLive = live;
    $('live').disabled = !live;
    if (!live) $('live').checked = false;
    $('support').textContent = live ? '有预填内容时会优先读取。现场输入时等待回答的时间不计入限时。' :
      '当前浏览器不支持现场输入。请在上方预填每个 input() 要读取的内容，每行一项。';
    settingsNote();
  }

  async function run(mode, command) {
    if (busy) return;
    const shell = mode === 'console', code = shell ? command : project.code;
    if (!code.trim()) return warn('请先输入 Python 代码。');
    const name = project.name;
    const fresh = !shell || !python;
    let files;
    try { if (fresh) files = project.pack(); }
    catch (err) { return warn(err.message); }
    warn();
    if (fresh) {
      python?.close();
      python = null;
      project.results([], 0);
      $('variables').innerHTML = variables();
      clearSteps();
      changed = false;
    }
    panel('terminal');
    if (shell) {
      if (output.textContent && !output.textContent.endsWith('\n')) append('\n');
      append('>>> ' + command.replaceAll('\n', '\n... ') + '\n', 'stdin');
    } else clear();
    $('help').hidden = true;
    $('time').textContent = '';
    const seq = ++sequence;
    busy = true;
    controls();
    const limit = +$('limit').value * 1000;
    const args = $('args').value, stdin = $('stdin').value, live = $('live').checked && !stdin;
    try {
      if (fresh) {
        setStatus('正在启动独立的 Python 环境', 'busy');
        python = new Python('workspace');
        timer = setTimeout(() => stop('启动超时，请重试'), 45000);
        const ready = await python.ready;
        if (seq !== sequence) return;
        clearTimeout(timer);
        if (!ready.ok) throw Error(ready.error);
        support(ready.live);
      }
      python.onEvent = data => { if (seq === sequence) handleEvent(data); };
      setStatus('正在运行 ' + (shell ? '终端指令' : name), 'busy');
      remaining = limit;
      timeout();
      const result = await python.call({type: 'workspace', params: {
        mode, code, name, files, args, stdin, live: live && hasLive,
      }});
      if (seq !== sequence) return;
      clearTimeout(timer);
      if (!result.values) throw Error(result.error || '运行环境已关闭');
      $('time').textContent = Math.round(limit - remaining + performance.now() - started) + ' ms';
      busy = false;
      controls();
      $('variables').innerHTML = variables(result.values) + (result.values.length >= 100 ? '<p>最多显示 100 个变量。</p>' : '');
      project.results(result.files, result.skipped);
      setStatus(result.ok ? (changed ? '运行完成，工作区有新改动' : '运行完成') : '运行出错', result.ok ? 'ok' : 'error');
      if (!result.ok) {
        append(result.error, 'stderr');
        const hint = hints[result.kind] || '查看报错的最后一行，核对出错位置的代码和输入。';
        $('help').hidden = false;
        $('help').textContent = hint;
        if (result.kind === 'EOFError') $('settings').open = true;
        if (result.line && !changed && result.filename !== '<console>') {
          project.open(result.filename);
          if (project.name === result.filename) project.editor.mark(result.line, true);
        }
        log.scrollTop = log.scrollHeight;
      } else if (!output.textContent) {
        append('运行完成，没有文字输出。可以用 print() 打印结果，或打开「变量」查看。\n', 'note');
      }
      if (mode === 'trace' && result.steps.length && !changed) {
        recording = {steps: result.steps, truncated: result.truncated, name, lines: code.split('\n')};
        $('trace-empty').hidden = true;
        $('player').hidden = false;
        $('slider').max = result.steps.length - 1;
        $('slider').value = 0;
        if (result.ok) panel('steps');
      }
      if (shell) cmd.focus({preventScroll: true});
    } catch (error) {
      if (seq !== sequence) return;
      stop('启动或运行失败');
      append(error.message + '\n', 'stderr');
    }
  }
  const send = text => {
    if (busy || !text.trim()) return;
    history.push(text);
    if (history.length > 100) history.shift();
    index = history.length;
    historyDraft = '';
    run('console', text);
  };
  const selection = () => send(project.editor.selection());
  project = mountProject($, {run: () => run('run'), send: selection, panel, edited, warn}, draft);
  $('examples').onchange = e => {
    const v = e.target.value;
    if (!v) return;
    e.target.value = '';
    const n = +v.slice(1);
    const item = v[0] === 's' ? starters[n] : {name: 'example.py', code: scripts[n].code};
    if (!project.example(item)) return;
    $('args').value = item.args || '';
    $('stdin').value = item.stdin || '';
    $('settings').open = !!(item.args || item.stdin);
    settingsNote();
    panel('terminal');
  };
  $('shell').onsubmit = e => {
    e.preventDefault();
    if (waiting) respond(cmd.value);
    else if (!busy) { send(cmd.value); cmd.value = ''; }
    cmd.rows = 1;
  };
  cmd.oninput = () => { cmd.rows = Math.min(5, cmd.value.split('\n').length); };
  cmd.onkeydown = event => {
    if (event.isComposing) return;
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      $('shell').requestSubmit();
    } else if (!waiting && !cmd.value.includes('\n') && ['ArrowUp','ArrowDown'].includes(event.key)) {
      event.preventDefault();
      if (index === history.length) historyDraft = cmd.value;
      index = Math.max(0, Math.min(history.length, index + (event.key === 'ArrowUp' ? -1 : 1)));
      cmd.value = history[index] ?? historyDraft;
      cmd.oninput();
    }
  };
  $('run').onclick = () => run('run');
  $('trace').onclick = () => run('trace');
  $('selection').onclick = selection;
  $('stop').onclick = () => stop('已停止，解释器已释放');
  $('restart').onclick = () => {
    stop('已重置，下次执行会启动新环境');
    clearSteps();
    clear();
    warn();
    cmd.value = '';
    $('time').textContent = '';
    project.results([], 0);
    panel('terminal');
  };
  $('clear').onclick = clear;
  $('export').onclick = () => download(output.textContent, 'output.txt');
  $('copy').onclick = async () => {
    try { await navigator.clipboard.writeText(output.textContent); setStatus('已复制终端输出'); }
    catch { warn('浏览器无法自动复制，请选择输出内容后手动复制。'); }
  };
  $('variables').innerHTML = variables();
  if (typeof WebAssembly.Suspending !== 'function') support(false);
  settingsNote();
  controls();
  panel('terminal');
  return () => { stop(''); project.destroy(); };
}
