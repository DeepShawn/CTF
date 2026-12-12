import {packager} from '@electron/packager';
import {copyFile, mkdtemp, readFile, rm, writeFile} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const [platform, htmlPath, output] = process.argv.slice(2);
if (!['linux', 'win32'].includes(platform) || !htmlPath || !output) {
  throw new Error('用法: node package-app.mjs linux|win32 path/to/CTFKit.html output-directory');
}

const here = path.dirname(fileURLToPath(import.meta.url));
const version = JSON.parse(await readFile(path.join(here, 'package.json'), 'utf8')).version;
const staging = await mkdtemp(path.join(tmpdir(), 'ctfkit-desktop-'));
try {
  await Promise.all([
    copyFile(path.resolve(htmlPath), path.join(staging, 'CTFKit.html')),
    copyFile(path.join(here, 'main.cjs'), path.join(staging, 'main.cjs')),
    copyFile(path.join(here, '../web/icons/ctfkit-512.png'), path.join(staging, 'icon.png')),
    copyFile(path.join(here, '../../LICENSE'), path.join(staging, 'LICENSE')),
    writeFile(path.join(staging, 'package.json'), JSON.stringify({name: 'ctfkit', version, main: 'main.cjs'})),
  ]);
  const packages = await packager({
    dir: staging,
    out: path.resolve(output),
    name: 'CTFKit',
    platform,
    arch: 'x64',
    electronVersion: '45.7.0',
    appCopyright: 'Copyright © 2026 DeepShawn',
    asar: true,
    prune: false,
    overwrite: true,
    win32metadata: {CompanyName: 'DeepShawn', FileDescription: 'CTFKit', ProductName: 'CTFKit'},
    ...(platform === 'win32' ? {icon: path.join(here, 'ctfkit.ico')} : {}),
  });
  for (const file of packages) console.log(file);
} finally {
  await rm(staging, {recursive: true, force: true});
}
