// Run after build_portable.py with Playwright. Intercept all network traffic.
const assert = require('node:assert/strict');
const pw = require('playwright');
const engine = process.env.BROWSER || 'chromium';
const html = process.env.CTFKIT_HTML || 'dist/CTFKit.html';
const root = 'https://offline.test/';
const phones = [[320,568], [360,740], [375,812], [390,844], [412,915], [430,932]];

async function check() {
  const browser = await pw[engine].launch({executablePath: process.env.BROWSER_PATH || undefined});
  try {
    const page = await browser.newPage({isMobile: true, hasTouch: true, viewport: {width: 360, height: 700}});
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    await page.route(/^https?:/, route => route.request().url() === root ?
      route.fulfill({path: html, contentType: 'text/html'}) : route.abort());
    page.setDefaultTimeout(20000);
    const frame = () => page.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r()))));
    const y = () => page.evaluate(() => window.scrollY);
    async function route(slug) {
      await page.evaluate(s => { location.hash = '#/' + s; }, slug);
      await frame();
    }
    async function fit(context) {
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
      assert(overflow <= 1, context + ' overflow ' + overflow);
    }
    async function center(selector) {
      await page.locator(selector).first().evaluate(el => el.scrollIntoView({block: 'center'}));
      await frame();
      return y();
    }
    async function stays(selector) {
      const pos = await center(selector);
      assert(pos > 30, selector + ' must be tested away from the top');
      await page.locator(selector).first().tap();
      await frame();
      const after = await y();
      assert(Math.abs(pos - after) <= 2, selector + ' moved from ' + pos + ' to ' + after);
    }
    await page.goto(root);
    await page.waitForSelector('#py-status[data-state=ready]');
    for (const [width,height] of phones) {
      await page.setViewportSize({width,height});
      for (const section of ['', 'book', 'python', 'scripts', 'learn', 'kali', 'resources', 'profile',
        'tool/encoding.base64', 'tool/stego.qr', 'tool/stego.video', 'tool/modern.block']) {
        await route(section);
        await fit(width + ' ' + section);
        assert.equal(await page.locator('.section-tabs > :visible').count(), 5);
      }
    }
    console.log(engine, 'portrait layouts OK');
    await page.setViewportSize({width: 360, height: 700});
    await route('tool/encoding.base64');
    await stays('#example');
    await page.waitForSelector('#copy-out:enabled');
    await stays('#run');
    await page.waitForSelector('#copy-out:enabled');
    await stays('#clear');
    await stays('#example');
    await page.waitForSelector('#copy-out:enabled');
    await stays('[data-panel="p-source"]');
    await page.waitForSelector('#source-box pre');
    await stays('[data-panel="p-principle"]');
    await route('tool/modern.block/3.2.6');
    await page.waitForSelector('#copy-out:enabled');
    await stays('[data-panel="p-trace"]');
    await stays('[data-trace="start"]');
    await page.waitForSelector('.trace-frame .trace-variables');
    await stays('[data-trace="next"]');
    await fit('trace');
    console.log(engine, 'action buttons, tabs and steps keep scroll position');
    await page.tap('[data-section="book"]');
    await page.tap('[data-chapter="3"]');
    await page.fill('#book-query', '3.2.6');
    const entry = '[data-lesson="3.2.6"]';
    const pos = await center(entry);
    assert(pos > 40);
    await page.tap(entry);
    await page.waitForSelector('#tool-form');
    await page.tap('#back');
    await page.waitForSelector(entry);
    await frame();
    assert.equal(await page.inputValue('#book-query'), '3.2.6');
    assert.equal(await page.getAttribute('[data-chapter="3"]','aria-pressed'), 'true');
    assert(Math.abs(pos - await y()) <= 2, 'lost book position ' + pos + ' -> ' + await y());
    await page.tap('[data-section="book"]');
    await page.tap('#mobile-more');
    await page.tap('#mobile-menu button');
    assert(Math.abs(pos - await y()) <= 2, 'opening more moved the page');
    await page.tap('#mobile-more');
    await page.tap('#mobile-menu a[href="#/kali"]');
    await page.waitForSelector('#mobile-more[data-active]');
    await page.tap('[data-section="python"]');
    await page.tap('#py-trace');
    await page.waitForSelector('#py-next:enabled');
    await stays('#py-next');
    await fit('Python step');
    assert.deepEqual(errors, []);
    console.log(engine, 'book navigation, more menu and Python steps OK');
  } finally {
    await browser.close();
  }
}
check().catch(e => { console.error(e); process.exitCode = 1; });
