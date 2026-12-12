import { esc } from './md.js';
import { pythonEditor } from './python-editor.js';

const KEY = 'ctfkit:python-workspace:1';
const MAX_FILES = 32;
const MAX_BYTES = 16 * 1024 * 1024;
const MAX_SCRIPT = 512 * 1024;
const encoder = new TextEncoder();
const size = n => n < 1024 ? n + ' B' : (n / 1024).toFixed(1) + ' KB';
const valid = name => typeof name === 'string' && name.length <= 100 && !/[\\/\x00-\x1f]/.test(name)
  && !['', '.', '..'].includes(name);
const isCode = name => name.endsWith('.py');

export const starters = [
  {name: 'hello.py', title: '文字与字节', code: `# 修改引号里的文字，再点「运行」
import base64

message = "Hello, CTFKit!"
data = message.encode("utf-8")
encoded = base64.b64encode(data)

print("原文", message)
print("字节数", len(data))
print("Base64", encoded.decode())
`},
  {name: 'total.py', title: '循环与变量回放', code: `# 点「逐步运行」，看 total 如何变化
numbers = [2, 3, 5]
total = 0
for number in numbers:
    total += number
    print(number, total)

print("合计", total)
`},
  {name: 'read.py', title: '读取两行输入', stdin: '小林\n3', code: `# 下方「运行设置」中预填了两行输入
name = input()
count = int(input())
for i in range(count):
    print(i + 1, "你好，" + name)
`},
  {name: 'write.py', title: '生成可下载的文件', code: `from pathlib import Path

# 运行结束后到「文件」里下载结果
out = Path("result.txt")
out.write_text("你好，Python！", encoding="utf-8")
print(out.name, out.stat().st_size, "字节")
print(out.read_text(encoding="utf-8"))
`},
  {name: 'args.py', title: '命令行参数', args: '"hello world" 42', code: `# 第 0 项是当前文件名
import sys

for i, arg in enumerate(sys.argv):
    print(i, repr(arg))
`},
];

export function download(data, name) {
  const url = URL.createObjectURL(new Blob([data], {type: 'application/octet-stream'}));
  Object.assign(document.createElement('a'), {href: url, download: name}).click();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}

function restore() {
  try {
    const state = JSON.parse(localStorage.getItem(KEY));
    if (Array.isArray(state?.tabs) && state.tabs.length <= MAX_FILES && state.tabs.length &&
        state.tabs.every(f => valid(f.name) && isCode(f.name) && typeof f.code === 'string')) return state;
  } catch {}
  return {tabs: [{name: 'main.py', code: starters[0].code}]};
}

export function mountProject($, actions, draft) {
  const initial = restore();
  const tabs = new Map(initial.tabs.map(f => [f.name, f.code]));
  const data = new Map();
  let results = [], skipped = 0, active, saveTimer, disposed = false;
  const save = () => download(tabs.get(active), active);
  const editor = pythonEditor($('editor'), {
    ...actions, save,
    cursor(line, col) { $('cursor').textContent = '行 ' + line + '，列 ' + col; },
    change(text) {
      tabs.set(active, text);
      actions.edited();
      $('saved').textContent = '正在保存';
      clearTimeout(saveTimer);
      saveTimer = setTimeout(persist, 300);
    },
  });

  function persist() {
    clearTimeout(saveTimer);
    try {
      localStorage.setItem(KEY, JSON.stringify({active, tabs: Array.from(tabs, ([name, code]) => ({name, code}))}));
      $('saved').textContent = '草稿已保存在本机';
    } catch {
      $('saved').textContent = '浏览器未保存，请下载 .py';
    }
  }

  function activate(name) {
    active = name;
    editor.open(active, tabs.get(active));
    $('tabs').replaceChildren(...Array.from(tabs.keys(), key => {
      const tab = document.createElement('button');
      tab.textContent = key;
      tab.title = key;
      tab.setAttribute('aria-pressed', String(key === active));
      tab.onclick = () => activate(key);
      return tab;
    }));
    const bar = $('tabs'), selected = bar.querySelector('[aria-pressed=true]');
    bar.scrollLeft = selected.offsetLeft - bar.offsetLeft - 12;
    $('delete').disabled = tabs.size === 1;
    $('run').title = '运行 ' + active + '  (Ctrl / ⌘ + Enter)';
    persist();
  }

  function unique(name) {
    if (!data.has(name) && !tabs.has(name)) return name;
    const pos = name.lastIndexOf('.');
    const base = pos > 0 ? name.slice(0, pos) : name;
    const suffix = pos > 0 ? name.slice(pos) : '';
    for (let i = 2; ; i++) {
      const next = base.slice(0, 90) + '-' + i + suffix;
      if (!data.has(next) && !tabs.has(next)) return next;
    }
  }

  function add(name, code) {
    if (tabs.size + data.size >= MAX_FILES) return actions.warn('最多 32 个文件，请先移除不用的文件。');
    if (!valid(name) || !isCode(name)) return actions.warn('请使用简单的 .py 文件名，不要包含路径。');
    activateNew(name, code);
    return true;
  }
  function activateNew(name, code) {
    tabs.set(name, code);
    activate(name);
    actions.edited();
  }

  function files() {
    const list = $('files');
    list.replaceChildren();
    $('count').textContent = results.length + data.size || '';
    const row = (name, bytes, remove) => {
      const item = document.createElement('div');
      item.className = 'py-file';
      item.innerHTML = '<span>' + esc(name) + '<small>' + size(bytes.length) + '</small></span>' +
        '<button type="button">下载</button>' + (remove ? '<button type="button">移除</button>' : '');
      item.querySelector('button').onclick = () => download(bytes, name);
      if (remove) item.lastElementChild.onclick = () => { data.delete(name); files(); actions.edited(); };
      list.append(item);
    };
    const heading = text => {
      const h = document.createElement('h3');
      h.textContent = text;
      list.append(h);
    };
    heading('运行生成的文件');
    for (const {name, bytes} of results) row(name, bytes);
    if (!results.length) list.append('在当前目录写入文件后，可在这里下载。');
    if (skipped) list.append('部分结果超过 16 MB 或 100 个文件，请减少输出量。');
    heading('导入的数据与依赖');
    data.forEach((bytes, name) => row(name, bytes, true));
    if (!data.size) list.append('导入文本或二进制文件后，用 open("文件名", "rb") 读取。也可以导入纯 Python 通用 wheel 包。');
    if ([...data.keys()].some(name => name.endsWith('.whl'))) list.append('重新运行脚本后，可直接 import 兼容包中的模块。');
  }

  $('load').onchange = async event => {
    const incoming = [...event.target.files];
    event.target.value = '';
    for (const file of incoming) {
      if (!valid(file.name)) return actions.warn('文件名过长或包含路径。');
      if (tabs.size + data.size >= MAX_FILES) return actions.warn('最多 32 个文件。');
      const name = unique(file.name);
      if (name.endsWith('.whl') && !name.endsWith('-none-any.whl')) {
        return actions.warn('仅支持可从 ZIP 直接导入的 Python 3 通用包（-none-any.whl）。');
      }
      const script = isCode(name);
      if (file.size > (script ? MAX_SCRIPT : MAX_BYTES) ||
          file.size + [...data.values()].reduce((n, v) => n + v.length, 0) > MAX_BYTES) {
        return actions.warn('每个脚本最大 512 KB，工作区最大 16 MB。');
      }
      try {
        const bytes = new Uint8Array(await file.arrayBuffer());
        if (disposed) return;
        if (script) add(name, new TextDecoder('utf-8', {fatal: true}).decode(bytes));
        else {
          data.set(name, bytes);
          files();
          actions.edited();
          actions.panel('files');
        }
      } catch { return actions.warn('读取失败，.py 脚本请用 UTF-8 编码。'); }
    }
  };
  $('save').onclick = save;
  $('search').onclick = editor.search;
  $('undo').onclick = editor.undo;
  $('redo').onclick = editor.redo;
  $('import').onclick = $('import-data').onclick = () => $('load').click();
  $('new').onclick = () => {
    const name = unique('script.py');
    if (add(name, '')) editor.focus();
  };
  $('rename').onclick = () => {
    const input = $('name');
    input.value = active;
    $('name-error').textContent = '';
    $('rename-dialog').showModal();
    input.setSelectionRange(0, active.length - 3);
  };
  $('cancel').onclick = () => $('rename-dialog').close();
  $('rename-form').onsubmit = event => {
    event.preventDefault();
    let name = $('name').value.trim();
    if (name && !isCode(name)) name += '.py';
    if (!valid(name) || name === '.py' || (name !== active && (tabs.has(name) || data.has(name)))) {
      $('name-error').textContent = '请输入未使用的脚本名，不能包含路径。';
      return;
    }
    $('rename-dialog').close();
    if (name === active) return;
    const text = tabs.get(active);
    tabs.delete(active);
    editor.forget(active);
    activateNew(name, text);
  };
  $('delete').onclick = () => {
    if (tabs.size < 2 || !confirm('从工作台删除 ' + active + '？未下载的修改将丢失。')) return;
    tabs.delete(active);
    editor.forget(active);
    activate(tabs.keys().next().value);
    actions.edited();
  };
  window.addEventListener('pagehide', persist);
  activate(tabs.has(initial.active) ? initial.active : tabs.keys().next().value);
  if (draft != null) add(unique('example.py'), draft);
  files();

  return {
    editor,
    get name() { return active; },
    get code() { return tabs.get(active); },
    open(name) { if (tabs.has(name) && active !== name) activate(name); },
    example(item) { return add(unique(item.name), item.code); },
    results(items, n) { results = items; skipped = n; files(); },
    pack() {
      const output = Array.from(data, ([name, bytes]) => ({name, bytes}));
      for (const [name, code] of tabs) {
        const bytes = encoder.encode(code);
        if (bytes.length > MAX_SCRIPT) throw Error(name + ' 超过 512 KB，请缩小脚本。');
        output.push({name, bytes});
      }
      if (output.reduce((n, f) => n + f.bytes.length, 0) > MAX_BYTES) throw Error('工作区超过 16 MB。');
      return output;
    },
    destroy() {
      disposed = true;
      window.removeEventListener('pagehide', persist);
      persist();
      editor.destroy();
    },
  };
}
