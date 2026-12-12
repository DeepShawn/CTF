// Run after build_portable.py. Uses Playwright, with every external request blocked.
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const {pathToFileURL} = require('node:url');
const path = require('node:path');
const pw = require('playwright');
const engine = process.env.BROWSER || 'chromium';
const html = path.resolve(process.env.CTFKIT_HTML || 'dist/CTFKit.html');

async function check() {
  const browser = await pw[engine].launch({executablePath: process.env.BROWSER_PATH || undefined});
  const context = await browser.newContext({offline: engine !== 'webkit', viewport: {width: 1360, height: 900}});
  const p = await context.newPage();
  const errors = [], external = [];
  p.on('pageerror', e => errors.push(e.message));
  p.setDefaultTimeout(45000);
  const root = engine !== 'firefox' ? 'https://offline.test/' : pathToFileURL(html).href;
  await p.route(/^https?:/, route => {
    if (route.request().url() === root) return route.fulfill({path: html, contentType: 'text/html'});
    external.push(route.request().url());
    return route.abort();
  });
  const el = id => p.locator('#py-' + id);
  const panel = name => p.click('[data-py-view="' + name + '"]');
  const output = () => el('output').textContent();
  const done = () => p.waitForSelector('#py-run:enabled');
  const edit = async text => {
    const area = p.locator('#py-editor .cm-content');
    await area.click();
    await p.keyboard.press('ControlOrMeta+a');
    await p.keyboard.insertText(text);
  };
  async function run(mode = 'run', ok = true) {
    await el(mode).click();
    await done();
    const state = await el('session-status').getAttribute('data-state');
    assert.equal(state, ok ? 'ok' : 'error', await output());
  }
  async function enter(command) {
    await el('command').fill(command);
    await el('command').press('Enter');
    await done();
  }
  try {
    await p.goto(root);
    await p.fill('#home-search','Python 工作台');
    await p.click('#home-cats [data-tool="python"]');
    await el('editor').waitFor();
    assert.match(p.url(),/#\/python$/);
    await run();
    assert.match(await output(), /SGVsbG8sIENURktpdCE=/);
    await enter('message.upper()');
    assert.match(await output(), /HELLO, CTFKIT!/);
    await enter('import asyncio\nawait asyncio.sleep(0)\n6*7');
    assert.match(await output(), /42\s*$/);
    await el('command').press('ArrowUp');
    assert.match(await el('command').inputValue(),/6\*7/);
    await el('command').fill('');
    console.log(engine, 'script, console, history and await passed');
    await el('examples').selectOption('s1');
    await run('trace');
    await el('next').click();
    assert.match(await el('frame').textContent(), /numbers/);
    await p.waitForSelector('.py-step-line');
    const capture = p.waitForEvent('download');
    await el('snapshot').click();
    assert.match((await capture).suggestedFilename(), /step-2.png/);
    await panel('variables');
    assert.match(await el('variables').textContent(), /total\s*int10/);
    await el('examples').selectOption('s2');
    await run();
    assert.match(await output(), /3 你好，小林/);
    await el('examples').selectOption('s4');
    await run();
    assert.match(await output(), /1 'hello world'\s+2 '42'/);
    console.log(engine,'trace, variables, PNG, stdin and argv passed');
    await el('settings').locator('summary').click();
    const wheel = require('node:child_process').execFileSync('python3', ['-c', [
      'import sys, zipfile',
      'with zipfile.ZipFile(sys.stdout.buffer, "w", zipfile.ZIP_DEFLATED) as archive:',
      '    archive.writestr("tinycalc/__init__.py", "def twice(x): return x*2")',
      '    archive.writestr("tinycalc-1.0.dist-info/WHEEL", "Wheel-Version: 1.0")',
    ].join('\n')]);
    await el('load').setInputFiles([
      {name:'tinycalc-1.0-py3-none-any.whl', mimeType:'application/zip',buffer:wheel},
      {name:'helper.py', mimeType:'text/plain',buffer:Buffer.from('x = 42')},
      {name:'in.bin', mimeType:'application/octet-stream',buffer:Buffer.from([0,255,9])},
    ]);
    await p.locator('#py-files .py-file').filter({hasText:'in.bin'}).waitFor();
    await el('new').click();
    await el('rename').click();
    await el('name').fill('work.py');
    await el('name').press('Enter');
    await edit('from helper import x\nfrom tinycalc import twice\nfrom pathlib import Path\nimport ctfkit\nprint(twice(x), ctfkit.__version__)\nPath("out.bin").write_bytes(Path("in.bin").read_bytes()[::-1])');
    await run();
    assert.match(await output(), /84 0\./);
    await panel('files');
    const save = p.waitForEvent('download');
    await p.locator('.py-file').filter({hasText:'out.bin'}).getByText('下载').click();
    assert.deepEqual(await fs.readFile(await (await save).path()), Buffer.from([9,255,0]));
    console.log(engine,'multiple files, rename, wheel, ctfkit and binary round trip passed');
    if (await el('live').isChecked()) {
      await edit('print(input("名字?"))\nimport sys\nprint(repr(sys.stdin.readline()))');
      await el('run').click();
      await el('eof').waitFor();
      await el('command').fill('世界');
      await el('command').press('Enter');
      await p.waitForFunction(()=>document.querySelector('#py-output').textContent.split('世界').length===3);
      await el('eof').click();
      await done();
      assert.equal(await el('session-status').getAttribute('data-state'),'ok',await output());
      assert.match(await output(), /''\s*$/);
      console.log(engine,'interactive input and EOF passed');
    }
    await edit('x = 1\nprint(x / 0)');
    await run('run',false);
    assert.match(await output(), /line 2/);
    await p.waitForSelector('.py-error-line');
    assert.match(await el('help').textContent(), /分母/);
    await edit('print("started",flush=True)\nwhile True: pass');
    await el('run').click();
    await p.waitForFunction(()=>document.querySelector('#py-output').textContent.includes('started'));
    await el('stop').click();
    await done();
    assert.match(await el('session-status').textContent(), /停止/);
    await enter('2 ** 10');
    assert.match(await output(), /1024/);
    await el('restart').click();
    assert.equal(await output(),'');
    await edit('n = 17\nprint(n)');
    await p.keyboard.press('ControlOrMeta+Enter');
    await done();
    assert.match(await output(),/17/);
    await p.reload();
    await p.waitForSelector('#py-tabs [aria-pressed=true]');
    assert.equal(await p.textContent('#py-tabs [aria-pressed=true]'),'work.py');
    assert.match(await p.textContent('.cm-content'), /n = 17/);
    await p.click('[data-section=scripts]');
    await p.fill('#script-code', 'print("from library")');
    await p.click('#script-python');
    await p.waitForSelector('.cm-content');
    assert.match(await p.textContent('.cm-content'), /from library/);
    assert.equal(await p.locator('#py-tabs button').filter({hasText:'work.py'}).count(),1);
    console.log(engine,'error, stop, restart, shortcuts, restore and library handoff passed');
    for (const width of [320,375,390,768,920,1150,1440]) {
      await p.setViewportSize({width,height:820});
      await p.waitForTimeout(60);
      assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),width);
      for(const s of ['.py-source','.py-result','.py-tools','.py-top','.py-views','.py-meta','#py-shell']){
        assert.ok(await p.locator(s).evaluate(node=>node.scrollWidth <= node.clientWidth + 1), s+' overflow at '+width);
      }
    }
    assert.deepEqual(errors, []);
    assert.deepEqual(external, []);
    console.log(engine,'320–1440 px, no external requests or page errors');
  } catch (e) {
    console.error('Status:', await el('session-status').textContent({timeout: 1000}).catch(()=>'n/a'),
                  (await el('output').textContent({timeout: 1000}).catch(()=>''))?.slice(-500));
    throw e;
  } finally { await browser.close(); }
}
check().catch(e=>{console.error(e);process.exitCode=1;});
