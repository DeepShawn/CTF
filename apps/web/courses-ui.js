import {esc} from './md.js';
import {toolHref} from './routes.js';
import {Python} from './runtime.js';
import {saveStep} from './trace.js';
import {readStored, writeStored} from './storage.js';

const KEY = 'ctfkit:course-progress';
const BTN = 'ts-button ts-sm ts-pressable ts-state';
const url = id => '#/courses/' + id;
const count = (ids, done) => ids.filter(id => done.has(id)).length;
const two = n => String(n).padStart(2, '0');

function directory(root, ctx, scripts, done) {
  const courses = ctx.data.courses;
  const all = [...scripts.values()];
  const home = readStored('ctfkit:last-course', '');
  const next = scripts.get(home) || all.find(s => !done.has(s.id)) || all[0];
  const nextTitle = courses.find(c => c.id === next.course).title;
  const total = count([...scripts.keys()], done);
  const percent = Math.round(100 * total / all.length);
  const symbols = ['⊕', '≡', '▦', 'gᵃ', 'P+Q'];
  root.innerHTML = `<div class="ch">
    <section class="ch-hero">
      <div><span class="ch-kicker">密码学 · ${courses.length} 门课程 / ${all.length} 节</span>
        <h1>CryptoHack <span>学习手册</span></h1>
        <p>按官方目录查找，跟着中文讲解运行原创示例。每节都能离线查看变量、改代码和核对结果。</p>
        <a class="ch-continue" href="${url(next.id)}">${scripts.has(home) ? '继续' : '从这里开始'} · ${esc(nextTitle)} ${esc(next.title.slice(0,2))} <span>→</span></a>
      </div>
      <div class="ch-meter" style="--progress:${percent}%">
        <div><strong>${total}<small> / ${all.length}</small></strong>已学会</div>
      </div>
    </section>
    <div class="ch-find">
      <div class="ts-input"><input type="search" data-filter-text aria-label="查找课程" placeholder="搜英文短标题、中文知识点或算法，如 XOR"></div>
      <select class="ch-scope" aria-label="学习状态" data-filter-group>
        <option value="">全部进度</option><option value="todo">未学会</option><option value="done">已学会</option>
      </select>
      <button class="${BTN}" id="ch-download">下载代码与讲解 ZIP</button>
    </div>
    <nav class="ch-tracks" aria-label="选择一门课">
      <button data-chapter="" aria-pressed="true">全部</button>
      ${courses.map((c,i) => `<button data-chapter="${c.id}" aria-pressed="false">${esc(c.title)} <small>${count(c.ids,done)}/${c.ids.length}</small></button>`).join('')}
    </nav>
    <div class="ch-count ts-secondary ts-caption" role="status"></div>
    ${courses.map((course, i) => `<section class="ch-track ts-card" data-track="${course.id}">
      <header>
        <div class="ch-symbol" aria-hidden="true">${symbols[i]}</div>
        <div><h2>${esc(course.title)} <span>${esc(course.level)}</span></h2>
        <div class="ts-caption ts-secondary">${esc(course.english)}</div></div>
        <div class="ch-score">${count(course.ids,done)} / ${course.ids.length}
          <progress value="${count(course.ids,done)}" max="${course.ids.length}" aria-label="${esc(course.title)}学习进度"></progress>
        </div>
      </header>
      <p>${esc(course.summary)}</p>
      <div class="ch-list">${course.ids.map((id,n) => {
        const s = scripts.get(id);
        return `<a data-course-link="${id}" href="${url(id)}" ${done.has(id) ? 'data-complete' : ''}>
          <b>${two(n+1)}</b><span>${esc(s.title.slice(5))}<small lang="en">${esc(s.original)}</small></span>
          ${done.has(id) ? '<i aria-label="已学会">✓</i>' : '<i aria-hidden="true">›</i>'}
        </a>`;
      }).join('')}</div>
    </section>`).join('')}
    <div class="ch-empty" hidden><p>没有匹配的课次。试试短一点的关键词，或重置筛选条件。</p><button class="${BTN}">重置筛选</button></div>
    <p class="ts-caption ts-secondary">英文课名和顺序按 2026 年 12 月 12 日公开课程目录整理。讲解及样本由 CTFKit 独立编写。进度只保存在本机，与平台账号相互独立。</p>
  </div>`;
  const search = root.querySelector('[data-filter-text]');
  const status = root.querySelector('[data-filter-group]');
  const buttons = root.querySelectorAll('[data-chapter]');
  const normalize = s => s.toLowerCase().replace(/['’]/g, '');
  const entries = [...root.querySelectorAll('[data-course-link]')].map(link => {
    const s = scripts.get(link.dataset.courseLink);
    const course = courses.find(c => c.id === s.course);
    const words = [s.title, s.original, s.id, s.summary, s.reading, course.title, course.english].join(' ');
    return {link, s, words: normalize(words)};
  });
  let track = '';
  function apply() {
    const tokens = normalize(search.value.trim()).split(/\s+/);
    let matched = 0;
    for (const {link,s,words} of entries) {
      link.hidden = !!((track && track !== s.course) ||
        (status.value && done.has(s.id) !== (status.value === 'done')) ||
        !tokens.every(t => words.includes(t)));
      if (!link.hidden) matched++;
    }
    for (const group of root.querySelectorAll('.ch-track')) group.hidden = !group.querySelector('a:not([hidden])');
    for (const btn of buttons) btn.setAttribute('aria-pressed', String(btn.dataset.chapter === track));
    root.querySelector('.ch-count').textContent = `显示 ${matched} / ${all.length} 节`;
    root.querySelector('.ch-empty').hidden = matched > 0;
  }
  search.oninput = status.onchange = apply;
  for (const button of buttons) button.onclick = () => { track = button.dataset.chapter; apply(); };
  root.querySelector('.ch-empty button').onclick = () => { search.value = status.value = track = ''; apply(); };
  root.querySelector('#ch-download').onclick = ctx.downloadScripts;
  apply();
}

function replay(root, item) {
  const frames = item.frames;
  const source = (item.example || item.code).split('\n');
  const $ = name => root.querySelector('#ch-' + name);
  const slider = $('slider');
  let i = 0;
  function current() {
    const frame = frames[i];
    return {title: `第 ${frame.line} 行执行后`, algorithm: source[frame.line - 1].trim(), variables: frame.variables};
  }
  function show(index) {
    i = Math.min(frames.length - 1, Math.max(0, index));
    const frame = current();
    slider.value = i;
    $('counter').textContent = `${i+1} / ${frames.length}`;
    const code = root.querySelector('.ch-code');
    code.querySelector('[aria-current]')?.removeAttribute('aria-current');
    const row = code.children[frames[i].line-1];
    row.setAttribute('aria-current', 'step');
    const top = row.offsetTop - code.scrollTop;
    if (top < 0 || top + row.offsetHeight > code.clientHeight) {
      code.scrollTop = row.offsetTop - code.clientHeight / 3;
    }
    $('line').textContent = frame.title;
    $('active').textContent = frame.algorithm;
    $('values').innerHTML = frame.variables.map(([k,v]) => `<div><dt>${esc(k)}</dt><dd>${esc(v)}</dd></div>`).join('');
    $('prev').disabled = i === 0;
    $('next').disabled = i === frames.length-1;
    $('print').disabled = i === frames.length-1;
  }
  slider.oninput = () => show(Number(slider.value));
  $('prev').onclick = () => show(i-1);
  $('next').onclick = () => show(i+1);
  $('print').onclick = () => {
    const n = frames.findIndex((f,n) => n > i && f.variables.some(([k]) => k === '输出'));
    show(n < 0 ? frames.length-1 : n);
  };
  $('save').onclick = () => saveStep($('frame'), item, current(), i, frames.length);
  show(0);
}

function runner(root, item) {
  const status = root.querySelector('#ch-status');
  const output = root.querySelector('#ch-output');
  const run = root.querySelector('#ch-run');
  let worker, timer;
  function close() {
    clearTimeout(timer);
    worker?.close('结束');
    worker = null;
    run.disabled = false;
  }
  run.onclick = async () => {
    run.disabled = true;
    status.textContent = '正在启动本地 Python…';
    output.textContent = '';
    try {
      const task = worker = new Python('script');
      timer = setTimeout(() => { status.textContent = '运行超时，请重试'; close(); }, 30000);
      const ready = await task.ready;
      if (worker !== task) return;
      if (!ready.ok) throw new Error(ready.error);
      const result = await task.call({type:'script', params:{text:item.code}});
      if (worker !== task) return;
      output.textContent = [result.output, result.error].filter(Boolean).join('\n').trimEnd();
      status.textContent = result.ok ? (output.textContent === item.expected ? '已运行 · 与预期一致' : '已运行 · 请对照预期输出') : '运行出错';
      close();
    } catch (e) {
      if (!root.contains(status)) return;
      status.textContent = e.message;
      close();
    }
  };
  return close;
}

export function renderCourses(root, ctx, detail) {
  const scripts = new Map(ctx.data.scripts.filter(s => s.course).map(s => [s.id, s]));
  const saved = readStored(KEY, []);
  const done = new Set(Array.isArray(saved) ? saved.filter(k => scripts.has(k)) : []);
  const item = scripts.get(detail);
  if (!item) return directory(root, ctx, scripts, done);
  const course = ctx.data.courses.find(c => c.id === item.course);
  const sequence = [...scripts.keys()];
  const n = sequence.indexOf(item.id);
  const neighbor = (id, label) => id ? `<a class="${BTN}" href="${url(id)}" title="${esc(scripts.get(id).original)}">${label}</a>` : '';
  const example = item.example || item.code.trimEnd();
  const tool = ctx.tools.get(item.tool);
  writeStored('ctfkit:last-course', item.id);
  root.innerHTML = `<article class="ch ch-lesson" data-lesson-key="${item.id}">
    <nav class="ch-crumb"><a class="ts-link" href="#/courses">← 课程目录</a><span>${esc(course.title)} · ${course.ids.indexOf(item.id)+1} / ${course.ids.length}</span></nav>
    <header class="ch-lead">
      <div class="ch-kicker" lang="en">${esc(course.english)} / ${esc(item.original)}</div>
      <h1>${esc(item.title)}</h1><p>${esc(item.summary)}</p>
      <ol aria-label="算法流程">${item.flow.map((s,i) => `<li><b>${i+1}</b> ${esc(s)}</li>`).join('')}</ol>
    </header>
    <div class="ch-columns">
      <section class="ch-panel ts-card">
        <h2>示例代码 <small>Python 3</small></h2>
        ${item.example ? `<details><summary>展开内置辅助代码</summary><pre>${esc(item.code.slice(0, -example.length-1).trimEnd())}</pre></details>` : ''}
        <pre class="ch-code" aria-label="本课示例">${example.split('\n').map((s,i) => `<span data-ln="${i+1}">${esc(s)}</span>`).join('')}</pre>
        <div class="study-actions"><button class="${BTN} ts-primary" id="ch-run">运行示例</button>
        <a class="${BTN}" href="#/scripts/${item.id}">编辑与下载</a>
        <button class="${BTN}" id="ch-python">送到 Python 工作台</button></div>
        <div class="ts-caption ts-secondary" id="ch-status" role="status">点击运行，在本机执行完整代码。</div>
        <pre id="ch-output"></pre>
        <details><summary>对照预期输出</summary><pre id="ch-expected">${esc(item.expected)}</pre></details>
      </section>
      <div class="ch-right">
        <section class="ch-panel ts-card" id="ch-frame">
          <h2>逐步回放 <small id="ch-counter"></small></h2>
          <p class="ch-note">记录原示例中每次变化的变量和输出。行号对应本课主代码，修改后可在工作台逐步运行。</p>
          <input id="ch-slider" aria-label="选择演算步骤" type="range" min="0" max="${item.frames.length-1}" value="0">
          <div class="study-actions"><button id="ch-prev" class="${BTN}">上一步</button><button id="ch-next" class="${BTN} ts-primary">下一步</button><button id="ch-print" class="${BTN}">下个输出</button></div>
          <div class="ch-live" aria-live="polite"><span id="ch-line"></span><pre id="ch-active"></pre><dl id="ch-values"></dl></div>
          <button id="ch-save" class="${BTN}">保存本步截图</button>
        </section>
        <section class="ch-panel ts-card ch-read"><h2>怎么看结果</h2><p>${esc(item.reading)}</p>
          <h2>自己改一处</h2><p>${esc(item.change)}</p>
          <div class="study-actions">${tool ? `<a class="ts-link" href="${toolHref(tool.id)}">相关工具 · ${esc(tool.title)}</a>` : ''}
            <a class="ts-link" href="#/book/${item.topic}">教材 ${item.topic}</a></div>
        </section>
      </div>
    </div>
    <nav class="ch-end">${neighbor(sequence[n-1], '← 上一节')}
      <button class="${BTN}" id="ch-done" aria-pressed="false"></button>
      ${neighbor(sequence[n+1], '下一节 →') || '<a class="ts-link" href="#/courses">回目录</a>'}
    </nav>
  </article>`;
  const complete = root.querySelector('#ch-done');
  function paint() {
    complete.textContent = done.has(item.id) ? '✓ 已学会' : '标为学会';
    complete.setAttribute('aria-pressed', String(done.has(item.id)));
  }
  complete.onclick = () => {
    if (done.has(item.id)) done.delete(item.id);
    else done.add(item.id);
    writeStored(KEY, [...done]);
    paint();
  };
  paint();
  root.querySelector('#ch-python').onclick = () => ctx.openPython(item.code);
  replay(root, item);
  return runner(root, item);
}
