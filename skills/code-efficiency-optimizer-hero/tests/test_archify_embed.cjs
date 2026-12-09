// Verify genuine Archify artifacts in a generated comparison edition.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const http = require('node:http');
const {pathToFileURL} = require('node:url');
const {chromium} = require(process.env.HERO_PLAYWRIGHT_MODULE || 'playwright-core');
const root = path.resolve(process.argv[2]);

async function checkFrame(locator) {
  await locator.scrollIntoViewIfNeeded();
  const frame = await (await locator.elementHandle()).contentFrame();
  await frame.locator('.diagram-container > svg').waitFor({state:'visible'});
  await frame.evaluate(() => document.fonts.ready);
  let metrics;
  for (let i=0;i<12;i++) {
    metrics = await frame.evaluate(() => {
      const box = document.querySelector('.diagram-container').getBoundingClientRect();
      const svg = document.querySelector('.diagram-container > svg').getBoundingClientRect();
      return {embed:document.documentElement.dataset.embed, h:innerHeight,w:innerWidth,
        scroll:document.documentElement.scrollHeight, bottom:box.bottom, svgBottom:svg.bottom, svgRight:svg.right};
    });
    if (metrics.bottom<=metrics.h+2 && metrics.svgBottom<=metrics.h+2 && metrics.scroll<=metrics.h+2) break;
    await new Promise(resolve=>setTimeout(resolve,100));
  }
  assert.equal(metrics.embed,'true');
  assert.ok(metrics.bottom<=metrics.h+2 && metrics.svgBottom<=metrics.h+2 && metrics.scroll<=metrics.h+2,
    `clipped or nested-scroll Archify diagram: ${JSON.stringify(metrics)}`);
  assert.ok(metrics.svgRight<=metrics.w+2, `drawing wider than viewport: ${JSON.stringify(metrics)}`);
  return metrics.h;
}

(async()=>{
  let browser, server;
  try {
    browser=await chromium.launch({executablePath:process.env.HERO_CHROME_BIN || undefined,headless:true});
    const page=await browser.newPage({viewport:{width:1440,height:1000}});
    const errors=[];page.on('pageerror',e=>errors.push(e.message));
    server=http.createServer((req,res)=>{
      const target=path.resolve(root,'.'+decodeURIComponent(new URL(req.url,'http://localhost').pathname));
      if(!target.startsWith(root+path.sep)||!fs.existsSync(target)||!fs.statSync(target).isFile()){res.writeHead(404).end();return;}
      res.writeHead(200,{'Content-Type':target.endsWith('.html')?'text/html; charset=utf-8':'application/json'});
      res.end(fs.readFileSync(target));
    });
    await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
    const origins=[`http://127.0.0.1:${server.address().port}/`,pathToFileURL(root+path.sep).href];
    for(const origin of origins){
      await page.setViewportSize({width:1440,height:1000});
      await page.goto(new URL('index.html',origin).href);
      const frames=page.locator('iframe.diagram');
      assert.equal(await frames.count(),4);
      const desktop=[];
      for(let i=0;i<4;i++) desktop.push(await checkFrame(frames.nth(i)));
      assert.ok(new Set(desktop).size>1,`all diagrams have the same height: ${desktop}`);
      await page.setViewportSize({width:390,height:844});
      const mobile=[];
      for(let i=0;i<4;i++) mobile.push(await checkFrame(frames.nth(i)));
      assert.notDeepEqual(mobile,desktop,'diagram dimensions did not respond to viewport');
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=document.documentElement.clientWidth+1));
      await page.goto(new URL('components/prepare.html',origin).href);
      const first=page.locator('details.panel').filter({has:page.locator('iframe.diagram')}).first();
      await first.locator('summary').click();
      await checkFrame(first.locator('iframe.diagram'));
      await first.locator('summary').click();
      await first.locator('summary').click();
      await checkFrame(first.locator('iframe.diagram'));
      await first.getByRole('link',{name:'Open full diagram'}).click();
      const native=page.locator('#btn-theme');
      await native.waitFor({state:'visible'});
      assert.notEqual(new URL(page.url()).searchParams.get('embed'),'1');
      const before=await page.evaluate(()=>document.documentElement.dataset.theme);
      await native.click();
      assert.notEqual(await page.evaluate(()=>document.documentElement.dataset.theme),before,'native theme control no longer interactive');
      console.log(`Archify embed checks passed (${origin.startsWith('file:')?'file':'HTTP'}): desktop=${desktop.join(',')}, mobile=${mobile.join(',')}`);
    }
    assert.deepEqual(errors,[]);
  }finally{
    if(browser)await browser.close();
    if(server)await new Promise(resolve=>server.close(resolve));
  }
})().catch(error=>{console.error(error);process.exitCode=1;});
