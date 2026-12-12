import { esc } from './md.js';

export function mountTrace(panel, tool, readParams, runTrace, renderOutput) {
  const defaults = Object.fromEntries([...tool.inputs, ...tool.options].map((field) => [field.id, field.default ?? '']));
  const demo = tool.examples.map((example) => ({ ...defaults, ...example })).find((params) =>
    Object.entries(tool.traceWhen).every(([key, choices]) => choices.includes(params[key])));

  panel.innerHTML = `
    <div class="trace-toolbar">
      <button class="ts-button ts-primary ts-pressable ts-state" data-trace="start">运行当前输入</button>
      ${demo ? '<button class="ts-button ts-pressable ts-state" data-trace="demo">演示示例</button>' : ''}
    </div>
    <p class="ts-caption ts-secondary trace-help">字节以十六进制显示。长输入会省略部分重复步骤，完整结果可在最后一步查看。</p>
    <p class="trace-status ts-body-sm" aria-live="polite" hidden></p>
    <div class="trace-playback" hidden>
      <ol class="trace-steps" role="list" aria-label="运算步骤"></ol>
      <div class="trace-toolbar trace-navigation">
        <button class="ts-button ts-sm ts-pressable ts-state" data-trace="prev">上一步</button>
        <p class="ts-caption trace-position" aria-live="polite"></p>
        <button class="ts-button ts-sm ts-pressable ts-state" data-trace="next">下一步</button>
        <button class="ts-button ts-sm ts-text ts-pressable ts-state" data-trace="save">保存步骤截图</button>
      </div>
      <section class="trace-frame" aria-label="当前步骤"></section>
      <details class="trace-output" hidden><summary>完整结果</summary><div></div></details>
    </div>`;

  const start = panel.querySelector('[data-trace="start"]');
  const demoButton = panel.querySelector('[data-trace="demo"]');
  const status = panel.querySelector('.trace-status');
  const playback = panel.querySelector('.trace-playback');
  const steps = panel.querySelector('.trace-steps');
  const prev = panel.querySelector('[data-trace="prev"]');
  const next = panel.querySelector('[data-trace="next"]');
  const save = panel.querySelector('[data-trace="save"]');
  const position = panel.querySelector('.trace-position');
  const frame = panel.querySelector('.trace-frame');
  const output = panel.querySelector('.trace-output');
  let snapshots = [];
  let index = 0;

  function showStep(target) {
    index = target;
    const step = snapshots[index];
    const previous = new Map(snapshots[index - 1]?.variables);
    position.textContent = `第 ${index + 1} / ${snapshots.length} 步`;
    steps.querySelectorAll('button').forEach((button, idx) => {
      if (idx === index) button.setAttribute('aria-current', 'step');
      else button.removeAttribute('aria-current');
    });
    const active = steps.querySelector('[aria-current]');
    const left = active.offsetLeft;
    if (left < steps.scrollLeft || left + active.offsetWidth > steps.scrollLeft + steps.clientWidth) {
      steps.scrollLeft = left;
    }
    prev.disabled = index === 0;
    next.disabled = index === snapshots.length - 1;
    output.hidden = !next.disabled;
    frame.innerHTML = `
      <h3 class="ts-title-3">${esc(step.title)}</h3>
      <div class="trace-algorithm"><span class="ts-caption ts-secondary">算法</span><code>${esc(step.algorithm)}</code></div>
      <dl class="trace-variables">${step.variables.map(([name, value]) => {
        const changed = previous.has(name) && previous.get(name) !== value;
        return `<div${changed ? ' class="trace-changed"' : ''}><dt><code>${esc(name)}</code></dt><dd><code>${esc(value)}</code></dd></div>`;
      }).join('')}</dl>`;
  }

  async function play(params) {
    start.disabled = true;
    if (demoButton) demoButton.disabled = true;
    playback.hidden = true;
    status.hidden = false;
    status.textContent = '正在生成步骤';
    status.classList.remove('trace-error');
    try {
      const result = await runTrace(params);
      if (!panel.isConnected) return;
      if (!result.ok || !result.steps?.length) {
        status.textContent = result.error || '本次运算没有可显示的步骤';
        status.classList.add('trace-error');
        return;
      }
      snapshots = result.steps;
      steps.innerHTML = snapshots.map((step, idx) => `
        <li><button type="button" class="ts-button ts-sm ts-pressable ts-state" data-index="${idx}">${esc(step.title)}</button></li>`).join('');
      output.lastElementChild.innerHTML = renderOutput(result.output);
      output.open = false;
      status.hidden = true;
      playback.hidden = false;
      showStep(0);
    } catch (error) {
      status.textContent = error.message || '步骤加载失败';
      status.classList.add('trace-error');
    } finally {
      start.disabled = false;
      if (demoButton) demoButton.disabled = false;
    }
  }

  start.addEventListener('click', () => play(readParams()));
  demoButton?.addEventListener('click', () => play(demo));
  prev.addEventListener('click', () => showStep(index - 1));
  next.addEventListener('click', () => showStep(index + 1));
  steps.addEventListener('click', (event) => {
    const button = event.target.closest('[data-index]');
    if (button) showStep(Number(button.dataset.index));
  });
  save.addEventListener('click', () => saveStep(panel, tool, snapshots[index], index, snapshots.length));
}

function wrap(context, text, width) {
  const lines = [];
  let line = '';
  for (const char of text) {
    if (line && context.measureText(line + char).width > width) {
      lines.push(line);
      line = '';
    }
    line += char;
  }
  lines.push(line);
  return lines;
}

export function saveStep(panel, tool, step, index, count) {
  const canvas = document.createElement('canvas');
  const ctx = canvas.getContext('2d');
  const style = getComputedStyle(panel);
  const token = (key) => style.getPropertyValue(`--ts-${key}`).trim();
  const width = 760, pad = 32, scale = 2;
  const sans = token('font-sans') || 'sans-serif';
  const mono = token('font-mono') || 'monospace';
  const rows = [];
  let y = pad;

  function add(text, font, color, gap = 0, x = pad) {
    const height = parseInt(font, 10) * 1.45;
    ctx.font = font;
    for (const line of wrap(ctx, text, width - x - pad)) {
      rows.push({ line, font, color, x, y });
      y += height;
    }
    y += gap;
  }

  add(tool.title, `16px ${sans}`, token('text-secondary'), 8);
  add(`第 ${index + 1} / ${count} 步 · ${step.title}`, `26px ${sans}`, token('text-primary'), 18);
  add('算法', `15px ${sans}`, token('accent-text'), 3);
  add(step.algorithm, `17px ${mono}`, token('text-primary'), 16);
  for (const [name, value] of step.variables) {
    add(name, `14px ${mono}`, token('text-secondary'), 1);
    add(value, `16px ${mono}`, token('text-primary'), 10, pad + 12);
  }

  const height = Math.ceil(y + pad - 10);
  canvas.width = width * scale;
  canvas.height = height * scale;
  ctx.scale(scale, scale);
  ctx.fillStyle = token('bg-surface') || '#fff';
  ctx.fillRect(0, 0, width, height);
  ctx.fillStyle = token('accent-text') || '#236e63';
  ctx.fillRect(0, 0, width, 4);
  ctx.textBaseline = 'top';
  for (const row of rows) {
    ctx.font = row.font;
    ctx.fillStyle = row.color || '#222';
    ctx.fillText(row.line, row.x, row.y);
  }

  canvas.toBlob((blob) => {
    if (!blob) return;
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `ctfkit-${tool.id}-step-${index + 1}.png`;
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }, 'image/png');
}
