import {esc, renderMarkdown} from './md.js';
import {toolHref} from './routes.js';

const BTN = 'ts-button ts-sm ts-pressable ts-state';

function link(url, label) {
  return `<a class="${BTN}" href="${url}">${esc(label)}</a>`;
}

function heading(title, caption, url, action) {
  return `<header class="study-head book-head">
    <div><h1 class="ts-title-1">${esc(title)}</h1><p class="ts-secondary">${esc(caption)}</p></div>
    ${link(url, action)}
  </header>`;
}

function renderEnumeration(root, ctx) {
  const examples = ctx.data.scripts.filter(item => item.demo);
  const toolIds = new Set(examples.map(item => item.tool));
  root.innerHTML = heading('爆破与枚举', `${examples.length} 段独立代码 · ${toolIds.size} 个关联工具 · 全部可离线运行`, '#/book', '按教材目录查找') + `
    <section class="enum-intro">
      <h2 class="ts-title-3">第一次试，先看单字节 XOR</h2>
      <ol><li>点「运行示例」，工具会列出 256 个候选。</li>
        <li>在结果表中搜索 Hello，找到密钥 0x2a。</li>
        <li>打开「逐步运行」里的「运行当前输入」，对照每一步的字节和得分。</li></ol>
      <p>得分只帮助排序。没有已知片段时，需结合原始格式与上下文判断。</p>
    </section>
    <div class="library-filters">
      <div class="ts-input"><input id="enum-query" type="search" placeholder="搜索 XOR、栅栏、PNG、哈希…" aria-label="搜索枚举示例"></div>
      <span class="ts-caption ts-secondary" role="status" id="enum-count"></span>
    </div>
    <div class="enum-grid">${examples.map((item, index) => {
      const tool = ctx.tools.get(item.tool);
      return `<article class="ts-card enum-item">
        <div class="record-head"><span class="enum-number">${String(index + 1).padStart(2, '0')}</span>
          <a class="ts-link ts-caption" href="${toolHref(tool.id)}">${esc(tool.title)}</a></div>
        <h2 class="ts-title-3">${esc(item.title)}</h2>
        <div class="md">${renderMarkdown(item.summary)}</div>
        <div class="study-actions"><button class="${BTN} ts-primary" data-demo="${index}">运行示例</button>
          ${link('#/scripts/' + item.id, '查看代码')}</div>
      </article>`;
    }).join('')}</div>
    <aside class="ts-card study-panel enum-note"><h2 class="ts-title-3">口令、哈希与压缩包</h2>
      <p>用固定卡片模型观察短摘要碰撞，用脱敏记录分析登录异常，用 ZIP 文件头复核加密声明。下列入口提供结构检查与防护讲解。</p>
      <div class="study-actions">${link('#/book/1.5', '1.5 压缩包')}${link('#/book/3.4', '3.4 哈希函数')}${link('#/book/4.2', '4.2 认证防护')}</div>
    </aside>`;
  const cards = [...root.querySelectorAll('.enum-item')];
  const search = root.querySelector('#enum-query');
  function update() {
    const query = search.value.trim().toLowerCase();
    let count = 0;
    for (const card of cards) {
      card.hidden = !card.textContent.toLowerCase().includes(query);
      if (!card.hidden) count++;
    }
    root.querySelector('#enum-count').textContent = count ? `显示 ${count} 项` : '没有匹配的示例';
  }
  search.addEventListener('input', update);
  update();
  root.querySelectorAll('[data-demo]').forEach(btn => {
    btn.onclick = () => {
      const item = examples[Number(btn.dataset.demo)];
      const first = ctx.tools.get(item.tool).examples[0];
      ctx.openTool(item.tool, {...first, ...item.demo});
    };
  });
}

export function renderBook(root, ctx, detail) {
  if (detail === 'enum') return renderEnumeration(root, ctx);
  const {chapters, topics} = ctx.data.book;
  const snippets = new Map(ctx.data.scripts.map(item => [item.id, item]));
  const subCount = topics.reduce((count, t) => count + t.sections.length, 0);
  const selected = /^[0-8]$/.test(detail) ? detail : '';
  const initial = /^[0-8]\.\d+(\.\d+)?$/.test(detail) ? detail : '';
  root.innerHTML = heading('教材目录', `第 0～8 章 · ${topics.length} 节 · ${subCount} 个下级条目。点开任意一节，查看对应的讲解、工具与代码。`, '#/book/enum', '爆破与枚举') + `
    <div class="book-bar">
      <div class="library-filters">
        <div class="ts-input"><input id="book-query" type="search" aria-label="搜索教材目录" placeholder="查小节 3.2.2、页码 186 或关键词 XOR" value="${initial}"></div>
        <span id="book-count" role="status" class="ts-caption ts-secondary"></span>
        <button type="button" class="${BTN} ts-text" id="book-reset">重置</button>
      </div>
      <div class="book-chapters" aria-label="按章筛选">
        ${['全部章节', ...chapters].map((title, i) => `<button type="button" class="${BTN}" data-chapter="${i ? i - 1 : ''}">
          ${i ? `<span>${i - 1}</span>` : ''}${esc(title)}</button>`).join('')}
      </div>
    </div>
    <div id="book-results"></div>`;
  const search = root.querySelector('#book-query');
  let chapter = selected;
  const sectionName = item => `${item.id} ${item.title}`;
  function subsection(t, item, hits) {
    const tool = t.tools.map(key => ctx.tools.get(key)).find(entry =>
      entry.chapter === item.id ||
        (entry.id === 'modern.block' && ['3.2.5', '3.2.6', '3.2.8'].includes(item.id)) ||
        (entry.id === 'forensics.documents' && ['2.4.1', '2.4.2'].includes(item.id)));
    const label = esc(sectionName(item));
    const name = tool ? `<a class="ts-link" href="${toolHref(tool.id)}" title="${esc(tool.title)}">${label} ↗</a>` : label;
    return `<li${hits(item) ? ' class="book-match"' : ''}><span>${name}</span><span>${item.page} 页</span></li>`;
  }
  const searchTexts = topics.map(t => [chapters[Number(t.id[0])], t.title, t.note, t.kind,
    ...t.sections.map(item => item.title), ...t.tools.map(k => ctx.tools.get(k).title),
    ...t.scripts.map(k => snippets.get(k).title)].join(' ').toLowerCase());

  function update() {
    const q = search.value.trim().toLowerCase();
    const page = q.match(/^(?:p\.?\s*|第\s*)?(\d{1,3})\s*页?$/);
    const number = /^\d+\.\d+(\.\d+)?$/.test(q);
    const hits = item => page ? item.page === Number(page[1]) :
      number ? item.id === q : !!q && item.title.toLowerCase().includes(q);
    const filtered = topics.filter((t, i) => {
      if (chapter && t.id[0] !== chapter) return false;
      if (number || page) return hits(t) || t.sections.some(hits);
      return q.split(/\s+/).every(word => searchTexts[i].includes(word));
    });
    root.querySelectorAll('[data-chapter]').forEach(btn => {
      btn.setAttribute('aria-pressed', String(btn.dataset.chapter === chapter));
    });
    root.querySelector('#book-count').textContent = filtered.length ? `显示 ${filtered.length} 节` : '没有找到匹配的章节';
    const results = root.querySelector('#book-results');
    results.innerHTML = chapters.map((title, chapterIndex) => {
      const group = filtered.filter(t => Number(t.id[0]) === chapterIndex);
      if (!group.length) return '';
      return `<section class="book-section"><h2 class="ts-title-3">第 ${chapterIndex} 章　${esc(title)}</h2>
        ${group.map(t => {
          const open = filtered.length === 1 || (q && filtered.length <= 4);
          return `<details class="book-topic"${open ? ' open' : ''}>
            <summary><span class="book-id">${t.id}</span><strong>${esc(t.title)}</strong>
              <span class="ts-tag">${esc(t.kind)}</span><span class="book-page">${t.page} 页</span></summary>
            <div class="book-detail">
              <p>${esc(t.note)}</p>
              ${t.sections.length ? `<ul class="book-sections">${t.sections.map(item => subsection(t, item, hits)).join('')}</ul>` : ''}
              ${t.tools.length ? `<h3 class="ts-caption ts-secondary">本节相关工具</h3><div class="study-actions">${t.tools
                .map(k => link(toolHref(k), ctx.tools.get(k).title)).join('')}</div>` : ''}
              ${t.scripts.length ? `<h3 class="ts-caption ts-secondary">Python 代码</h3><div class="book-code">${t.scripts
                .map(k => `<a class="ts-link" href="#/scripts/${k}">${esc(snippets.get(k).title)}</a>`).join('')}</div>` : ''}
            </div>
          </details>`;
        }).join('')}</section>`;
    }).join('') || '<p class="ts-secondary">试试章节号、起始页，或重置筛选条件。</p>';
  }
  root.querySelectorAll('[data-chapter]').forEach(btn => {
    btn.onclick = () => {
      chapter = btn.dataset.chapter;
      search.value = '';
      update();
    };
  });
  root.querySelector('#book-reset').onclick = () => {
    chapter = '';
    search.value = '';
    update();
    search.focus();
  };
  search.addEventListener('input', update);
  update();
}
