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
    <div class="study-actions book-special">${link('#/book/known', '有已知明文时，按字节或字母推导 →')}</div>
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

function renderKnown(root, ctx) {
  const items = ctx.data.scripts.filter(item => item.knownIndex != null);
  root.innerHTML = heading('已知明文攻击', '用已知的一段文字与对应密文，推导教学密码的参数。每个演示都可以修改输入、逐步运行和保存步骤截图。', '#/book/3', '密码学目录') + `
    <section class="enum-intro known-intro">
      <div>
      <h2 class="ts-title-3">同一段密文，为什么会有两种结果？</h2>
      <p>密文的前 3 个字节是 62 4f 46，已知明文是 Hel。</p>
      <div class="known-sample" aria-label="开头三个字节的异或演算">
        <span>明文字节<strong>48 65 6c</strong></span><b>⊕</b>
        <span>密文字节<strong>62 4f 46</strong></span><b>=</b>
        <span>密钥流<strong>2a 2a 2a</strong></span>
      </div>
      <ol>
        <li>运行第一个演示。没有重复假设时，只能确定 Hel□□。</li>
        <li>运行第二个演示。假设每个位置都用 2a，才能推算出 Hello。</li>
        <li>回代验证已有字节，再用独立片段核对推算部分。</li>
      </ol>
      <p>这些规律适用于下面列出的教学密码。它们不能直接恢复 AES 密钥或压缩包口令。</p>
      </div>
      <div class="known-lab">
        <div role="group" aria-label="选择密钥流假设">
          <button data-period="0" aria-pressed="true">不假设重复</button>
          <button data-period="1" aria-pressed="false">重复 1 字节</button>
        </div>
        <table aria-label="逐字节推导"><tbody id="known-bytes"></tbody></table>
        <p id="known-caption" aria-live="polite"></p>
        <a id="known-open" class="ts-link" href="#/book/known">打开演算，修改输入 →</a>
      </div>
    </section>
    <div class="enum-grid known-grid">${items.map((item, index) => `<article class="ts-card enum-item">
      <div class="record-head"><span class="enum-number">0${index + 1}</span>
        <span class="ts-caption ts-secondary">${index < 3 ? '字节运算' : '字母运算'}</span></div>
      <h2 class="ts-title-3">${esc(item.title)}</h2>
      <div class="md">${renderMarkdown(item.summary)}</div>
      <div class="study-actions"><a class="${BTN} ts-primary" data-known="${item.id}" href="${toolHref(item.tool, item.id)}">运行演示</a>
        ${link('#/scripts/' + item.id, '查看代码')}</div>
    </article>`).join('')}</div>`;

  const switches = root.querySelectorAll('[data-period]');
  function illustrate(period) {
    const item = items.find(s => s.id === (period ? 'kpa-single' : 'kpa-xor'));
    const params = ctx.tools.get(item.tool).examples[item.knownIndex];
    const cipher = params.text.split(' ').map(v => parseInt(v, 16));
    const given = new TextEncoder().encode(params.plain);
    const observed = Array.from(given, (byte, i) => byte ^ cipher[i]);
    const key = cipher.map((_, i) => observed[period ? i % period : i]);
    const plain = cipher.map((c, i) => key[i] == null ? '□' : String.fromCharCode(c ^ key[i]));
    const hex = byte => byte == null ? '??' : byte.toString(16).padStart(2, '0');
    const row = (label, values) => `<tr><th scope="row">${label}</th>${values.map((v, i) =>
      `<td class="${i >= given.length ? 'inferred' : ''}">${esc(String(v))}</td>`).join('')}</tr>`;
    root.querySelector('#known-bytes').innerHTML = row('位置', cipher.map((_, i) => i)) + row('密文', cipher.map(hex))
      + row('密钥流', key.map(hex)) + row('明文', plain);
    root.querySelector('#known-caption').textContent = plain.join('') + (period ? ' · 后两位由周期推算' : ' · 后两位仍未知');
    root.querySelector('#known-open').href = toolHref(item.tool, item.id);
    switches.forEach(button => button.setAttribute('aria-pressed', String(Number(button.dataset.period) === period)));
  }
  switches.forEach(button => button.onclick = () => illustrate(Number(button.dataset.period)));
  illustrate(0);
}

export function renderBook(root, ctx, detail) {
  if (detail === 'known') return renderKnown(root, ctx);
  if (detail === 'enum') return renderEnumeration(root, ctx);
  const {chapters, topics} = ctx.data.book;
  const snippets = new Map(ctx.data.scripts.map(item => [item.id, item]));
  const subCount = topics.reduce((count, t) => count + t.sections.length, 0);
  const selected = /^[0-8]$/.test(detail) ? detail : '';
  const initial = /^[0-8]\.\d+(\.\d+)?$/.test(detail) ? detail : '';
  root.innerHTML = heading('教材目录', `第 0～8 章 · ${topics.length} 节 · ${subCount} 个小节均可直接运行。展开一节，点小标题载入样本和参数。`, '#/book/enum', '爆破与枚举') + `
    <div class="study-actions book-special">${link('#/book/known', '已知明文攻击 · 7 个演示 →')}</div>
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
  const sectionText = item => [item.title, item.action, item.hint, ctx.tools.get(item.tool).title].join(' ').toLowerCase();
  function subsection(item, hits) {
    const tool = ctx.tools.get(item.tool);
    return `<li${hits(item) ? ' class="book-match"' : ''}>
      <a class="section-run" href="${toolHref(tool.id, item.id)}" data-lesson="${item.id}" title="${esc(item.hint)}">
        <strong>${esc(sectionName(item))}</strong><small>${item.page} 页</small>
        <span>${esc(item.action)} <b aria-hidden="true">→</b></span>
        <small>${esc(tool.title)}</small>
      </a></li>`;
  }
  const searchTexts = topics.map(t => [chapters[Number(t.id[0])], t.title, t.note, t.kind,
    ...t.sections.map(sectionText), ...t.tools.map(k => ctx.tools.get(k).title),
    ...t.scripts.map(k => snippets.get(k).title)].join(' ').toLowerCase());

  function update() {
    const q = search.value.trim().toLowerCase();
    const page = q.match(/^(?:p\.?\s*|第\s*)?(\d{1,3})\s*页?$/);
    const number = /^\d+\.\d+(\.\d+)?$/.test(q);
    const hits = item => page ? item.page === Number(page[1]) :
      number ? item.id === q : !!q && (item.tool ? sectionText(item) : item.title.toLowerCase()).includes(q);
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
              ${t.sections.length ? `<ul class="book-sections">${t.sections.map(item => subsection(item, hits)).join('')}</ul>` : ''}
              ${t.tools.length ? `<h3 class="ts-caption ts-secondary">本节相关工具</h3><div class="study-actions">${t.tools
                .map(k => link(toolHref(k), ctx.tools.get(k).title)).join('')}</div>` : ''}
              ${t.scripts.length ? `<h3 class="ts-caption ts-secondary">Python 代码</h3><div class="book-code">${t.scripts
                .map(k => `<a class="ts-link" href="#/${snippets.get(k).course ? 'courses' : 'scripts'}/${k}">${esc(snippets.get(k).title)}</a>`).join('')}</div>` : ''}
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
    if (matchMedia('(pointer: fine)').matches) search.focus({preventScroll: true});
  };
  search.addEventListener('input', update);
  update();
}
