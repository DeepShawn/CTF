export const videoTool = {
  id: 'stego.video', category: 'stego', chapter: '2.3', browser: 'video',
  title: '视频逐帧查看', summary: '定位本地视频时间并保存当前图像',
  keywords: ['视频', '抽帧', '帧', 'MP4', 'WebM'], inputs: [{id: 'file', type: 'file'}], options: [],
};

export function renderVideo(view, init, onCapture, initial) {
  view.innerHTML = `
    <header class="study-head"><h1 class="ts-title-1">视频逐帧查看</h1>
    <p class="ts-secondary">选择浏览器能播放的本地视频。在指定时刻暂停并保存当前图像。</p></header>
    <div class="study-split">
      <section class="ts-card study-panel">
        <label class="ts-field-label" for="video-input">视频文件</label>
        <input id="video-input" type="file" accept="video/*">
        <video id="video-player" playsinline controls preload="metadata"></video>
        <div class="video-position">
          <div class="ts-field"><label class="ts-field-label" for="video-time">时间（秒）</label>
            <div class="ts-input"><input type="number" step="0.001" min="0" id="video-time" value="0"></div></div>
          <div class="ts-field"><label class="ts-field-label" for="video-fps">步进帧率</label>
            <div class="ts-input"><input type="number" min="1" max="240" id="video-fps" value="30"></div></div>
        </div>
        <div class="study-actions">
          <button class="ts-button ts-pressable ts-state" id="video-jump">跳转</button>
          <button class="ts-button ts-pressable ts-state" id="video-prev">向前一格</button>
          <button class="ts-button ts-pressable ts-state" id="video-next">向后一格</button>
        </div>
      </section>
      <section class="ts-card study-panel">
        <h2 class="ts-title-3">当前图像</h2>
        <p id="video-status" class="ts-caption ts-secondary" role="status">等待选择文件。</p>
        <canvas class="video-frame" aria-label="视频帧" hidden></canvas>
        <button class="ts-button ts-pressable ts-state" id="video-save" disabled>保存 PNG</button>
      </section>
    </div>`;
  init(view);
  const find = selector => view.querySelector(selector);
  const video = find('#video-player');
  const time = find('#video-time');
  const fps = find('#video-fps');
  const status = find('#video-status');
  const save = find('#video-save');
  const canvas = find('canvas');
  let url;
  function open(blob) {
    if (!blob) return;
    if (url) URL.revokeObjectURL(url);
    url = URL.createObjectURL(blob);
    canvas.hidden = save.disabled = true;
    video.src = url;
    status.textContent = '正在读取视频';
  }
  function capture() {
    if (video.readyState < 2 || !video.videoWidth) return;
    const scale = Math.min(1, 1920 / Math.max(video.videoWidth, video.videoHeight));
    canvas.width = Math.max(1, Math.round(video.videoWidth * scale));
    canvas.height = Math.max(1, Math.round(video.videoHeight * scale));
    canvas.getContext('2d').drawImage(video, 0, 0, canvas.width, canvas.height);
    time.value = video.currentTime.toFixed(3);
    status.textContent = `${video.videoWidth} × ${video.videoHeight} · ${time.value} 秒`;
    canvas.hidden = save.disabled = false;
    onCapture();
  }
  function seek(value) {
    if (!Number.isFinite(video.duration)) { status.textContent = '请先选择视频'; return; }
    if (!Number.isFinite(value)) { status.textContent = '请输入有效时间'; return; }
    video.pause();
    video.currentTime = Math.max(0, Math.min(value, video.duration - 0.001));
    if (!video.seeking) capture();
  }
  function step(direction) {
    if (!fps.checkValidity()) { status.textContent = '步进帧率应在 1～240 之间'; return; }
    seek(video.currentTime + direction / fps.valueAsNumber);
  }
  find('#video-input').onchange = (event) => open(event.target.files[0]);
  video.onloadeddata = video.onseeked = video.onpause = capture;
  video.onerror = () => { status.textContent = '浏览器无法解码此格式'; };
  find('#video-jump').onclick = () => seek(time.valueAsNumber);
  find('#video-prev').onclick = () => step(-1);
  find('#video-next').onclick = () => step(1);
  save.onclick = () => {
    capture();
    const link = Object.assign(document.createElement('a'), {href: canvas.toDataURL('image/png'),
      download: `ctfkit-frame-${time.value}.png`});
    link.click();
  };
  if (initial?.$b64) open(new Blob([Uint8Array.from(atob(initial.$b64), char => char.charCodeAt(0))]));
  return () => {
    video.onloadeddata = video.onseeked = video.onpause = null;
    video.pause();
    if (url) URL.revokeObjectURL(url);
  };
}

export function morseWav(text, {dot = '.', dash = '-', sep = ' '}) {
  sep ||= ' ';
  const rate = 8000;
  const unit = 640;
  const tones = [];
  const words = text.split(sep === ' ' ? ' / ' : sep + sep);
  for (const [wordIndex, word] of words.entries()) {
    if (wordIndex) tones.push([7, false]);
    for (const [letterIndex, letter] of word.split(sep).entries()) {
      if (letterIndex) tones.push([3, false]);
      for (let offset = 0; offset < letter.length;) {
        const isDot = letter.startsWith(dot, offset);
        const isDash = !isDot && letter.startsWith(dash, offset);
        if (!isDot && !isDash) throw new Error('摩斯输出包含无法播放的符号');
        if (offset) tones.push([1, false]);
        tones.push([isDot ? 1 : 3, true]);
        offset += isDot ? dot.length : dash.length;
        if (tones.length > 1800) throw new Error('请选择较短的摩斯文本');
      }
    }
  }
  const samples = tones.reduce((n, [length]) => n + length * unit, 0);
  const binary = new ArrayBuffer(44 + 2 * samples);
  const view = new DataView(binary);
  for (const [offset, label] of [[0, 'RIFF'], [8, 'WAVE'], [12, 'fmt '], [36, 'data']]) {
    Array.from(label).forEach((char, index) => view.setUint8(offset + index, char.charCodeAt(0)));
  }
  [[4, 36 + 2 * samples], [16, 16], [24, rate], [28, rate * 2], [40, samples * 2]]
    .forEach(([offset, value]) => view.setUint32(offset, value, true));
  [[20, 1], [22, 1], [32, 2], [34, 16]].forEach(([offset, value]) => view.setUint16(offset, value, true));
  let cursor = 44;
  for (const [length, sound] of tones) {
    const count = length * unit;
    for (let index = 0; index < count; index++, cursor += 2) {
      if (sound) {
        const edge = Math.min(1, index / 30, (count - index - 1) / 30);
        view.setInt16(cursor, 13000 * edge * Math.sin(2 * Math.PI * 700 * index / rate), true);
      }
    }
  }
  return new Blob([binary], {type: 'audio/wav'});
}
