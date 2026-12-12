import { esc } from './md.js';
import { starters } from './python-project.js';

const paths = {
  logo: 'M4 6l6 6-6 6M13 18h7',
  run: 'M6 4l13 8-13 8z',
  stop: 'M5 5h14v14H5z',
  trace: 'M5 5l10 7-10 7zM19 5v14',
  restart: 'M4 10a8 8 0 1 1 1 7M4 4v6h6',
  undo: 'M9 5L3 11l6 6M3 11h12a6 6 0 0 1 6 6v2',
  redo: 'M15 5l6 6-6 6M21 11H9a6 6 0 0 0-6 6v2',
  search: 'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0zm-2 5 6 6',
  save: 'M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4',
  import: 'M12 15V3M7 8l5-5 5 5M4 16v4h16v-4',
  new: 'M5 12h14M12 5v14',
  enter: 'M20 5v10H4m6-6-6 6 6 6',
};

function icon(key) {
  return `<svg aria-hidden="true" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.9"
    stroke-linecap="round" stroke-linejoin="round" fill="${['run','stop'].includes(key) ? 'currentColor' : 'none'}">
    <path d="${paths[key]}"/></svg>`;
}

function btn(key, label, title = '', symbolOnly = false) {
  return `<button type="button" id="py-${key}" ${title ? `title="${title}"` : ''}
    ${symbolOnly ? `aria-label="${label}"` : ''}>${paths[key] ? icon(key) : ''}${symbolOnly ? '' : label}</button>`;
}

export function layout(scripts) {
  const views = [['terminal','终端'],['variables','变量'],['steps','步骤'],['files','文件']];
  return `<article class="py-desk">
    <header class="py-head"><div class="py-intro">
      <div class="py-logo">${icon('logo')}</div>
      <div><h1 class="ts-title-1">Python 工作台</h1>
      <p>运行当前文件，再到终端输入变量名查看结果。</p></div>
    </div>
    <div class="py-actions">
      ${btn('run','运行')}${btn('trace','逐步运行','记录执行过程，逐行回放变量')}
      ${btn('stop','停止','停止运行并释放解释器')}${btn('restart','重启','清空变量和运行结果，保留脚本与导入数据')}
    </div></header>
    <div id="py-warn" role="alert" hidden></div>
    <div class="py-grid">
      <section class="py-source" aria-label="脚本">
        <div class="py-top">
          <div class="py-tabs" id="py-tabs" aria-label="打开的脚本"></div>
          ${btn('new','新建脚本','新建脚本',true)}${btn('import','导入','导入脚本或数据文件')}${btn('save','保存','下载当前 .py 文件')}
          <input type="file" id="py-load" multiple hidden>
        </div>
        <div class="py-tools">
          <select id="py-examples" aria-label="新建示例脚本"><option value="">从示例新建…</option>
            <optgroup label="工作台入门">${starters.map((s,i)=>`<option value="s${i}">${esc(s.title)}</option>`).join('')}</optgroup>
            <optgroup label="代码库 · ${scripts.length} 段">${scripts.map((s,i)=>`<option value="c${i}">${esc(s.title)}</option>`).join('')}</optgroup>
          </select>
          ${btn('rename','重命名')}${btn('delete','删除')}<span class="ts-spacer"></span>
          ${btn('undo','撤销','撤销',true)}${btn('redo','重做','重做',true)}${btn('search','查找替换','查找替换',true)}
        </div>
        <div id="py-editor"></div>
        <div class="py-editor-foot"><span id="py-saved"></span><span id="py-cursor"></span>${btn('selection','执行选区','向终端发送选中的代码或当前行，Shift + Enter')}</div>
      </section>
      <section class="py-result" aria-label="运行结果">
        <div class="py-views">${views.map(([id,label]) => `<button type="button" data-py-view="${id}">${label}${id==='files' ? '<small id="py-count"></small>' : ''}</button>`).join('')}</div>
        <div class="py-meta"><span id="py-session-status" role="status">等待运行</span><span id="py-time"></span></div>
        <div class="py-pane" data-py-pane="terminal">
          <div class="py-log">
            <div id="py-empty"><strong>试试第一段代码</strong><p>点击「运行」看输出。运行结束后，在下方输入 <code>2 ** 10</code>，按回车会得到 <code>1024</code>。</p></div>
            <pre id="py-output" aria-label="终端输出" tabindex="0"></pre>
            <div id="py-help" hidden></div>
          </div>
          <div class="py-mini">${btn('copy','复制')}${btn('export','保存输出')}${btn('clear','清空')}</div>
          <form id="py-shell"><label for="py-command" id="py-prompt">&gt;&gt;&gt;</label>
            <textarea rows="1" id="py-command" autocapitalize="off" autocomplete="off" spellcheck="false" aria-label="交互终端" placeholder="输入 Python 表达式"></textarea>
            ${btn('eof','结束输入')}<button type="submit" id="py-send" aria-label="发送" title="回车发送，Shift + 回车换行">${icon('enter')}</button>
          </form>
        </div>
        <div class="py-pane py-scroll" data-py-pane="variables" hidden><div id="py-variables"></div></div>
        <div class="py-pane py-scroll" data-py-pane="steps" hidden>
          <p id="py-trace-empty">点击「逐步运行」记录当前脚本的执行过程。回放时，高亮行会跟着每一步移动。</p>
          <div id="py-player" hidden>
            <div class="py-seek">${btn('prev','上一步')}<span id="py-index"></span>${btn('next','下一步')}</div>
            <input id="py-slider" type="range" aria-label="跳转到指定步骤" min="0">
            <div id="py-frame"></div>${btn('snapshot','保存步骤截图')}
          </div>
        </div>
        <div class="py-pane py-scroll" data-py-pane="files" hidden>
          ${btn('import-data','导入文件')}<div id="py-files"></div>
          <p>脚本和导入的数据在同一目录。再次运行脚本会重建目录，请提前下载生成的文件。</p>
        </div>
      </section>
    </div>
    <details class="py-settings" id="py-settings">
      <summary>运行设置 <span id="py-settings-note">标准输入 · 命令行参数 · 限时</span></summary>
      <div class="py-options">
        <label>标准输入 <small>每次 input() 读取一行</small>
          <textarea id="py-stdin" rows="4" spellcheck="false" placeholder="按读取顺序预填多行数据"></textarea></label>
        <div><label>命令行参数 <small>sys.argv[1:]</small>
          <input id="py-args" type="text" placeholder='例如 "hello world" 42' spellcheck="false"></label>
          <div class="py-timeout">
          <label>运行限时 <select id="py-limit"><option value="10">10 秒</option><option value="30" selected>30 秒</option><option value="60">60 秒</option><option value="120">120 秒</option></select></label>
          <label><input id="py-live" type="checkbox" checked> 输入留空时现场输入</label></div></div>
      </div><p id="py-support">现场输入取决于浏览器支持。预填输入可以在各浏览器离线使用。</p>
    </details>
    <details class="py-settings"><summary>第一次写 Python <span>操作说明 · 快捷键 · 离线库</span></summary>
      <div class="py-instructions">
        <p><b>先运行，再改动。</b>用「从示例新建」选择「循环与变量回放」，点击「逐步运行」。高亮行即将执行，点「下一步」看变量变化。最多记录 240 步，脚本仍会执行至结束或超时。</p>
        <p><b>终端保留变量。</b>脚本运行后输入 <code>total</code> 查询它的值。↑ 和 ↓ 切换历史，Shift + 回车换行。再次运行脚本会启动新的解释器。「停止」可以结束死循环。</p>
        <p><b>编辑脚本。</b>Ctrl 或 ⌘ + Enter 运行，Shift + Enter 发送选区或当前行，Ctrl 或 ⌘ + S 下载，Ctrl 或 ⌘ + F 查找替换。Tab 缩进，按 Esc 再按 Tab 可移出编辑器。</p>
        <p><b>多文件。</b>点加号新建脚本，重命名为 <code>helper.py</code>，写入 <code>n = 7</code>。在另一个文件中写入 <code>import helper</code> 和 <code>print(helper.n)</code> 后运行。脚本只在本机浏览器中保存草稿。</p>
        <p><b>离线库。</b>使用内置 CPython 和 ctfkit，可直接导入 <code>base64</code>、<code>hashlib</code>、<code>json</code>、<code>math</code>、<code>struct</code> 等模块。可以导入自己的 UTF-8 源文件和以 <code>-none-any.whl</code> 结尾的纯 Python 包。浏览器环境不提供系统命令、原生扩展安装或桌面窗口。</p>
        <p><b>第三方库。</b>点击「导入」，选本地兼容的 Python 3 通用 wheel 包。重新运行脚本时可直接 <code>import</code> 其中的模块。工作台从压缩包读取模块，不会联网补装依赖，请把它需要的其他纯 Python 包一起导入。</p>
        <p><b>导入与导出。</b>最多 32 个文件，每个脚本 512 KB，合计 16 MB。脚本处理的是文件副本。输入、数据和运行结果只保留到离开工作台。下载重要文件后再离开，只运行自己理解的代码。</p>
      </div>
    </details>
    <dialog id="py-rename-dialog" class="ts-dialog" aria-labelledby="py-rename-title">
      <form id="py-rename-form"><h2 id="py-rename-title" class="ts-dialog-title">重命名脚本</h2>
      <div class="ts-input"><input id="py-name" aria-label="脚本文件名" required maxlength="100" autofocus></div>
      <div id="py-name-error" role="alert"></div>
      <div class="ts-dialog-actions">${btn('cancel','取消')}<button class="ts-button ts-primary">确定</button></div></form>
    </dialog>
  </article>`;
}
