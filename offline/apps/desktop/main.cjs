const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {app, BrowserWindow, Menu, session, shell} = require('electron');

const html = path.join(__dirname, 'CTFKit.html');
const appURL = pathToFileURL(html).href;
const smokeTest = process.argv.includes('--ctfkit-smoke-test');

function isAppPage(url) {
  return url.split('#', 1)[0] === appURL;
}

function openResource(url) {
  if (typeof url === 'string' && url.startsWith('https://')) {
    void shell.openExternal(url).catch(() => {});
  }
}

async function checkWindow(window) {
  const result = await window.webContents.executeJavaScript(`(async () => {
    for (let attempt = 0; attempt < 240; attempt++) {
      if (document.querySelector('#py-status[data-state="ready"]')) {
        return document.title.includes('CTFKit');
      }
      if (document.querySelector('#py-status[data-state="error"]')) return false;
      await new Promise(resolve => setTimeout(resolve, 250));
    }
    return false;
  })()`);
  if (!result) throw new Error('Python 运行时未能加载');
  console.log('CTFKit desktop and its bundled Python runtime are ready.');
}

function openWindow() {
  const window = new BrowserWindow({
    width: 1120,
    height: 790,
    minWidth: 400,
    minHeight: 520,
    show: false,
    title: 'CTFKit',
    icon: path.join(__dirname, 'icon.png'),
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      sandbox: true,
    },
  });
  window.webContents.setWindowOpenHandler(({url}) => {
    openResource(url);
    return {action: 'deny'};
  });
  window.webContents.on('will-navigate', (event, url) => {
    if (!isAppPage(url)) {
      event.preventDefault();
      openResource(url);
    }
  });
  if (!smokeTest) window.once('ready-to-show', () => window.show());

  void window.loadFile(html).then(async () => {
    if (smokeTest) {
      await checkWindow(window);
      app.exit(0);
    }
  }).catch(error => {
    console.error(error.message);
    app.exit(1);
  });
}

app.whenReady().then(() => {
  session.defaultSession.setPermissionRequestHandler((_contents, permission, done) => {
    done(permission === 'clipboard-sanitized-write');
  });
  Menu.setApplicationMenu(Menu.buildFromTemplate([
    {label: '文件', submenu: [{role: 'quit', label: '退出'}]},
    {label: '编辑', role: 'editMenu'},
    {label: '视图', submenu: [{role: 'resetZoom', label: '实际大小'}, {role: 'zoomIn', label: '放大'},
      {role: 'zoomOut', label: '缩小'}, {role: 'togglefullscreen', label: '全屏'}]},
  ]));
  openWindow();
  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) openWindow();
  });
});

app.on('window-all-closed', () => app.quit());
