import { esc, renderMarkdown } from './md.js';
import {renderCourses} from './courses-ui.js';
import { renderPython } from './python-ui.js';
import {renderBook} from './book-ui.js';
import { toolHref } from './routes.js';
import { Python } from './runtime.js';
import { readStored, writeStored } from './storage.js';
import { bindFilters, filters, renderKali, renderResources } from './guide-ui.js';

const STATE = 'ctfkit:study';
const SMALL_BUTTON = 'ts-button ts-sm ts-pressable ts-state';
const BUTTON = 'ts-button ts-pressable ts-state';
const toolLink = (tool) => `<a class="${SMALL_BUTTON}" href="${toolHref(tool.id)}">${esc(tool.title)}</a>`;

function localState() {
  const data = readStored(STATE, {}) || {};
  return {favorites: Array.isArray(data.favorites) ? data.favorites : [],
    history: Array.isArray(data.history) ? data.history : []};
}

export function hasFavorite(id) {
  return localState().favorites.includes(id);
}

export function toggleFavorite(id) {
  const state = localState();
  const index = state.favorites.indexOf(id);
  if (index < 0) state.favorites.push(id);
  else state.favorites.splice(index, 1);
  writeStored(STATE, state);
  return index < 0;
}

export function recordTool(id) {
  const state = localState();
  state.history = [{id, at: Date.now()}, ...state.history.filter(item => item.id !== id)].slice(0, 30);
  writeStored(STATE, state);
}

function links(ids, byId) {
  return ids.map(id => byId.get(id)).filter(Boolean).map(toolLink).join('');
}

function header(title, summary = '') {
  return `<header class="study-head"><h1 class="ts-title-1">${esc(title)}</h1>${summary ? `<p class="ts-body ts-secondary">${esc(summary)}</p>` : ''}</header>`;
}

function renderLearn(root, ctx) {
  const lessons = ctx.data.lessons;
  root.innerHTML = header('上场前 10 分钟', '先保留原件，完成一次解码，再看一次密码运算的中间步骤。') + `
    <div class="study-actions start-actions"><a class="${BUTTON} ts-primary" href="#/courses">CryptoHack · 5 门课 64 节</a></div>
    <div class="start-grid">${ctx.data.start.map(item => `<section class="ts-card study-panel start-card">
      <h2 class="ts-title-3">${esc(item.title)}</h2>
      <ul>${item.steps.map(step => `<li>${renderMarkdown(step)}</li>`).join('')}</ul>
    </section>`).join('')}</div>
    <div class="study-actions start-actions"><button id="learn-base64" class="${BUTTON} ts-primary">运行 Base64 示例</button>
      <a class="${BUTTON}" href="#/book">教材目录</a><a class="${BUTTON}" href="#/book/enum">爆破与枚举</a>
      ${links(['forensics.filetype', 'hash.file', 'modern.block'], ctx.tools)}</div>
    <h2 class="ts-title-2 library-heading">按知识点学习</h2>
    <div class="study-cards">${lessons.map(lesson => `<details class="ts-card study-lesson">
      <summary><span class="ts-title-3">${esc(lesson.title)}</span><span class="ts-caption ts-secondary">第 ${esc(lesson.id)} 节</span></summary>
      <p class="ts-body-sm ts-secondary">${esc(lesson.summary)}</p>
      ${ctx.flowchart(lesson.steps, 'lesson-' + lesson.id)}
      <div class="md">${lesson.paragraphs.map(paragraph => renderMarkdown(paragraph)).join('')}</div>
      <div class="study-actions">${links(lesson.tools, ctx.tools)}</div>
    </details>`).join('')}</div>`;
  root.querySelector('#learn-base64').onclick = () => ctx.openTool('encoding.base64', {text: 'SGVsbG8=', mode: '解码'});
}

function saveFile(data, filename, type = 'text/plain;charset=utf-8') {
  const url = URL.createObjectURL(new Blob([data], {type}));
  Object.assign(document.createElement('a'), {href: url, download: filename}).click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function saveArchive(encoded, filename) {
  const bytes = Uint8Array.from(atob(encoded), char => char.charCodeAt(0));
  saveFile(bytes, filename, 'application/zip');
}

function renderScripts(root, ctx, draft, selectedId) {
  const templates = ctx.data.scripts;
  const selected = templates.find(item => item.id === selectedId);
  const groups = [...new Set(templates.map(item => item.group))];
  const localRunner = ctx.runner && location.protocol === 'http:' && location.hostname === '127.0.0.1'
    && new URLSearchParams(location.search).has('runner');
  root.innerHTML = header('Python 代码库', '选一个自带输入的示例，点击「运行脚本」并对照预期输出。改了代码后可以用「恢复示例」再验算。') + `
    <div class="editor-layout">
      <section class="ts-card study-panel">
        ${localRunner ? `
          <label for="script-engine" class="ts-field-label">运行环境</label>
          <div class="ts-input ts-select"><select id="script-engine">
            <option value="">浏览器 Python 3</option>
            <option value="3">本机容器 Python 3</option>
            <option value="2">本机容器 Python 2.7</option>
          </select></div>
          <div id="script-auth" hidden><label for="script-token" class="ts-field-label">本机令牌</label>
            <div class="ts-input"><input id="script-token" type="password" autocomplete="off"></div>
          </div>` : ''}
        <label for="script-template" class="ts-field-label">选择示例</label>
        <div class="ts-input ts-select"><select id="script-template">${groups.map(group => `<optgroup label="${esc(group)}">${templates.filter(item => item.group === group).map(item => `<option value="${esc(item.id)}">${esc(item.title)}</option>`).join('')}</optgroup>`).join('')}</select></div>
        <label for="script-code" class="ts-field-label">Python 代码</label>
        <div class="ts-input ts-textarea mono"><textarea id="script-code" rows="15" spellcheck="false"></textarea></div>
        <div class="study-actions">
          <button id="script-run" class="${BUTTON} ts-primary">运行脚本</button>
          <button id="script-stop" class="${BUTTON}" disabled>停止</button>
          <button id="script-python" class="${BUTTON}">在工作台打开</button>
          <button id="script-reset" class="${BUTTON}">恢复示例</button>
          <button id="script-save" class="${BUTTON}">保存 .py</button>
          <label class="${BUTTON} script-import">导入 .py<input id="script-load" type="file" accept=".py,text/plain,text/x-python"></label>
        </div>
      </section>
      <section class="ts-card study-panel">
        <h2 class="ts-title-3">终端输出</h2>
        <p id="script-status" class="ts-caption ts-secondary" role="status"></p>
        <div class="ts-code" data-lang="Python"><pre id="script-output" class="script-output"></pre></div>
        <div class="md" id="script-info"></div>
        <div class="study-actions" id="script-related"></div>
        <details open><summary>原样运行的输出</summary><div class="ts-code"><pre id="script-expected" class="script-output"></pre></div></details>
      </section>
    </div>
    <div class="record-head library-heading"><h2 class="ts-title-2">浏览 ${templates.length} 段代码</h2>
      <a class="${SMALL_BUTTON}" href="#/book/enum">爆破与枚举</a>
      <a class="${SMALL_BUTTON}" href="#/courses">CryptoHack 课程</a>
      <button id="script-archive" class="${SMALL_BUTTON}">下载完整代码库 ZIP</button></div>
    ${filters(templates, '搜索片段，例如 SHA-256 或 WAV')}
    <div class="tool-grid catalog-grid">${templates.map(item => `<a href="#/scripts/${esc(item.id)}" class="ts-card ts-pressable ts-state tool-card" data-catalog-group="${esc(item.group)}">
      <div class="record-head"><h3 class="ts-title-3">${esc(item.title)}${item.course ? ' · ' + esc(item.original) : ''}</h3><span class="ts-tag">${esc(item.group)}</span></div>
      <span class="ts-body-sm ts-secondary">${esc(item.summary.replaceAll('`', ''))}</span></a>`).join('')}</div>`;
  bindFilters(root);
  const code = root.querySelector('#script-code');
  const template = root.querySelector('#script-template');
  const output = root.querySelector('#script-output');
  const status = root.querySelector('#script-status');
  const run = root.querySelector('#script-run');
  const stop = root.querySelector('#script-stop');
  const engine = root.querySelector('#script-engine');
  if (engine) engine.onchange = () => { root.querySelector('#script-auth').hidden = !engine.value; };
  const savedId = readStored('ctfkit:script-template', 'base64');
  const saved = templates.find(item => item.id === savedId);
  template.value = (selected ?? saved ?? templates[0]).id;
  code.value = draft ?? selected?.code ?? readStored('ctfkit:script-draft', templates.find(item => item.id === template.value).code);
  let python = null;
  let controller = null;
  let timeout;
  let request = 0;

  function stopScript(reason) {
    request++;
    clearTimeout(timeout);
    python?.close(reason);
    python = null;
    controller?.abort();
    controller = null;
    run.disabled = false;
    stop.disabled = true;
    if (reason) status.textContent = reason;
  }

  function showExample() {
    const item = templates.find(entry => entry.id === template.value);
    root.querySelector('#script-info').innerHTML = renderMarkdown(item.summary);
    const tool = ctx.tools.get(item.tool);
    root.querySelector('#script-related').innerHTML = (tool ? toolLink(tool) : '') +
      (item.course ? `<a class="${SMALL_BUTTON}" href="#/courses/${item.id}">逐步讲解 · ${esc(item.original)}</a>` : '') +
      (item.demo ? `<a class="${SMALL_BUTTON}" href="#/book/enum">爆破与枚举</a>` : '') +
      (item.knownIndex == null ? '' : `<a class="${SMALL_BUTTON}" href="${toolHref(item.tool, item.id)}">运行配套演示</a>
        <a class="${SMALL_BUTTON}" href="#/book/known">已知明文专题</a>`);
    root.querySelector('#script-expected').textContent = item.expected;
  }
  showExample();
  const loadExample = () => {
    stopScript();
    code.value = templates.find(item => item.id === template.value).code;
    output.textContent = '';
    status.textContent = '';
    showExample();
    writeStored('ctfkit:script-template', template.value);
    writeStored('ctfkit:script-draft', code.value);
  };
  template.addEventListener('change', loadExample);
  root.querySelector('#script-reset').addEventListener('click', loadExample);
  code.addEventListener('input', () => {
    writeStored('ctfkit:script-template', template.value);
    writeStored('ctfkit:script-draft', code.value);
  });
  code.addEventListener('keydown', (event) => {
    if (event.key === 'Tab' && !event.shiftKey) {
      event.preventDefault();
      code.setRangeText('    ', code.selectionStart, code.selectionEnd, 'end');
      code.dispatchEvent(new Event('input'));
    }
  });
  stop.addEventListener('click', () => stopScript('已停止'));
  root.querySelector('#script-python').onclick = () => ctx.openPython(code.value);
  root.querySelector('#script-save').addEventListener('click', () => {
    saveFile(code.value, `${template.value}.py`);
  });
  root.querySelector('#script-archive').onclick = () => saveArchive(ctx.data.scriptArchive, 'CTFKit-snippets.zip');
  root.querySelector('#script-load').addEventListener('change', async ({target}) => {
    const file = target.files[0];
    if (!file) return;
    target.value = '';
    if (file.size > 48_000) { status.textContent = '请选小于 48 KB 的 Python 文件'; return; }
    try {
      const data = await file.text();
      stopScript();
      code.value = data;
      output.textContent = '';
      writeStored('ctfkit:script-draft', data);
      status.textContent = `已读入 ${file.name}。点击「运行脚本」执行。`;
    } catch (_) { status.textContent = '无法读取这个文件'; }
  });
  run.addEventListener('click', async () => {
    if (!code.value.trim()) { status.textContent = '请先输入 Python 代码'; return; }
    const id = ++request;
    const input = code.value;
    run.disabled = true;
    stop.disabled = false;
    status.textContent = '正在加载独立运行环境';
    output.textContent = '';
    try {
      if (engine?.value) {
        const token = root.querySelector('#script-token').value.trim();
        if (!token) { stopScript('请输入本机运行器显示的令牌'); return; }
        controller = new AbortController();
        status.textContent = '正在本机容器中运行';
        timeout = setTimeout(() => stopScript('本机运行器响应超时'), 18000);
        const response = await fetch('/runner', {
          method: 'POST', signal: controller.signal,
          headers: {'Content-Type': 'application/json', Authorization: 'Bearer ' + token},
          body: JSON.stringify({version: engine.value, script: input}),
        });
        const result = await response.json();
        if (request !== id) return;
        output.textContent = [result.output || '', result.error || ''].filter(Boolean).join('\n');
        stopScript(result.ok ? '运行完成' : '运行出错');
        return;
      }
      python = new Python('script');
      timeout = setTimeout(() => stopScript('运行环境加载超时'), 30000);
      const ready = await python.ready;
      if (request !== id) return;
      if (!ready.ok) { stopScript(ready.error); return; }
      clearTimeout(timeout);
      timeout = setTimeout(() => stopScript('脚本运行超过 8 秒，已停止'), 8000);
      status.textContent = '正在运行';
      const result = await python.call({type: 'script', params: {text: input}});
      if (request !== id) return;
      output.textContent = [result.output || '', result.error || ''].filter(Boolean).join('\n');
      stopScript(result.ok ? '运行完成' : '运行出错');
    } catch (error) {
      if (request === id) stopScript(error.message);
    }
  });
  return () => stopScript();
}

function renderProfile(root, ctx) {
  const state = localState();
  const tools = ctx.tools;
  const licenses = Object.entries(ctx.licenses ?? {});
  root.innerHTML = header('我的') + `
    <div class="study-split">
      <section class="ts-card study-panel"><h2 class="ts-title-3">收藏</h2>
        <div class="study-actions">${links(state.favorites, tools) || '<p class="ts-secondary">可从工具页添加收藏。</p>'}</div>
      </section>
      <section class="ts-card study-panel"><h2 class="ts-title-3">使用历史</h2>
        ${state.history.filter(({id}) => tools.has(id)).map(({id, at}) => `<div class="history-row">${toolLink(tools.get(id))}
          <span class="ts-caption ts-secondary">${esc(new Date(at).toLocaleString())}</span></div>`).join('') || '<p class="ts-secondary">运行工具后会记录名称和时间。</p>'}
        ${state.history.length ? `<button class="${SMALL_BUTTON}" id="clear-history">清除历史</button>` : ''}
      </section>
      <section class="ts-card study-panel"><h2 class="ts-title-3">外观与许可</h2>
        <button class="${BUTTON}" id="my-appearance">打开外观设置</button>
        ${ctx.runner ? `<button class="${BUTTON}" id="my-runner">下载本机运行器</button>` : ''}
        ${licenses.map(([name, license]) => `<details><summary>${esc(name)}</summary><pre class="license-copy">${esc(license)}</pre></details>`).join('')}
        ${licenses.length ? '' : '<p><a class="ts-link" href="LICENSE.txt">MIT 许可协议</a></p>'}
      </section>
    </div>`;
  root.querySelector('#my-appearance').addEventListener('click', ctx.settings);
  root.querySelector('#my-runner')?.addEventListener('click', () => {
    saveFile(ctx.runner, 'ctfkit-runner.py');
  });
  root.querySelector('#clear-history')?.addEventListener('click', () => {
    if (!confirm('清除工具使用历史？')) return;
    writeStored(STATE, {...localState(), history: []});
    renderProfile(root, ctx);
    ctx.init(root);
  });
}

export function renderStudy(root, section, detail, ctx, draft) {
  switch (section) {
    case 'courses': return renderCourses(root, {...ctx,
      downloadScripts: () => saveArchive(ctx.data.scriptArchive, 'CTFKit-snippets.zip')}, detail);
    case 'book': renderBook(root, ctx, detail); break;
    case 'learn': renderLearn(root, ctx); break;
    case 'python': return renderPython(root, ctx.data.scripts, draft);
    case 'scripts': return renderScripts(root, ctx, draft, detail);
    case 'kali':
      renderKali(root, ctx.data.guides, () => saveArchive(ctx.data.guideArchive, 'CTFKit-Kali-samples.zip'));
      break;
    case 'resources': renderResources(root, ctx.data); break;
    case 'profile': renderProfile(root, ctx); break;
  }
  return null;
}
