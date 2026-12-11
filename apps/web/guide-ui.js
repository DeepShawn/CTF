import { esc, renderMarkdown } from './md.js';

export function filters(items, label) {
  const groups = [...new Set(items.map(item => item.group))];
  return `<div class="library-filters">
    <div class="ts-input"><input type="search" data-filter-text aria-label="${esc(label)}" placeholder="${esc(label)}"></div>
    <div class="ts-input ts-select"><select aria-label="筛选类别" data-filter-group><option value="">所有类别</option>
      ${groups.map(group => `<option>${esc(group)}</option>`).join('')}</select></div>
    <span class="ts-caption ts-secondary" data-filter-count role="status"></span>
  </div>`;
}

export function bindFilters(root) {
  const text = root.querySelector('[data-filter-text]');
  const group = root.querySelector('[data-filter-group]');
  const count = root.querySelector('[data-filter-count]');
  const rows = [...root.querySelectorAll('[data-catalog-group]')];
  function update() {
    const words = text.value.toLowerCase().trim().split(/\s+/);
    let visible = 0;
    for (const row of rows) {
      const groupMatch = !group.value || row.dataset.catalogGroup === group.value;
      row.hidden = !groupMatch || !words.every(word => row.textContent.toLowerCase().includes(word));
      if (!row.hidden) visible++;
    }
    count.textContent = visible ? `显示 ${visible} 项` : '没有匹配的结果';
  }
  text.addEventListener('input', update);
  group.addEventListener('change', update);
  update();
}

export function renderResources(root, data) {
  const all = data.resources;
  root.innerHTML = `<header class="study-head"><h1 class="ts-title-1">参赛与学习资源</h1>
    <p class="ts-secondary">按学术大纲整理了 ${all.length} 个公开入口。核查日期 ${esc(data.resourceChecked)}。</p></header>
    ${filters(all, '搜索平台')}
    <div class="tool-grid catalog-grid">${all.map(item => `<article class="ts-card study-panel" data-catalog-group="${esc(item.group)}">
      <div class="record-head"><h2 class="ts-title-3">${esc(item.title)}</h2><span class="ts-tag">${esc(item.status)}</span></div>
      <div class="md">${renderMarkdown(item.summary)}</div>
      <a class="ts-link" href="${esc(item.url)}" target="_blank" rel="noopener noreferrer">打开${esc(item.title)}</a>
    </article>`).join('')}</div>`;
  bindFilters(root);
}

export function renderKali(root, guides) {
  root.innerHTML = `<header class="study-head"><h1 class="ts-title-1">Kali Linux 工具指南</h1>
    <p class="ts-secondary">用自己的文件副本或已保存的抓包操作。从输入、参数和预期输出逐项核对。</p></header>
    <section class="ts-card study-panel guide-intro"><h2 class="ts-title-3">第一次打开终端</h2>
      <p>终端默认从当前目录查找文件。先输入 <code>pwd</code> 看当前位置，再用 <code>ls -l</code> 确认文件名。把指南里的 <code>sample</code> 文件名换成你的副本名称。</p>
      <p>提示 <code>command not found</code> 时说明当前系统找不到该命令。可用 <code>apt search 工具名</code> 查找 Kali 软件包。</p>
    </section>
    ${filters(guides, '搜索命令或用途')}
    <div class="study-cards">${guides.map(item => `<details class="ts-card guide-card" data-catalog-group="${esc(item.group)}">
      <summary><span class="ts-title-3">${esc(item.title)}</span><span class="ts-secondary">${esc(item.summary)}</span></summary>
      <div class="study-panel guide-body">
        <div class="md"><h3 class="ts-title-3">准备输入</h3>${renderMarkdown(item.input)}</div>
        <div class="guide-command"><div class="ts-code" data-lang="${item.id === 'wireshark' ? '界面步骤' : '终端'}"><pre><code>${esc(item.code)}</code></pre></div>
          <button class="ts-button ts-sm ts-pressable ts-state" data-copy-command>复制${item.id === 'wireshark' ? '步骤' : '命令'}</button><span class="ts-caption" role="status"></span></div>
        <dl class="guide-options">${item.options.map(([name, reason]) => `<div><dt><code>${esc(name)}</code></dt><dd class="md">${renderMarkdown(reason)}</dd></div>`).join('')}</dl>
        <div class="md"><h3 class="ts-title-3">如何读结果</h3>${renderMarkdown(item.expected)}</div>
        <div class="md"><h3 class="ts-title-3">遇到问题时</h3>${renderMarkdown(item.help)}</div>
        <a href="${esc(item.source)}" class="ts-link" target="_blank" rel="noopener noreferrer">工具手册</a>
      </div>
    </details>`).join('')}</div>`;
  bindFilters(root);
  root.querySelectorAll('[data-copy-command]').forEach(button => button.onclick = async () => {
    const panel = button.closest('.guide-command');
    const status = panel.querySelector('[role="status"]');
    try {
      await navigator.clipboard.writeText(panel.querySelector('code').textContent);
      status.textContent = '已复制';
    } catch (_) { status.textContent = '请选中上方文字后复制'; }
  });
}
