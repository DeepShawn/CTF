let workerURL;

export function makeWorker(kind = 'tools') {
  const bundle = globalThis.CTFKIT_INLINE;
  if (!bundle) return new Worker('worker.js', {type: 'module', name: kind});
  workerURL ??= URL.createObjectURL(new Blob([bundle.worker], {type: 'text/javascript'}));
  const worker = new Worker(workerURL, {name: kind});
  worker.postMessage({assets: bundle.assets, kind, session: kind === 'workspace' ? bundle.session : undefined});
  return worker;
}

export class Python {
  constructor(kind = 'tools') {
    this.kind = kind;
    this.start();
  }

  start() {
    this.worker = makeWorker(this.kind);
    this.pending = new Map();
    this.seq = 0;
    this.worker.onmessage = ({data}) => {
      if (data.event) {
        if (this.pending.has(data.id)) this.onEvent?.(data);
        return;
      }
      const resolve = this.pending.get(data.id);
      this.pending.delete(data.id);
      resolve?.(data);
    };
    this.worker.onerror = (e) => this.close(e.message || 'Python 运行环境加载失败');
    this.ready = this.call({type: 'ping'});
  }

  call(message) {
    if (!this.worker) return Promise.resolve({ok: false, error: '运行已停止'});
    const id = ++this.seq;
    return new Promise((resolve) => {
      this.pending.set(id, resolve);
      this.worker.postMessage({id, ...message});
    });
  }

  input(id, value) {
    if (this.pending.has(id)) this.worker.postMessage({id, type: 'input', params: {value}});
  }

  close(error = '已停止') {
    this.worker?.terminate();
    this.worker = null;
    for (const resolve of this.pending.values()) resolve({ok: false, error});
    this.pending.clear();
  }

  restart() {
    this.close();
    this.start();
  }
}
