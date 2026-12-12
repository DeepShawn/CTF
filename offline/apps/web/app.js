// CTFKit Web 版。界面全部使用 TesseraUI 组件；工具页由 manifest.json（ctfkit 导出的工具描述文件）自动生成，
// 计算交给 worker.js 中的 Python（Pyodide）完成。
import Tessera from './tessera/tessera.js';
import { renderMarkdown, esc } from './md.js';
import { rememberView, restoreView, setupNavigation } from './navigation.js';
import { toolHref } from './routes.js';
import { mountTrace } from './trace.js';
import { Python } from './runtime.js';
import { readStored, writeStored } from './storage.js';
import { renderStudy, recordTool, hasFavorite, toggleFavorite } from './study-ui.js';
import { qrTool, renderQr } from './qr.js';
import { videoTool, renderVideo, morseWav } from './media.js';

const $ = (sel, root = document) => root.querySelector(sel);
const view = $('#view');
const ICONS = { encoding: 'code', classical: 'key', hash: 'shield', misc: 'sparkle' };

let manifest = null;
let study = null;
let pendingInput = null;
let scriptDraft = null;
let routeCleanup = null;
const inline = globalThis.CTFKIT_INLINE;
const toolsById = new Map();
const lessons = new Map();

// ------------------------------------------------------------------ Python Worker

const python = new Python();

function watchStatus() {
  const el = $('#py-status');
  el.dataset.state = 'loading';
  el.innerHTML = '<span class="ts-spinner ts-sm"></span><span class="py-status-text">Python 加载中</span>';
  python.ready.then((r) => {
    if (r.ok) {
      el.dataset.state = 'ready';
      el.innerHTML = `<i data-icon="success"></i><span class="py-status-text">Python ${esc(r.version)}</span>`;
      el.dataset.tooltip = `Python ${r.version}（Pyodide）已就绪，全部计算在本机完成，数据不会上传`;
    } else {
      el.dataset.state = 'error';
      el.innerHTML = '<i data-icon="error"></i><span class="py-status-text">加载失败</span>';
      el.dataset.tooltip = r.error;
    }
    Tessera.init(el);
  });
}

// ------------------------------------------------------------------ 外观设置

const appearance = Object.assign({ theme: 'system', shape: 'tile', contrast: false },
  readStored('ctfkit:appearance', {}));

const saveAppearance = () => writeStored('ctfkit:appearance', appearance);

/** 启动时恢复外观。主题与拼贴 / 圆融已由 index.html 中的内联脚本提前写好，这里只处理需要检测设备的部分，
 *  避免连续触发多个视图过渡动画 */
function restoreAppearance() {
  if (appearance.shape === 'flow') Tessera.setShape('flow');
  if (appearance.contrast) Tessera.setContrast(true);
}

function setupSettings() {
  const dlg = $('#settings');
  for (const name of ['theme', 'shape']) {
    const match = [...dlg.querySelectorAll(`input[name="${name}"]`)].find(input => input.value === appearance[name]);
    if (match) match.checked = true;
  }
  $('#set-contrast').checked = appearance.contrast;
  $('#open-settings').addEventListener('click', () => Tessera.openDialog(dlg));
  dlg.querySelectorAll('[data-close]').forEach((b) => b.addEventListener('click', () => Tessera.closeDialog(dlg)));
  $('#set-theme').addEventListener('change', (e) => { appearance.theme = e.target.value; Tessera.setTheme(appearance.theme); saveAppearance(); });
  $('#set-shape').addEventListener('change', (e) => {
    appearance.shape = e.target.value;
    const actual = Tessera.setShape(appearance.shape);
    saveAppearance();
    if (appearance.shape === 'flow' && actual !== 'flow') Tessera.toast('这台设备不适合流韵外观，已改用圆融', { type: 'warning' });
  });
  $('#set-contrast').addEventListener('change', (e) => { appearance.contrast = e.target.checked; Tessera.setContrast(appearance.contrast); saveAppearance(); });
}

// ------------------------------------------------------------------ 侧边栏

function toolMatches(t, q) {
  if (!q) return true;
  const hay = [t.id, t.title, t.summary, t.chapter, ...(t.keywords || [])].join(' ').toLowerCase();
  return q.toLowerCase().split(/\s+/).every((w) => hay.includes(w));
}

function renderSidebar(q = '') {
  const nav = $('#side-nav');
  const cur = location.hash === '#/python' ? 'python' : currentToolId();
  let html = `<a class="ts-sidebar-item" href="#/"${!location.hash || location.hash === '#/' ? ' aria-current="page"' : ''}><i data-icon="home"></i><span class="ts-sidebar-label">工具首页</span></a>`;
  if (!q || 'cryptohack 密码学 课程'.includes(q.toLowerCase())) {
    html += `<a class="ts-sidebar-item" href="#/courses"${location.hash.startsWith('#/courses') ? ' aria-current="page"' : ''}><i data-icon="key"></i><span class="ts-sidebar-label">CryptoHack 课程</span></a>`;
  }
  for (const [cat, meta] of Object.entries(manifest.categories)) {
    const tools = manifest.tools.filter((t) => t.category === cat && toolMatches(t, q));
    if (!tools.length) continue;
    html += `<span class="ts-overline ts-sidebar-section">${esc(meta.title)}${meta.chapter ? ' · ' + esc(meta.chapter) : ''}</span>`;
    for (const t of tools) {
      html += `<a class="ts-sidebar-item" href="${toolHref(t.id)}"${t.id === cur ? ' aria-current="page"' : ''}>`
        + `<i data-icon="${ICONS[cat] || 'file'}"></i><span class="ts-sidebar-label">${esc(t.title)}</span></a>`;
    }
  }
  const offset = nav.scrollTop;
  nav.innerHTML = html;
  nav.scrollTop = offset;
  Tessera.init(nav);
}

// ------------------------------------------------------------------ 首页

function toolCard(t) {
  return `<a class="ts-card ts-pressable ts-state tool-card" data-tool="${esc(t.id)}" href="${toolHref(t.id)}">
    <span class="tool-card-head"><span class="ts-title-3">${esc(t.title)}</span>${t.chapter ? `<span class="ts-tag">${esc(t.chapter)}</span>` : ''}</span>
    <span class="ts-body-sm ts-secondary">${esc(t.summary)}</span></a>`;
}

function renderHome() {
  setTitle('');
  const q = readStored('ctfkit:query', '');
  let cats = '';
  for (const [cat, meta] of Object.entries(manifest.categories)) {
    const tools = manifest.tools.filter((t) => t.category === cat);
    if (!tools.length) continue;
    cats += `<section class="cat" data-cat="${cat}"><h2 class="ts-title-2">${esc(meta.title)} <span class="ts-badge">${tools.length}</span>
      ${meta.chapter ? `<span class="ts-caption ts-secondary">教材 ${esc(meta.chapter)}</span>` : ''}</h2>
      <div class="tool-grid">${tools.map(toolCard).join('')}</div></section>`;
  }
  view.innerHTML = `
    <section class="workspace-hero">
      <div class="hero-main">
        <h1>CTFKit <span>${inline ? '离线工具包' : '工具包'}</span></h1>
        <p>从文字和文件开始。先认格式，再处理字节，最后核对输出。</p>
        <div class="study-actions"><a class="ts-button ts-pressable ts-state hero-primary" href="#/learn">上场前 10 分钟</a>
          <button class="ts-button ts-pressable ts-state hero-demo" id="home-demo">运行 Base64 示例</button></div>
        <div class="hero-counts"><span><strong>${manifest.tools.length}</strong> 个工具</span><span><strong>${study.scripts.length}</strong> 段代码</span><span><strong>${study.guides.length}</strong> 项 Kali 指南</span></div>
      </div>
      <aside class="hero-shortcuts" aria-label="快速开始">
        <h2>快速开始</h2>
        <a href="#/courses"><span><strong>CryptoHack 课程</strong><small>5 门课 · 64 节讲解、示例与回放</small></span><span aria-hidden="true">→</span></a>
        <a href="#/python"><span><strong>Python 工作台</strong><small>写脚本、读文件、逐行查看变量</small></span><span aria-hidden="true">→</span></a>
        <a href="#/tool/encoding.magic"><span><strong>一段文字</strong><small>检查 Base64、十六进制等常见表示</small></span><span aria-hidden="true">→</span></a>
        <a href="#/tool/forensics.filetype"><span><strong>一个文件</strong><small>读文件签名，确认文件格式</small></span><span aria-hidden="true">→</span></a>
        <a href="#/book/enum"><span><strong>爆破与枚举</strong><small>从 XOR、古典密码到图像位流</small></span><span aria-hidden="true">→</span></a>
        <a href="#/book/known"><span><strong>已知明文攻击</strong><small>从 Hel 推导 XOR，比较四种古典密码</small></span><span aria-hidden="true">→</span></a>
        <a href="#/tool/modern.block"><span><strong>密文与密钥</strong><small>看 AES 当前轮、变量值和输出</small></span><span aria-hidden="true">→</span></a>
      </aside>
    </section>
    <section class="ts-card quick quick-start-input">
      <div class="ts-field"><label class="ts-field-label" for="quick-in">粘贴文字，初步识别编码</label>
        <div class="ts-input ts-textarea" data-autosize><textarea id="quick-in" rows="2" placeholder="例如 SGVsbG8="></textarea></div></div>
      <button class="ts-button ts-primary ts-pressable ts-state" id="quick-go"><i data-icon="sparkle"></i>识别编码</button>
    </section>
    <section class="search-row home-toolbar">
      <h2 class="ts-title-2">全部工具</h2>
      <div class="ts-input"><i data-icon="search"></i><input type="search" id="home-search" placeholder="输入工具名称或小节号，如 3.2.6" aria-label="筛选全部工具" value="${esc(q)}"></div>
    </section>
    <div id="home-lesson"></div>
    <p class="ts-secondary" id="home-no-results" hidden>没有匹配的工具。可以试试 Base64、AES 或文件。</p>
    <div id="home-cats">${cats}</div>
    `;
  Tessera.init(view);
  const go = () => {
    const v = $('#quick-in').value;
    if (!v.trim()) return Tessera.toast('请先粘贴要识别的内容', { type: 'warning' });
    openTool('encoding.magic', {text: v});
  };
  $('#quick-go').addEventListener('click', go);
  $('#home-demo').addEventListener('click', () => openTool('encoding.base64', {text: 'SGVsbG8=', mode: '解码'}));
  const search = $('#home-search');
  const filter = () => {
    const q = search.value.trim();
    writeStored('ctfkit:query', q);
    const lesson = lessons.get(q);
    $('#home-lesson').innerHTML = lesson ? `<a class="lesson-jump" href="${toolHref(lesson.tool, lesson.id)}">
      <strong>${lesson.id} ${esc(lesson.title)}</strong><span>${esc(lesson.action || '运行演示')} →</span></a>` : '';
    const hit = q && study.scripts.find(s => s.course && [s.original, s.title.slice(5), s.id].some(name => name.toLowerCase() === q.toLowerCase()));
    if (hit) $('#home-lesson').innerHTML += `<a class="lesson-jump" href="#/courses/${hit.id}"><strong>${esc(hit.original)}</strong><span>CryptoHack · ${esc(hit.title)} →</span></a>`;
    else if (/^(cryptohack|课程)$/i.test(q)) $('#home-lesson').innerHTML += '<a class="lesson-jump" href="#/courses"><strong>CryptoHack 课程</strong><span>打开目录 →</span></a>';
    let found = !!$('#home-lesson').firstChild;
    for (const sec of view.querySelectorAll('.cat')) {
      let n = 0;
      sec.querySelectorAll('.tool-card').forEach((card) => {
        const t = toolsById.get(card.dataset.tool);
        const show = toolMatches(t, q);
        card.hidden = !show;
        n += show;
      });
      sec.hidden = n === 0;
      found ||= n > 0;
    }
    $('#home-no-results').hidden = found;
  };
  Tessera.onCommittedInput(search, filter);
  filter();
}

// ------------------------------------------------------------------ 工具页

function fieldHtml(f, prefix) {
  const id = `${prefix}-${f.id}`;
  const label = `<label class="ts-field-label" for="${id}">${esc(f.label)}</label>`;
  const help = f.help ? `<div class="ts-field-help">${esc(f.help)}</div>` : '';
  const ph = f.placeholder ? ` placeholder="${esc(f.placeholder)}"` : '';
  const d = f.default ?? '';
  let body = '';
  switch (f.type) {
    case 'text':
      body = `${label}<div class="ts-input ts-textarea mono" data-autosize><textarea id="${id}" data-field="${f.id}" rows="4" spellcheck="false"${ph}>${esc(String(d))}</textarea></div>`;
      break;
    case 'string':
      body = `${label}<div class="ts-input mono"><input id="${id}" data-field="${f.id}" value="${esc(String(d))}" spellcheck="false" autocomplete="off"${ph}></div>`;
      break;
    case 'number':
      body = `<span class="ts-field-label" id="${id}-l">${esc(f.label)}</span><div class="ts-number"><input aria-labelledby="${id}-l" data-field="${f.id}" data-kind="number"`
        + ` min="${f.min ?? ''}" max="${f.max ?? ''}" step="1" value="${esc(String(d))}"></div>`;
      break;
    case 'select':
      body = `${label}<div class="ts-input ts-select"><select id="${id}" data-field="${f.id}">`
        + f.choices.map((c) => `<option${c === d ? ' selected' : ''}>${esc(String(c))}</option>`).join('') + '</select></div>';
      break;
    case 'segmented':
      body = `<span class="ts-field-label">${esc(f.label)}</span><div class="ts-segmented" role="radiogroup" aria-label="${esc(f.label)}" data-field="${f.id}">`
        + f.choices.map((c) => `<label><input type="radio" name="${id}" value="${esc(String(c))}"${c === d ? ' checked' : ''}><span>${esc(String(c))}</span></label>`).join('') + '</div>';
      break;
    case 'switch':
      body = `<label class="ts-check"><input type="checkbox" role="switch" class="ts-switch" data-field="${f.id}" data-kind="switch"${d ? ' checked' : ''}>${esc(f.label)}</label>`;
      break;
    case 'file':
      body = `<span class="ts-field-label">${esc(f.label)}</span>`
        + `<div class="ts-upload" data-field="${f.id}" data-kind="file" tabindex="0" role="button"><i data-icon="upload"></i>`
        + `<span class="ts-label">拖入文件，或点击选择</span><span class="ts-caption ts-secondary file-name">尚未选择文件</span></div>`;
      break;
    default:
      body = `${label}<div class="ts-input"><input id="${id}" data-field="${f.id}" value="${esc(String(d))}"></div>`;
  }
  const vw = f.visibleWhen ? ` data-visible-when='${esc(JSON.stringify(f.visibleWhen))}'` : '';
  return `<div class="ts-field field-${f.type}" data-wrap="${f.id}"${vw}>${body}${help}</div>`;
}

// 文件上传后，字节以 base64 存在元素上，运行时作为 {$b64: ...} 传给 Python
const fileData = new WeakMap();

function readParams(form, visibleOnly = false) {
  const p = {};
  form.querySelectorAll('[data-field]').forEach((el) => {
    if (visibleOnly && el.closest('[data-wrap][hidden]')) return;
    const k = el.dataset.field;
    if (el.dataset.kind === 'file') p[k] = fileData.get(el) ? { $b64: fileData.get(el) } : '';
    else if (el.classList.contains('ts-segmented')) p[k] = el.querySelector('input:checked')?.value;
    else if (el.dataset.kind === 'switch') p[k] = el.checked;
    else if (el.dataset.kind === 'number') p[k] = Tessera.toHalfWidth(el.value).trim();
    else p[k] = el.value;
  });
  return p;
}

function bytesToBase64(bytes) {
  let bin = '';
  const chunk = 0x8000;
  for (let i = 0; i < bytes.length; i += chunk) bin += String.fromCharCode.apply(null, bytes.subarray(i, i + chunk));
  return btoa(bin);
}

function writeParams(form, params) {
  for (const [k, v] of Object.entries(params)) {
    const el = form.querySelector(`[data-field="${k}"]`);
    if (!el) continue;
    if (el.dataset.kind === 'file') {
      if (v?.$b64) fileData.set(el, v.$b64);
      else fileData.delete(el);
      const name = el.querySelector('.file-name');
      if (name) name.textContent = v?.name || '尚未选择文件';
    } else if (el.classList.contains('ts-segmented')) {
      const r = el.querySelector(`input[value="${CSS.escape(String(v))}"]`);
      if (r) { r.checked = true; r.dispatchEvent(new Event('change', { bubbles: true })); }
    } else if (el.dataset.kind === 'switch') el.checked = !!v;
    else { el.value = v; el.dispatchEvent(new Event('input', { bubbles: true })); }
  }
}

function updateVisibility(form) {
  const p = readParams(form);
  form.querySelectorAll('[data-visible-when]').forEach((w) => {
    const cond = JSON.parse(w.dataset.visibleWhen);
    w.hidden = !Object.entries(cond).every(([k, v]) => (Array.isArray(v) ? v.includes(p[k]) : p[k] === v));
  });
}

function outputHtml(o) {
  if (o.type === 'text') {
    return `<div class="ts-code output-text" data-lang="结果"><pre><code>${esc(o.value)}</code></pre></div>`;
  }
  if (o.type === 'fields') {
    return `<dl class="ts-dl">${o.items.map(([k, v]) => `<div><dt>${esc(String(k))}</dt><dd class="mono selectable">${esc(String(v))}</dd></div>`).join('')}</dl>`;
  }
  if (o.type === 'table') {
    const num = o.rows.length ? o.columns.map((_, i) => o.rows.every((r) => typeof r[i] === 'number')) : [];
    return `<div class="ts-table-wrap output-table"><table class="ts-table"><thead><tr>${o.columns.map((c, i) => `<th${num[i] ? ' class="ts-num"' : ''}>${esc(String(c))}</th>`).join('')}</tr></thead>`
      + `<tbody>${o.rows.map((r) => `<tr>${r.map((c, i) => `<td class="${num[i] ? 'ts-num' : 'mono selectable'}">${esc(String(c))}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`
      + `<p class="ts-caption ts-secondary">共 ${o.rows.length} 行</p>`;
  }
  if (o.type === 'code') {
    return `<div class="ts-code output-text" data-lang="${esc(o.lang || '')}" data-lines><pre><code>${esc(o.value)}</code></pre></div>`;
  }
  if (o.type === 'image') {
    const cap = o.caption ? `<figcaption class="ts-caption ts-secondary">${esc(o.caption)}</figcaption>` : '';
    return `<figure class="output-image"><img alt="${esc(o.caption || '结果图片')}" data-viewer="out" src="data:${o.mime};base64,${o.data}">${cap}</figure>`;
  }
  if (o.type === 'file') {
    const url = `data:${o.mime};base64,${o.data}`;
    const cap = o.caption ? `<span class="ts-caption ts-secondary">${esc(o.caption)}</span>` : '';
    return `<div class="output-file"><i data-icon="file"></i><span class="ts-grow"><span class="ts-label">${esc(o.name)}</span><span class="ts-caption ts-secondary">${o.size} 字节</span>${cap}</span>`
      + `<a class="ts-button ts-sm ts-pressable ts-state" href="${url}" download="${esc(o.name)}"><i data-icon="download"></i>下载</a></div>`;
  }
  if (o.type === 'group') return o.items.map(outputHtml).join('');
  return `<pre>${esc(JSON.stringify(o))}</pre>`;
}

function mountTableFilters(container) {
  for (const wrap of container.querySelectorAll('.output-table')) {
    const rows = [...wrap.querySelectorAll('tbody tr')];
    if (rows.length < 8) continue;
    const count = wrap.nextElementSibling;
    const filter = document.createElement('div');
    filter.className = 'ts-input ts-sm result-filter';
    filter.innerHTML = '<input type="search" placeholder="筛选本表，例如 Hello 或 0x2a" aria-label="筛选结果表">';
    const input = filter.querySelector('input');
    const values = rows.map(row => [...row.cells].map(cell => cell.textContent.toLowerCase()).join('\t'));
    input.addEventListener('input', () => {
      const query = input.value.toLowerCase();
      let visible = 0;
      rows.forEach((row, i) => {
        row.hidden = !values[i].includes(query);
        if (!row.hidden) visible++;
      });
      wrap.scrollTop = 0;
      count.textContent = query ? `显示 ${visible} / ${rows.length} 行，复制结果会保留全部行` : `共 ${rows.length} 行`;
    });
    wrap.before(filter);
  }
}

function mountPigpen(form, tool) {
  const panel = document.createElement('div');
  panel.className = 'pigpen-pad';
  const input = form.querySelector('textarea');
  const symbols = tool.options.find(option => option.id === 'mode').choices;
  const alphabet = tool.inputs[0].symbols;
  for (const symbol of [...alphabet, '/', '退格']) {
    const key = document.createElement('button');
    key.type = 'button';
    key.className = 'ts-button ts-sm ts-pressable ts-state';
    key.textContent = symbol;
    key.onclick = () => {
      const mode = form.querySelector('[data-field="mode"] input:checked');
      if (mode.value !== symbols[1]) {
        if (input.value.trim()) {
          Tessera.toast('请先清空字母，或切换到「图形转字母」', {type: 'info'});
          return;
        }
        writeParams(form, {mode: symbols[1]});
      }
      if (symbol === '退格') input.value = input.value.trimEnd().replace(/.·?$/u, '').trimEnd();
      else input.value = (input.value.trimEnd() + ' ' + symbol).trim();
      input.dispatchEvent(new Event('input', {bubbles: true}));
    };
    panel.append(key);
  }
  form.querySelector('.options').after(panel);
}

function outputText(o) {
  if (o.type === 'text' || o.type === 'code') return o.value;
  if (o.type === 'fields') return o.items.map(([k, v]) => `${k}: ${v}`).join('\n');
  if (o.type === 'table') return [o.columns, ...o.rows].map((r) => r.join('\t')).join('\n');
  if (o.type === 'image') return o.caption || '[图片]';
  if (o.type === 'file') return `[文件 ${o.name}，${o.size} 字节]`;
  if (o.type === 'group') return o.items.map(outputText).join('\n\n');
  return '';
}

function canChain(tool) {
  return inline || (tool.category === 'encoding' && tool.id !== 'encoding.shellcode');
}

function transferable(output) {
  if (output.type === 'text' || output.type === 'code') return {type: 'text', value: output.value};
  if (output.type === 'file' || output.type === 'image') {
    return {type: 'file', value: {$b64: output.data, name: output.name || '图像结果.png'}};
  }
  if (output.type === 'fields') {
    const pair = output.items.find(([key]) => key === '十六进制');
    return pair && {type: 'text', value: String(pair[1]), hex: true};
  }
  if (output.type === 'group') return output.items.map(transferable).find(Boolean);
  return null;
}

function handoff(current, payload) {
  const targets = manifest.tools.filter(t => {
    if (!t.inputs?.length || t.id === current || !canChain(t)) return false;
    const type = t.inputs[0].type;
    return payload.type === 'file' ? type === 'file' : type === 'text' || type === 'string';
  });
  if (!targets.length) return;
  const dialog = $('#handoff');
  const select = $('#handoff-tool');
  select.replaceChildren(...targets.map(t => new Option(t.title, t.id)));
  $('#handoff-close').onclick = () => Tessera.closeDialog(dialog);
  $('#handoff-go').onclick = () => {
    const target = toolsById.get(select.value);
    if (!target) return;
    const params = {[target.inputs[0].id]: payload.value};
    if (payload.hex && target.options.some(field => field.id === 'input_format' && field.choices?.includes('十六进制'))) {
      params.input_format = '十六进制';
    }
    Tessera.closeDialog(dialog);
    openTool(target.id, params);
  };
  Tessera.openDialog(dialog);
}

function flowchartHtml(steps, id = 'flowchart-title') {
  if (!steps?.length) return '';
  return `<section class="flowchart-section" aria-labelledby="${esc(id)}">
    <h2 class="ts-title-3" id="${esc(id)}">流程图</h2>
    <ol class="flowchart" role="list">${steps.map((step) => `<li>${esc(step)}</li>`).join('')}</ol>
  </section>`;
}

function lessonHeader(lesson) {
  if (!lesson) return '';
  const adjacent = (item, text) => item ? `<a class="ts-link" href="${toolHref(item.tool, item.id)}" title="${esc(item.title)}">${text}</a>` : '';
  if (lesson.knownIndex != null) return `<section class="lesson-info" data-section-id="${lesson.id}">
    <div><a class="ts-link" href="#/book/known">← 已知明文专题</a>
      <nav aria-label="相邻演示">${adjacent(lesson.prev, '上一个')}${adjacent(lesson.next, '下一个')}</nav></div>
    <h2>${esc(lesson.title)}</h2>
    <div class="md">${renderMarkdown(lesson.summary)}</div>
  </section>`;
  return `<section class="lesson-info" data-section-id="${lesson.id}">
    <div><a class="ts-link" href="#/book/${lesson.id}">← 教材目录</a>
      <span>第 ${lesson.page} 页</span>
      <nav aria-label="相邻小节">${adjacent(lesson.prev, '上一小节')}${adjacent(lesson.next, '下一小节')}</nav>
    </div>
    <h2>${lesson.id} ${esc(lesson.title)} · ${esc(lesson.action)}</h2>
    <p>${esc(lesson.hint)}</p>
    ${lesson.id === '0.4.1' ? '<a class="ts-link" href="#/python">打开 Python 工作台</a>' : ''}
  </section>`;
}

function renderTool(id, lesson) {
  const original = toolsById.get(id);
  const t = lesson?.knownIndex != null ? {...original, examples: [original.examples[lesson.knownIndex]]}
    : lesson ? {...original, chapter: lesson.id, examples: [{...original.examples?.[0], ...lesson.params}]} : original;
  if (!t) { view.innerHTML = `<div class="ts-empty"><h4 class="ts-empty-title">没有这个工具</h4><p class="ts-empty-text">${esc(id)}</p><a class="ts-button ts-pressable ts-state" href="#/">返回首页</a></div>`; Tessera.init(view); return; }
  setTitle(t.title);
  if (t.browser === 'qr') {
    const initial = pendingInput?.id === id ? pendingInput.params.file : null;
    pendingInput = null;
    renderQr(view, node => Tessera.init(node), () => recordTool(id), initial, lesson?.params);
    if (lesson) view.insertAdjacentHTML('afterbegin', lessonHeader(lesson));
    return;
  }
  if (t.browser === 'video') {
    const initial = pendingInput?.id === id ? pendingInput.params.file : null;
    pendingInput = null;
    routeCleanup = renderVideo(view, node => Tessera.init(node), () => recordTool(id), initial);
    return;
  }
  const prefix = 'f-' + t.id.replace(/\W/g, '-');
  const cat = manifest.categories[t.category];
  const related = study.scripts.filter(script => !script.course && script.tool === t.id && (!lesson?.id.startsWith('kpa-') || script.id === lesson.id));
  const knownTool = related.some(item => item.knownIndex != null);
  const showKnown = knownTool || ['modern.xor_single', 'modern.xor', 'classical.caesar', 'classical.affine',
    'classical.vigenere', 'classical.hill'].includes(id) || lesson?.id === '1.5.4';
  const chapter = t.chapter.split('～')[0].split('.').slice(0, 2).join('.');
  const topic = study.book.topics.find(item => item.id === chapter);
  view.innerHTML = `
    ${lessonHeader(lesson)}
    <section class="tool-head">
      <div class="ts-breadcrumb-lite ts-caption ts-secondary"><a class="ts-link" href="#/">工具</a> / ${esc(cat.title)}</div>
      <div class="tool-title-row"><h1 class="ts-title-1">${esc(t.title)}</h1>
        <button class="ts-button ts-sm ts-pressable ts-state" id="favorite" aria-pressed="${hasFavorite(id)}">${hasFavorite(id) ? '已收藏' : '收藏'}</button></div>
      <div class="ts-tiles tags">
        ${t.chapter ? `<span class="ts-tag ts-accent">教材 ${esc(t.chapter)}</span>` : ''}
        <span class="ts-tag ts-success"><i data-icon="check"></i>离线可用</span>
        <span class="ts-tag ts-pigment-lapis">Python</span>
      </div>
      <p class="ts-body ts-secondary">${esc(t.summary)}</p>
      <div class="tool-related">
        ${topic ? `<a class="ts-link" href="#/book/${chapter}">教材 ${chapter} · ${esc(topic.title)}</a>` : ''}
        ${related.map(item => `<a class="ts-link" href="#/scripts/${item.id}">代码 · ${esc(item.title)}</a>`).join('')}
        ${showKnown ? '<a class="ts-link" href="#/book/known">已知明文攻击 · 逐步演算</a>' : ''}
        ${related.some(item => item.demo) ? '<a class="ts-link" href="#/book/enum">爆破与枚举</a>' : ''}
      </div>
    </section>
    <div class="tool-layout">
      <section class="ts-card tool-form" id="tool-form">
        ${t.inputs.map((f) => fieldHtml(f, prefix)).join('')}
        ${t.options.length ? `<div class="options">${t.options.map((f) => fieldHtml(f, prefix)).join('')}</div>` : ''}
        <div class="ts-tiles actions">
          <button class="ts-button ts-primary ts-pressable ts-state" id="run"><i data-icon="play-fill"></i>运行</button>
          ${t.examples.length ? `<button class="ts-button ts-pressable ts-state" id="example"><i data-icon="lightbulb"></i>填入示例</button>` : ''}
          <button class="ts-button ts-text ts-pressable ts-state" id="clear">清空</button>
        </div>
        ${t.live ? '<p class="ts-caption ts-secondary">输入后自动计算</p>' : '<p class="ts-caption ts-secondary">填好参数后点击「运行」，也可以按 Ctrl / ⌘ + Enter</p>'}
      </section>
      <section class="ts-card tool-output" aria-live="polite">
        <div class="output-head"><span class="ts-title-3">结果</span><span class="ts-spacer"></span>
          <button class="ts-button ts-sm ts-pressable ts-state" id="pass-out" disabled>交给下一个工具</button>
          <button class="ts-button ts-sm ts-pressable ts-state" id="copy-out" disabled><i data-icon="copy"></i>复制结果</button></div>
        <div id="output"><div class="ts-empty compact"><p class="ts-empty-text">${t.live ? '在左侧输入内容' : '填好参数后点击“运行”'}</p></div></div>
      </section>
    </div>
    <section class="ts-card explain">
      <div class="ts-tabs" role="tablist" aria-label="讲解" id="explain-tabs">
        <button class="ts-tab" role="tab" aria-selected="true" aria-controls="p-principle" data-panel="p-principle">原理</button>
        ${t.traceWhen != null ? '<button class="ts-tab" role="tab" aria-controls="p-trace" data-panel="p-trace">逐步运行</button>' : ''}
        <button class="ts-tab" role="tab" aria-controls="p-source" data-panel="p-source">Python 代码</button>
      </div>
      <div class="panel" id="p-principle">
        ${flowchartHtml(t.flowchart)}
        <div class="md">${renderMarkdown(t.principle)}</div>
      </div>
      ${t.traceWhen != null ? '<div class="panel trace-panel" id="p-trace" hidden></div>' : ''}
      <div class="panel" id="p-source" hidden>
        <p class="ts-body-sm ts-secondary">这是工具实际运行的代码（模块 <code>${esc(t.module)}</code>）。可以复制到自己电脑上用 Python 3 运行，也可以在 Docker 环境中用 <code>ctfkit info ${esc(t.id)} --source</code> 查看。</p>
        ${inline && t.examples.length ? '<button class="ts-button ts-sm ts-pressable ts-state" id="tool-script">在脚本页试用示例</button>' : ''}
        <div id="source-box"><div class="ts-skeleton" style="height:240px"></div></div>
      </div>
    </section>`;
  Tessera.init(view);

  const form = $('#tool-form');
  if (id === 'classical.pigpen') mountPigpen(form, t);
  const tracePanel = $('#p-trace');
  if (tracePanel) {
    mountTrace(tracePanel, t, () => readParams(form, true), async (params) => {
      const ready = await python.ready;
      return ready.ok ? python.call({ type: 'trace', tool: t.id, params }) : ready;
    }, outputHtml);
    Tessera.init(tracePanel);
  }
  const out = $('#output');
  const copyBtn = $('#copy-out');
  const passBtn = $('#pass-out');
  let lastOutput = null;
  let timer = null;
  let running = 0;
  let morseAudio = null;
  function clearAudio() {
    if (!morseAudio) return;
    morseAudio.pause();
    URL.revokeObjectURL(morseAudio.src);
    morseAudio.remove();
    morseAudio = null;
  }
  routeCleanup = () => { clearTimeout(timer); ++running; clearAudio(); };
  $('#favorite').onclick = (event) => {
    const active = toggleFavorite(t.id);
    event.currentTarget.setAttribute('aria-pressed', active);
    event.currentTarget.textContent = active ? '已收藏' : '收藏';
  };
  $('#tool-script')?.addEventListener('click', () => {
    const params = JSON.stringify(t.examples[0]);
    scriptDraft = `import json\nfrom ctfkit.registry import run\n\nparams = json.loads(${JSON.stringify(params)})\nresult = run(${JSON.stringify(t.id)}, params)\nprint(json.dumps(result, ensure_ascii=False, indent=2))\n`;
    location.hash = '#/scripts';
  });

  updateVisibility(form);
  form.addEventListener('blur', (e) => {
    const input = e.target;
    if (input.dataset.kind !== 'number') return;
    const text = Tessera.toHalfWidth(input.value).trim();
    const value = Number(text);
    // 保留无效输入供核心库报错，避免步进器在失焦时四舍五入或夹到边界。
    if (!/^[+-]?\d+$/.test(text) || (input.min && value < Number(input.min)) || (input.max && value > Number(input.max))) {
      e.stopPropagation();
    }
  }, true);
  form.addEventListener('change', () => { updateVisibility(form); if (t.live) schedule(); });

  async function run() {
    clearTimeout(timer);
    clearAudio();
    const ticket = ++running;
    const params = readParams(form, true);
    lastOutput = null;
    copyBtn.disabled = true;
    passBtn.disabled = true;
    const slow = setTimeout(() => {
      if (ticket !== running || !form.isConnected) return;
      out.innerHTML = `<div class="running"><div class="ts-progress" data-indeterminate></div><p class="ts-body-sm">正在计算…</p>
        <button class="ts-button ts-sm ts-danger ts-pressable ts-state" id="stop">停止</button></div>`;
      Tessera.init(out);
      $('#stop', out)?.addEventListener('click', () => { python.restart(); watchStatus(); });
    }, 400);
    const ready = await python.ready;
    if (ticket !== running || !form.isConnected) { clearTimeout(slow); return; }
    if (!ready.ok) {
      clearTimeout(slow);
      out.innerHTML = `<div class="ts-banner" data-tone="danger"><i data-icon="error"></i><div class="ts-banner-body"><span class="ts-banner-title">Python 运行环境加载失败</span>
        ${esc(ready.error || '请重新打开工具包')}</div></div>`;
      Tessera.init(out);
      return;
    }
    const r = await python.call({ type: 'run', tool: t.id, params });
    clearTimeout(slow);
    if (ticket !== running || !form.isConnected) return;
    if (r.ok) {
      lastOutput = r.output;
      out.innerHTML = outputHtml(r.output);
      mountTableFilters(out);
      copyBtn.disabled = false;
      passBtn.disabled = !canChain(t) || !transferable(r.output);
      recordTool(t.id);
      if (t.id === 'encoding.morse' && params.mode === '编码' && r.output.type === 'text' && r.output.value) {
        try {
          morseAudio = new Audio(URL.createObjectURL(morseWav(r.output.value, params)));
          morseAudio.controls = true;
          morseAudio.setAttribute('aria-label', '播放摩斯音频');
          out.append(morseAudio);
        } catch (error) {
          const note = document.createElement('p');
          note.className = 'ts-caption ts-secondary';
          note.textContent = error.message;
          out.append(note);
        }
      }
    } else {
      lastOutput = null;
      copyBtn.disabled = true;
      out.innerHTML = `<div class="ts-banner" data-tone="${r.error === '已停止' ? 'warning' : 'danger'}"><i data-icon="${r.error === '已停止' ? 'info' : 'error'}"></i><div class="ts-banner-body">${esc(r.error)}</div></div>`;
    }
    Tessera.init(out);
  }

  function schedule() {
    clearTimeout(timer);
    clearAudio();
    ++running;
    lastOutput = null;
    copyBtn.disabled = true;
    passBtn.disabled = true;
    const p = readParams(form);
    const main = p[t.inputs[0].id];
    if (typeof main === 'string' && !main.trim()) {
      out.innerHTML = '<div class="ts-empty compact"><p class="ts-empty-text">在左侧输入内容</p></div>';
      return;
    }
    if (typeof main === 'string' && main.length > 1_000_000) {
      out.innerHTML = '<div class="ts-empty compact"><p class="ts-empty-text">输入超过 100 万字符，请点击“运行”</p></div>';
      return;
    }
    timer = setTimeout(run, 300);
  }

  if (t.live) form.querySelectorAll('textarea, input:not([type=radio]):not([type=checkbox])').forEach((el) => Tessera.onCommittedInput(el, schedule));
  // 文件上传：读入字节存为 base64，选好后自动运行
  form.querySelectorAll('[data-kind="file"]').forEach((el) => {
    el.addEventListener('files', async (e) => {
      const file = e.detail.files[0];
      if (!file) return;
      if (file.size > 60 * 1024 * 1024) { Tessera.toast('文件超过 60 MB，请在电脑上用 Docker 环境处理', { type: 'warning' }); return; }
      const nameEl = el.querySelector('.file-name');
      if (nameEl) nameEl.textContent = `${file.name}（${file.size} 字节）`;
      fileData.set(el, bytesToBase64(new Uint8Array(await file.arrayBuffer())));
      if (form.querySelectorAll('[data-kind="file"]').length === 1 || [...form.querySelectorAll('[data-kind="file"]')].every((f) => fileData.get(f))) run();
    });
  });
  $('#run').addEventListener('click', run);
  form.addEventListener('keydown', (e) => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); run(); } });
  $('#clear').addEventListener('click', () => {
    ++running;
    clearTimeout(timer);
    clearAudio();
    lastOutput = null;
    copyBtn.disabled = passBtn.disabled = true;
    for (const fld of t.inputs) {
      const el = form.querySelector(`[data-field="${fld.id}"]`);
      if (fld.type === 'file') {
        fileData.delete(el);
        el.querySelector('.file-name').textContent = '尚未选择文件';
      } else if (['text', 'string'].includes(fld.type)) el.value = '';
    }
    out.innerHTML = '<div class="ts-empty compact"><p class="ts-empty-text">输入已清空</p></div>';
    if (matchMedia('(pointer: fine)').matches) form.querySelector('textarea, input')?.focus({preventScroll: true});
  });
  let exIndex = 0;
  $('#example')?.addEventListener('click', () => {
    const defaults = Object.fromEntries([...t.inputs, ...t.options].map((f) => [f.id, f.default ?? '']));
    writeParams(form, { ...defaults, ...t.examples[exIndex % t.examples.length] });
    exIndex++;
    updateVisibility(form);
    run();
  });
  copyBtn.addEventListener('click', async () => {
    if (!lastOutput) return;
    try { await navigator.clipboard.writeText(outputText(lastOutput)); Tessera.toast('已复制', { type: 'success' }); }
    catch { Tessera.toast('浏览器不允许复制，请手动选择文字', { type: 'warning' }); }
  });
  passBtn.addEventListener('click', () => {
    const value = lastOutput && transferable(lastOutput);
    if (value) handoff(t.id, value);
  });

  // 讲解标签页
  let sourceLoaded = false;
  $('#explain-tabs').addEventListener('click', async (e) => {
    const tab = e.target.closest('[role="tab"]');
    if (!tab) return;
    view.querySelectorAll('.explain .panel').forEach((p) => { p.hidden = p.id !== tab.dataset.panel; });
    if (tab.dataset.panel === 'p-source' && !sourceLoaded) {
      sourceLoaded = true;
      const box = $('#source-box');
      const r = await python.call({ type: 'source', tool: t.id });
      if (!box.isConnected) return;
      box.innerHTML = r.ok ? `<div class="ts-code" data-lang="Python" data-lines><pre><code>${esc(r.source)}</code></pre></div>`
        : `<div class="ts-banner" data-tone="danger"><i data-icon="error"></i><div class="ts-banner-body">${esc(r.error)}</div></div>`;
      Tessera.init(box);
    }
  });

  if (lesson || pendingInput?.id === t.id || knownTool) {
    writeParams(form, !lesson && pendingInput?.id === t.id ? pendingInput.params : t.examples[0]);
    pendingInput = null;
    updateVisibility(form);
    run();
  }
}

// ------------------------------------------------------------------ 路由

function currentToolId() {
  const m = location.hash.match(/^#\/tool\/([^/]+)(?:\/(?:\d+\.\d+\.\d+|kpa-[a-z]+))?$/);
  if (!m) return null;
  let id;
  try { id = decodeURIComponent(m[1]); } catch (_) { return null; }
  if (toolsById.has(id)) return id;
  const href = toolHref(id);
  return manifest.tools.find(tool => toolHref(tool.id) === href)?.id ?? id;
}

function openTool(id, params) {
  pendingInput = {id, params};
  const hash = toolHref(id);
  if (location.hash === hash) route();
  else location.hash = hash;
}

function setTitle(title) {
  $('#page-title').textContent = title;
  document.title = title ? `${title} · CTFKit` : 'CTFKit · CTF 工具包';
  $('#back').hidden = !title;
  $('#mobile-brand').classList.toggle('has-back', !!title);
}

function route() {
  rememberView(view);
  routeCleanup?.();
  routeCleanup = null;
  const id = currentToolId();
  const selected = lessons.get(location.hash.split('/')[3]);
  const lesson = selected?.tool === id ? selected : null;
  if (id && toolsById.has(id)) {
    const href = toolHref(id, lesson?.id);
    if (location.hash !== href) {
      location.replace(href);
      return;
    }
  }
  const [, section, detail] = location.hash.split('/');
  const tabs = {courses: 'CryptoHack 课程', python: 'Python 工作台', learn: '学习', book: detail === 'enum' ? '爆破与枚举' : detail === 'known' ? '已知明文攻击' : '教材目录', scripts: '代码库', kali: 'Kali 指南', resources: '资源', profile: '我的'};
  const active = !id && Object.hasOwn(tabs, section) ? section : 'tools';
  document.querySelectorAll('[data-section]').forEach(link => {
    if (link.dataset.section === active) link.setAttribute('aria-current', 'page');
    else link.removeAttribute('aria-current');
  });
  if (id) renderTool(id, lesson);
  else if (Object.hasOwn(tabs, section)) {
    setTitle(tabs[section]);
    routeCleanup = renderStudy(view, section, detail, {
      tools: toolsById, data: study, licenses: inline?.licenses, runner: inline?.runner, flowchart: flowchartHtml, openTool,
      openPython: code => { scriptDraft = code; location.hash = '#/python'; },
      settings: () => Tessera.openDialog($('#settings')), init: node => Tessera.init(node),
    }, scriptDraft);
    scriptDraft = null;
    Tessera.init(view);
  } else renderHome();
  renderSidebar($('#side-search').value.trim());
  $('#mobile-more').toggleAttribute('data-active', ['learn', 'courses', 'kali', 'resources', 'profile'].includes(active));
  restoreView(view);
}

async function main() {
  Tessera.init();
  restoreAppearance();
  setupSettings();
  setupNavigation();
  watchStatus();
  try {
    if (inline) {
      manifest = inline.manifest;
      study = inline.study;
    } else {
      [manifest, study] = await Promise.all(['manifest.json', 'study.json'].map(async (path) => {
        const response = await fetch(path);
        if (!response.ok) throw new Error('读取 ' + path + ' 失败');
        return response.json();
      }));
    }
  } catch (e) {
    view.innerHTML = '<div class="ts-banner" data-tone="danger"><i data-icon="error"></i><div class="ts-banner-body">工具列表加载失败，请刷新页面。</div></div>';
    Tessera.init(view);
    return;
  }
  manifest.tools.push(qrTool, videoTool, {
    id: 'python', category: 'misc', title: 'Python 工作台', chapter: '0.4.1',
    summary: '编写和运行 Python 脚本，使用交互终端，读写文件并逐行回放变量。',
    keywords: ['py', 'python3', 'IDE', 'REPL', '解释器', '编程', '运行器', '代码编辑器', '调试'],
  });
  manifest.tools.forEach((t) => toolsById.set(t.id, t));
  for (const ordered of [study.book.topics.flatMap(topic => topic.sections), study.scripts.filter(item => item.knownIndex != null)]) {
    ordered.forEach((item, index) => lessons.set(item.id, {...item, prev: ordered[index-1], next: ordered[index+1]}));
  }
  const tag = 'v' + manifest.version;
  $('#version').textContent = tag;
  $('#version').href = 'https://github.com/DeepShawn/CTF/releases/tag/' + tag;
  $('#version-source').href = 'https://github.com/DeepShawn/CTF/tree/' + tag;
  Tessera.onCommittedInput($('#side-search'), (v) => renderSidebar(v.trim()));
  $('#back').addEventListener('click', () => { if (history.length > 1) history.back(); else location.hash = '#/'; });
  window.addEventListener('hashchange', route);
  route();
  if (!inline && 'serviceWorker' in navigator && location.protocol === 'https:') navigator.serviceWorker.register('sw.js').catch(() => {});
}

main();
