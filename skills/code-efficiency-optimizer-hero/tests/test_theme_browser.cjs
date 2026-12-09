// Optional browser smoke test. No browser dependencies are bundled with the skill.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const http = require('node:http');
const { pathToFileURL } = require('node:url');
const { execFileSync } = require('node:child_process');
const { chromium } = require(process.env.HERO_PLAYWRIGHT_MODULE || 'playwright-core');

const skill = path.resolve(__dirname, '..');
const root = fs.mkdtempSync(path.join(os.tmpdir(), 'hero-theme-'));
const screens = process.env.HERO_THEME_SCREENSHOTS;
const palette = {
  light: {paper:'#f5f7fa',surface:'#ffffff',ink:'#172437',muted:'#58677c',line:'#dbe3ec',nav:'#101e30','nav-text':'#c7d4e4',blue:'#1764c0',teal:'#087f71',soft:'#eaf4f3',code:'#eef2f7',before:'#8898ad',after:'#1764c0',shadow:'0 10px 35px #15233a07'},
  dark: {paper:'#101923',surface:'#162331',ink:'#e5edf7',muted:'#a9b9cc',line:'#304052',nav:'#0b131d','nav-text':'#c7d4e4',blue:'#7cb5ff',teal:'#6fd2bc',soft:'#153631',code:'#213244',before:'#8b9cb2',after:'#7cb5ff',shadow:'none'},
};
const rgb = hex => `rgb(${[1,3,5].map(i => parseInt(hex.slice(i,i+2), 16)).join(', ')})`;

function generate(example, edition) {
  execFileSync(process.env.PYTHON || 'python3', ['-B', path.join(skill,'scripts/render_wiki.py'),
    path.join(skill,`examples/catalog-matrix-${example}.json`), '--output', path.join(root,edition)]);
}

async function theme(page, expected) {
  const actual = await page.evaluate(keys => {
    const css = getComputedStyle(document.documentElement);
    return { theme: document.documentElement.dataset.theme, scheme: css.colorScheme,
      palette: Object.fromEntries(keys.map(k => [k,css.getPropertyValue('--'+k).trim()])) };
  }, Object.keys(palette[expected]));
  assert.equal(actual.theme, expected);
  assert.equal(actual.scheme, expected);
  assert.deepEqual(actual.palette, palette[expected]);
  assert.equal(await page.locator('#theme-toggle').getAttribute('aria-pressed'), String(expected === 'dark'));
  assert.equal(await page.locator('.wiki-nav').evaluate(el => getComputedStyle(el).backgroundColor), rgb(palette[expected].nav));
}

async function timings(page, expected) {
  assert.ok(await page.locator('.timing-legend:visible').count());
  const colors = await page.locator('.timing-legend').first().evaluate(el => {
    const fill = selector => getComputedStyle(el.querySelector(selector+' i'));
    return {
      inline:fill('.stage-bar').backgroundColor,
      wait:fill('.stage-bar-wait').backgroundColor,
      parallel:fill('.stage-bar-parallel').backgroundImage,
      subtotal:fill('.stage-bar-subtotal').backgroundColor,
      track:getComputedStyle(el.querySelector('.stage-bar')).backgroundColor,
      height:getComputedStyle(el.querySelector('.stage-bar')).height,
    };
  });
  assert.equal(colors.inline,'rgb(55, 123, 200)');
  assert.equal(colors.wait,'rgb(199, 131, 36)');
  assert.match(colors.parallel,/repeating-linear-gradient\(135deg, rgb\(55, 123, 200\) 0px, rgb\(55, 123, 200\) 4px, rgb\(118, 166, 220\) 4px, rgb\(118, 166, 220\) 8px\)/);
  assert.equal(colors.subtotal,'rgb(101, 85, 169)');
  assert.equal(colors.track,'rgba(137, 154, 173, 0.333)');
  assert.equal(colors.height,'7px');
  for (const series of ['before','after']) {
    const bar = page.locator(`.series-bar.series-${series} i`).first();
    if (await bar.count()) assert.equal(await bar.evaluate(el => getComputedStyle(el).backgroundColor),rgb(palette[expected][series]));
  }
  const chart = page.locator('.series-chart').first();
  if (await chart.count()) {
    const before = await chart.locator('.series-bar.series-before').boundingBox();
    const after = await chart.locator('.series-bar.series-after').boundingBox();
    assert.ok(Math.abs(before.x-after.x)<1 && Math.abs(before.width-after.width)<1,
      'before and after must have the same bar origin and scale');
  }
}

async function noOverflow(page) {
  const { width, scroll } = await page.evaluate(() => ({width:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth}));
  assert.ok(scroll <= width+1, `page horizontal overflow ${scroll} > ${width}`);
}

async function screenshot(page, name) {
  if (!screens) return;
  fs.mkdirSync(screens,{recursive:true});
  await page.screenshot({path:path.join(screens,name+'.png'),fullPage:false});
}

(async () => {
  let browser, server;
  try {
    generate('baseline','baseline'); generate('comparison','round-001');
    browser = await chromium.launch({executablePath:process.env.HERO_CHROME_BIN || undefined,headless:true});
    const context = await browser.newContext({viewport:{width:1440,height:1000},colorScheme:'dark'});
    const page = await context.newPage();
    const errors=[]; page.on('pageerror', e => errors.push(e.message));
    const file = name => pathToFileURL(path.join(root,name)).href;
    await page.goto(file('baseline/index.html'));
    await theme(page,'light'); await timings(page,'light'); await noOverflow(page);
    const breakdown = page.locator('details.functional-panel');
    assert.ok(await breakdown.locator('table').isVisible());
    await breakdown.locator('summary').click();
    assert.equal(await breakdown.locator('table').isVisible(),false);
    await breakdown.locator('summary').click();
    assert.ok(await breakdown.locator('table').isVisible());
    await page.evaluate(() => window.scrollTo(0,0));
    await screenshot(page,'baseline-light');
    await page.locator('#theme-toggle').click(); await theme(page,'dark'); await timings(page,'dark');
    await page.reload(); await theme(page,'dark');
    await page.locator('a[href*="components/prepare.html"]').first().click();
    await theme(page,'dark'); await timings(page,'dark');
    const sourceExcerpt = page.locator('details').filter({has:page.locator('summary',{hasText:'Source excerpt'})}).first();
    await sourceExcerpt.locator('summary').click();
    assert.ok(await sourceExcerpt.locator('pre').isVisible());
    await page.locator('#theme-toggle').click(); await theme(page,'light');
    await page.getByRole('link',{name:'Overview',exact:true}).click(); await theme(page,'light');
    await page.goto(file('round-001/index.html'));
    await theme(page,'light'); await timings(page,'light'); await noOverflow(page);
    await screenshot(page,'comparison-light');
    await page.locator('#theme-toggle').click(); await theme(page,'dark'); await timings(page,'dark');
    await page.locator('#case-matrix').scrollIntoViewIfNeeded(); await screenshot(page,'matrix-dark');
    const buffered = page.locator('details.case-panel').filter({hasText:'Buffered output'});
    if (!(await buffered.getAttribute('open'))) await buffered.locator('summary').click();
    assert.ok(await buffered.locator('.stage-bar-parallel:visible').count());
    const over = buffered.locator('.stage-cell').filter({hasText:'125.0%'}).first();
    assert.equal(await over.locator('i').getAttribute('style'),'width:100.000000%');
    await page.locator('a[href*="cases/large-buffered/components/writer-work.html"]').first().click();
    await theme(page,'dark'); await timings(page,'dark');
    assert.ok(await page.locator('.card .stage-bar-parallel:visible').count());
    await screenshot(page,'component-dark');
    await page.setViewportSize({width:390,height:844}); await noOverflow(page);
    await screenshot(page,'component-mobile-dark');
    await page.getByRole('link',{name:'Overview',exact:true}).click(); await theme(page,'dark'); await noOverflow(page);
    await screenshot(page,'case-mobile-dark');
    await page.locator('#theme-toggle').click(); await theme(page,'light'); await noOverflow(page);
    // Verify same-origin persistence on HTTP independently of file query propagation.
    server = http.createServer((req,res) => {
      const target = path.resolve(root,'.'+new URL(req.url,'http://localhost').pathname);
      if (!target.startsWith(root+path.sep) || !fs.existsSync(target) || !fs.statSync(target).isFile()) {res.writeHead(404).end();return;}
      res.writeHead(200,{'Content-Type':target.endsWith('.html')?'text/html; charset=utf-8':'application/json'});
      res.end(fs.readFileSync(target));
    });
    await new Promise(resolve => server.listen(0,'127.0.0.1',resolve));
    await page.goto(`http://127.0.0.1:${server.address().port}/round-001/index.html`);
    await theme(page,'light'); await noOverflow(page);
    await page.locator('#theme-toggle').click(); await theme(page,'dark');
    await page.locator('a[href*="components/prepare.html"]').first().click(); await theme(page,'dark');
    await page.reload(); await theme(page,'dark');
    assert.deepEqual(errors,[]);
    await context.close();
    console.log('Theme browser smoke passed: exact light/dark palettes and timing colours, file/HTTP persistence, capped overlap, mobile layout and navigation.');
  } finally {
    if (browser) await browser.close();
    if (server) await new Promise(resolve => server.close(resolve));
    fs.rmSync(root,{recursive:true,force:true});
  }
})().catch(e => { console.error(e); process.exitCode=1; });
