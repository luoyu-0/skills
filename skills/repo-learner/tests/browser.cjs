// 可选开发检查：使用已安装的 Playwright 与浏览器，不下载任何资源。
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {spawnSync} = require('node:child_process');
const {chromium} = require('playwright');

(async () => {
  const result = spawnSync(process.env.PYTHON || 'python', [path.join(__dirname, 'prepare_preview.py')], {encoding:'utf8'});
  assert.equal(result.status, 0, result.stderr);
  const sample = JSON.parse(result.stdout);
  const browser = await chromium.launch({headless:true, ...(process.env.BROWSER_PATH ? {executablePath:process.env.BROWSER_PATH} : {})});
  try {
    const page = await browser.newPage({viewport:{width:1440,height:1000}});
    const errors = [], external = [];
    page.on('pageerror', error => errors.push(error.message));
    page.on('request', request => {if(/^https?:/.test(request.url()))external.push(request.url());});
    await page.goto(pathToFileURL(path.join(sample.directory,'index.html')).href);
    await page.getByRole('heading',{name:'订单教学样例',exact:true}).waitFor();
    await page.screenshot({path:path.join(sample.repository,'desktop.png'),fullPage:true});
    await page.locator('nav').getByRole('link',{name:'订单入口',exact:true}).click();
    await page.getByRole('heading',{name:'订单入口',exact:true}).waitFor();
    for(const title of ['基础知识','业务与模块','流程与协作','架构与设计']) assert.equal(await page.locator('main').getByRole('heading',{name:title,exact:true}).count(),1);
    await page.locator('main').getByRole('link',{name:'通过参数传入库存依赖',exact:true}).click();
    await page.getByRole('heading',{name:'收益',exact:true}).waitFor();
    await page.locator('main .evidence-links').getByRole('link',{name:'order.py',exact:true}).click();
    assert.match(await page.locator('main pre').innerText(),/reserve/);
    await page.locator('#search').fill('库存');
    assert.ok(await page.locator('#results a').count() >= 3);
    await page.locator('#search').fill('不存在的学习关键词');
    assert.match(await page.locator('#results').innerText(),/0 个/);
    await page.locator('#search').fill('');
    await page.evaluate(()=>location.hash='reservation');
    await page.getByRole('heading',{name:'创建订单与预留库存',exact:true}).waitFor();
    assert.equal(await page.locator('svg[aria-label="消息时序图"]').count(),1);
    await page.evaluate(()=>location.hash='coverage');
    await page.getByRole('heading',{name:'覆盖与版本',exact:true}).waitFor();
    assert.match(await page.locator('main').innerText(),/四层均有内容/);
    await page.setViewportSize({width:390,height:844});
    await page.evaluate(()=>location.hash='home');
    await page.getByRole('heading',{name:'订单教学样例',exact:true}).waitFor();
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth <= innerWidth));
    await page.screenshot({path:path.join(sample.repository,'mobile.png'),fullPage:true});
    await page.locator('nav').getByRole('link',{name:'库存管理',exact:true}).click();
    await page.getByRole('heading',{name:'库存管理',exact:true}).waitFor();
    // 所有已生成条目都可通过稳定 ID 直接访问。
    const data = JSON.parse(fs.readFileSync(path.join(sample.directory,'analysis.json'),'utf8'));
    for(const group of ['modules','topics','flows','designs','evidence']) for(const obj of data[group]) {
      await page.evaluate(id=>location.hash=id,obj.id);
      await page.waitForFunction(id=>location.hash==='#'+id && !document.querySelector('main').textContent.includes('未找到这个学习条目'),obj.id);
    }
    assert.deepEqual(errors,[]); assert.deepEqual(external,[]);
    console.log(JSON.stringify({passed:true,checks:['离线打开','模块四层导航','设计专题','证据','搜索','时序图','覆盖','窄屏','稳定链接','无外部请求'],...sample}));
  } finally {await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
