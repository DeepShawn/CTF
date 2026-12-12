// A private port scoped to the bundled page. Android always presents a system save picker.
window.addEventListener('message', function install(event) {
  if (event.data !== 'files' || !event.ports[0]) return;
  window.removeEventListener('message', install);
  const port = event.ports[0];
  const blobs = new Map();
  const create = URL.createObjectURL.bind(URL);
  const revoke = URL.revokeObjectURL.bind(URL);
  URL.createObjectURL = object => {
    const key = create(object);
    if (object instanceof Blob) blobs.set(key, object);
    return key;
  };
  URL.revokeObjectURL = url => { blobs.delete(url); revoke(url); };
  function save(link) {
    if (!link || !link.download) return false;
    const send = data => port.postMessage(JSON.stringify({name: link.download, data}));
    const file = blobs.get(link.href);
    if (file) {
      if (file.size > 16 * 1024 * 1024) { port.postMessage('{}'); return true; }
      const reader = new FileReader();
      reader.onload = () => send(reader.result.split(',')[1]);
      reader.readAsDataURL(file);
    } else if (/^data:[^,]*;base64,/.test(link.href)) {
      send(link.href.split(',')[1]);
    } else return false;
    return true;
  }
  const click = HTMLAnchorElement.prototype.click;
  HTMLAnchorElement.prototype.click = function () { if (!save(this)) click.call(this); };
  document.addEventListener('click', e => {
    if (save(e.target.closest('a[download]'))) e.preventDefault();
  }, true);
});
