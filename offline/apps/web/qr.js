import {readQR, QRCode} from './vendor/qr-vendor.js';
import {esc} from './md.js';

export const qrTool = {
  id: 'stego.qr', category: 'stego', chapter: '2.5', browser: 'qr',
  title: '二维码读取与绘制', summary: '读取图片，生成二维码，编辑 01 方阵并补全定位图案',
  keywords: ['QR', '二维码', '定位图案', '反色', '画图'],
  inputs: [{id: 'file', type: 'file'}], options: [],
};

function matrixFrom(text) {
  const rows = text.trim().split(/\r?\n/).map(line => line.replace(/\s/g, ''));
  const count = rows.length;
  if (count < 21 || count > 177 || (count - 21) % 4 !== 0 || rows.some(row => row.length !== count || /[^01]/.test(row))) {
    throw new Error('请输入 21、25、29 等边长的正方形 01 方阵，每行一个模块行');
  }
  return rows.map(row => Array.from(row, Number));
}

function fixFinders(rows) {
  for (const [left, top] of [[0, 0], [rows.length - 7, 0], [0, rows.length - 7]]) {
    for (let y = -1; y <= 7; y++) {
      for (let x = -1; x <= 7; x++) {
        if (top + y < 0 || top + y >= rows.length || left + x < 0 || left + x >= rows.length) continue;
        const ring = Math.max(Math.abs(x - 3), Math.abs(y - 3));
        rows[top + y][left + x] = +(ring === 3 || ring <= 1);
      }
    }
  }
}

function draw(canvas, rows) {
  const scale = Math.max(2, Math.floor(520 / (rows.length + 8)));
  canvas.width = canvas.height = scale * (rows.length + 8);
  const ctx = canvas.getContext('2d', {willReadFrequently: true});
  ctx.fillStyle = '#fff';
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.fillStyle = '#000';
  rows.forEach((row, y) => row.forEach((value, x) => {
    if (value) ctx.fillRect((x + 4) * scale, (y + 4) * scale, scale, scale);
  }));
}

function decode(canvas) {
  const ctx = canvas.getContext('2d', {willReadFrequently: true});
  const {width, height} = canvas;
  const {data} = ctx.getImageData(0, 0, width, height);
  const records = [];
  for (let i = 0; i < 6; i++) {
    const code = readQR(data, width, height, {inversionAttempts: 'attemptBoth'});
    if (!code || records.some(item => item.data === code.data)) break;
    records.push(code);
    const {topLeftCorner, topRightCorner, bottomLeftCorner, bottomRightCorner} = code.location;
    const corners = [topLeftCorner, topRightCorner, bottomLeftCorner, bottomRightCorner];
    const left = Math.max(0, Math.floor(Math.min(...corners.map(pos => pos.x))));
    const right = Math.min(width, Math.ceil(Math.max(...corners.map(pos => pos.x))));
    const top = Math.max(0, Math.floor(Math.min(...corners.map(pos => pos.y))));
    const bottom = Math.min(height, Math.ceil(Math.max(...corners.map(pos => pos.y))));
    if (right <= left || bottom <= top) break;
    for (let y = top; y < bottom; y++) data.fill(255, (y * width + left) * 4, (y * width + right) * 4);
  }
  return records;
}

async function paintFile(canvas, file) {
  if (file.size > 25 * 1024 * 1024) throw new Error('请选择 25 MB 以内的图片');
  const bitmap = await createImageBitmap(file);
  try {
    const scale = Math.min(1, 1800 / Math.max(bitmap.width, bitmap.height));
    canvas.width = Math.max(1, Math.round(bitmap.width * scale));
    canvas.height = Math.max(1, Math.round(bitmap.height * scale));
    const ctx = canvas.getContext('2d', {willReadFrequently: true});
    ctx.fillStyle = '#fff';
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
  } finally {
    bitmap.close();
  }
}

export function renderQr(view, init, onSuccess, initial, lesson) {
  view.innerHTML = `
    <header class="study-head"><h1 class="ts-title-1">二维码读取与绘制</h1>
    <p class="ts-secondary">上传图片，或生成模块方阵并手动修补。识别结果在本页以文本显示。</p></header>
    <div class="study-split">
      <section class="ts-card study-panel">
        <label class="ts-field-label" for="qr-image">读取图片</label>
        <input id="qr-image" type="file" accept="image/*">
        <label class="ts-field-label" for="qr-content">生成内容</label>
        <div class="ts-input"><input id="qr-content" value="CTFKit 离线练习" spellcheck="false"></div>
        <button class="ts-button ts-primary ts-state ts-pressable" id="qr-generate">生成二维码</button>
        <label class="ts-field-label" for="qr-matrix">01 方阵</label>
        <div class="ts-input ts-textarea mono"><textarea id="qr-matrix" rows="8" spellcheck="false"></textarea></div>
        <div class="study-actions">
          <button class="ts-button ts-state ts-pressable" id="qr-render">绘制并识别</button>
          <button class="ts-button ts-state ts-pressable" id="qr-finders">补全定位图案</button>
        </div>
      </section>
      <section class="ts-card study-panel">
        <h2 class="ts-title-3">结果</h2>
        <p id="qr-status" class="ts-caption ts-secondary" role="status">请选择图片或生成二维码。</p>
        <canvas id="qr-canvas" class="qr-canvas" aria-label="二维码或上传图片" hidden></canvas>
        <div id="qr-decoded"></div>
        <button class="ts-button ts-state ts-pressable" id="qr-save" hidden>保存 PNG</button>
      </section>
    </div>`;
  init(view);
  const el = (id) => view.querySelector('#' + id);
  const canvas = el('qr-canvas');
  const status = el('qr-status');
  const output = el('qr-decoded');
  const matrix = el('qr-matrix');
  const save = el('qr-save');
  let request = 0;

  function scan() {
    const records = decode(canvas);
    canvas.hidden = save.hidden = false;
    status.textContent = records.length ? `识别到 ${records.length} 个二维码` : '未识别到二维码';
    output.innerHTML = records.map(record => `<div class="ts-code"><pre><code>${esc(record.data)}</code></pre></div>`).join('');
    if (records.length) onSuccess();
  }

  function apply(action) {
    request++;
    try { action(); }
    catch (error) { status.textContent = error.message; }
  }

  async function open(file) {
    if (!file) return;
    const ticket = ++request;
    status.textContent = '正在读取图像';
    try {
      const pending = document.createElement('canvas');
      await paintFile(pending, file);
      if (ticket !== request || !canvas.isConnected) return;
      canvas.width = pending.width;
      canvas.height = pending.height;
      canvas.getContext('2d', {willReadFrequently: true}).drawImage(pending, 0, 0);
      scan();
    } catch (error) {
      if (ticket === request) status.textContent = error.message;
    }
  }

  el('qr-image').addEventListener('change', (event) => open(event.target.files[0]));
  el('qr-generate').onclick = () => apply(() => {
    const value = el('qr-content').value;
    if (!value) throw new Error('请填写生成内容');
    const {modules} = QRCode.create(value, {errorCorrectionLevel: 'M'});
    const rows = Array.from({length: modules.size}, (_, y) => Array.from({length: modules.size}, (_, x) => Number(modules.get(y, x))));
    matrix.value = rows.map(row => row.join('')).join('\n');
    draw(canvas, rows);
    scan();
  });
  el('qr-render').onclick = () => apply(() => { draw(canvas, matrixFrom(matrix.value)); scan(); });
  el('qr-finders').onclick = () => apply(() => {
    const rows = matrixFrom(matrix.value);
    fixFinders(rows);
    matrix.value = rows.map(row => row.join('')).join('\n');
    draw(canvas, rows);
    scan();
  });
  save.onclick = () => {
    const link = Object.assign(document.createElement('a'), {href: canvas.toDataURL('image/png'), download: 'ctfkit-qr.png'});
    link.click();
  };
  if (lesson) {
    el('qr-content').value = lesson.content;
    el('qr-generate').click();
    if (lesson.repair) {
      const rows = matrixFrom(matrix.value);
      for (let y = 0; y < 7; y++) rows[y].fill(0, 0, 7);
      const damaged = rows.map(row => row.join('')).join('\n');
      const replay = document.createElement('button');
      replay.className = 'ts-button ts-state ts-pressable';
      replay.textContent = '查看缺损样本';
      replay.id = 'qr-damaged';
      replay.onclick = () => {
        matrix.value = damaged;
        el('qr-render').click();
        status.textContent = '左上角定位图案缺失。点「补全定位图案」再识别。';
      };
      el('qr-finders').after(replay);
      matrix.value = damaged;
      el('qr-finders').click();
      if (output.textContent) status.textContent = '已补全左上角定位图案并重新识别。';
    }
  } else if (initial?.$b64) open(new Blob([Uint8Array.from(atob(initial.$b64), char => char.charCodeAt(0))]));
}
