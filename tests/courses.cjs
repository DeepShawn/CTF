// Use the generated HTML as the only permitted network response.
const assert = require('node:assert/strict');
const pw = require('playwright');
const engine = process.env.BROWSER || 'chromium';
const html = process.env.CTFKIT_HTML || 'dist/CTFKit.html';

async function check() {
  const browser = await pw[engine].launch({executablePath: process.env.BROWSER_PATH || undefined});
  try {
    const page = await browser.newPage({viewport:{width:390, height:844}, isMobile:true, hasTouch:true});
    const root = 'https://offline.test/';
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    await page.route(/^https?:/, r => {
      if (r.request().url() === root) return r.fulfill({path:html,contentType:'text/html'});
      errors.push(r.request().url());
      return r.abort();
    });
    page.setDefaultTimeout(34000);
    await page.goto(root);
    await page.tap('.hero-shortcuts a[href="#/courses"]');
    await page.waitForSelector('[data-course-link]');
    const links = await page.locator('[data-course-link]').evaluateAll(items=>items.map(x=>x.dataset.courseLink));
    assert.equal(new Set(links).size,64);
    const query = page.locator('[data-filter-text]');
    await query.fill('point negation');
    assert.equal(await page.locator('[data-course-link]:visible').count(),1);
    await query.fill('');
    await page.tap('[data-chapter="intro"]');
    assert.equal(await page.locator('[data-course-link]:visible').count(),10);
    await page.tap('[data-course-link="ch-intro-10"]');
    await page.tap('#ch-done');
    await page.tap('.ch-crumb a');
    await page.waitForSelector('[data-course-link][data-complete]');
    assert.equal(await page.getAttribute('[data-chapter="intro"]','aria-pressed'),'true');
    await page.selectOption('[data-filter-group]', 'done');
    assert.equal(await page.locator('[data-course-link]:visible').count(),1);
    await page.selectOption('[data-filter-group]', '');
    await page.tap('.ch-tracks [data-chapter=""]');
    const frame = () => page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve()))));
    async function fits(name) {
      await frame();
      const over = await page.evaluate(()=>document.documentElement.scrollWidth-innerWidth);
      if (over>1) errors.push([name,over]);
    }
    for (const width of [320,390,768,1280]) {
      await page.setViewportSize({width, height:800});
      await fits('index '+width);
    }
    await page.setViewportSize({width:320,height:670});
    let passed = 0;
    for (const id of links) {
      await page.evaluate(s=>{location.hash='#/courses/'+s},id);
      await page.waitForSelector(`[data-lesson-key="${id}"]`);
      await page.locator('#ch-run').evaluate(b=>b.click());
      await page.waitForSelector('#ch-run:enabled');
      const status = await page.textContent('#ch-status');
      const output = await page.textContent('#ch-output');
      if (!status.includes('与预期一致') || output !== await page.textContent('#ch-expected')) {
        errors.push([id,status,output.slice(-480)]);
      } else passed++;
      await page.locator('#ch-print').evaluate(b=>b.click());
      await fits(id);
      if (id.endsWith('-01')) console.log(id, status);
    }
    console.log(engine, 'offline lesson output matches',passed,'/',links.length);
    await page.locator('#ch-next').evaluate(b=>b.scrollIntoView({block:'center'}));
    const before = await page.evaluate(()=>scrollY);
    await page.tap('#ch-next');
    await frame();
    assert(Math.abs(await page.evaluate(()=>scrollY) - before)<3);
    const [file] = await Promise.all([page.waitForEvent('download'),page.tap('#ch-save')]);
    assert.match(file.suggestedFilename(),/ch-elliptic-11-step-\d+\.png$/);
    await page.tap('#ch-python');
    await page.waitForSelector('#py-editor .cm-content');
    assert.match(await page.textContent('#py-editor .cm-content'),/residues/);
    assert.deepEqual(errors,[]);
  } finally {
    await browser.close();
  }
}
check().catch(e=>{console.error(e); process.exitCode=1;});
