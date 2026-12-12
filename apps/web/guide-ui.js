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

export function renderKali(root, guides, downloadSamples) {
  root.innerHTML = `<header class="study-head"><h1 class="ts-title-1">Kali Linux 工具指南</h1>
    <p class="ts-secondary">${guides.length} 项离线手册。展开任意工具即可查看命令、参数、输出示例和排错方法。</p></header>
    <section class="ts-card study-panel guide-intro"><h2 class="ts-title-3">用内置样本跟着操作</h2>
      <ol>
        <li>保存并解压示例文件 ZIP，在终端进入 <code>ctfkit-samples</code> 目录。</li>
        <li>用 <code>pwd</code> 确认所在目录，再用 <code>ls</code> 核对文件名。</li>
        <li>按手册检查命令是否已安装。复制示例命令运行，再和输出示例对照。</li>
      </ol>
      <div class="study-actions"><button id="guide-archive" class="ts-button ts-pressable ts-state">保存手册示例文件 ZIP</button></div>
    </section>
    ${filters(guides, '搜索命令或用途')}
    <div class="study-cards">${guides.map(item => `<details class="ts-card guide-card" data-catalog-group="${esc(item.group)}">
      <summary><span class="ts-title-3">${esc(item.title)}</span><span class="ts-secondary">${esc(item.summary)}</span></summary>
      <div class="study-panel guide-body">
        <section class="md"><h3 class="ts-title-3">准备输入</h3>${renderMarkdown(item.input)}
          <p>在 Kali 的终端运行 <code>command -v ${esc(item.command)}</code> 检查命令是否存在。对应软件包为 <code>${esc(item.package)}</code>。</p></section>
        <section><h3 class="ts-title-3">命令格式</h3><div class="ts-code"><pre><code>${esc(item.syntax)}</code></pre></div></section>
        <section class="guide-command"><h3 class="ts-title-3">跟着操作</h3>
          <div class="ts-code" data-lang="${item.id === 'wireshark' ? '界面步骤' : '终端'}"><pre><code>${esc(item.code)}</code></pre></div>
          <div class="study-actions"><button class="ts-button ts-sm ts-pressable ts-state" data-copy-command>复制${item.id === 'wireshark' ? '步骤' : '命令'}</button><span class="ts-caption" role="status"></span></div>
        </section>
        <section><h3 class="ts-title-3">关键参数</h3>
          <dl class="guide-options">${item.options.map(([name, reason]) => `<div><dt><code>${esc(name)}</code></dt><dd class="md">${renderMarkdown(reason)}</dd></div>`).join('')}</dl></section>
        <section><h3 class="ts-title-3">输出示例</h3><div class="ts-code"><pre><code>${esc(item.output)}</code></pre></div></section>
        <section class="md"><h3 class="ts-title-3">如何读结果</h3>${renderMarkdown(item.expected)}</section>
        <section class="md"><h3 class="ts-title-3">遇到问题时</h3>${renderMarkdown(item.help)}</section>
        <div class="study-actions"><a href="#/scripts/${esc(item.snippet)}" class="ts-button ts-sm ts-pressable ts-state">打开相关 Python 示例</a></div>
      </div>
    </details>`).join('')}</div>`;
  root.querySelector('#guide-archive').onclick = downloadSamples;
  bindFilters(root);
  root.querySelectorAll('[data-copy-command]').forEach(button => button.onclick = async () => {
    const panel = button.closest('.guide-command');
    const status = panel.querySelector('[role="status"]');
    const code = panel.querySelector('code');
    try {
      await navigator.clipboard.writeText(code.textContent);
      status.textContent = '已复制';
    } catch (_) {
      const range = document.createRange();
      range.selectNodeContents(code);
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      status.textContent = '已选中命令，可以手动复制';
    }
  });
}
