const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const os = require('node:os');
const path = require('node:path');
const { spawn } = require('node:child_process');
const { randomBytes } = require('node:crypto');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');

const root = path.resolve(__dirname, '..');
const port = Number(process.env.BROWSER_TEST_PORT || 5051);
const base = `http://127.0.0.1:${port}`;
const pause = ms => new Promise(resolve => setTimeout(resolve, ms));
let server, browser, temporary;

async function checkLayout(page, name) {
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1);
  assert.equal(overflow, false, `Horizontal overflow in ${name}`);
  const clipped = await page.locator('button:visible').evaluateAll(buttons => buttons
    .filter(button => button.scrollWidth > button.clientWidth + 2)
    .map(button => button.textContent.trim()));
  assert.deepEqual(clipped, [], `Clipped buttons in ${name}`);
}

async function snapshot(page, name) {
  await checkLayout(page, name);
  await page.screenshot({ path: path.join(root, 'docs/screenshots', name + '.png'), fullPage: true,
    style: '#toast { visibility: hidden !important; }' });
}

async function main() {
  temporary = await fs.mkdtemp(path.join(os.tmpdir(), 'ai-travel-planner-browser-'));
  await fs.mkdir(path.join(root, 'docs/screenshots'), { recursive: true });
  const python = process.env.TEST_PYTHON || path.join(root,
    process.platform === 'win32' ? '.venv/Scripts/python.exe' : '.venv/bin/python');
  let logs = '';
  server = spawn(python, ['-c', "import runpy; runpy.run_path('tests/browser_server.py', run_name='__main__')"], {
    cwd: root, windowsHide: true,
    env: { ...process.env, BROWSER_TEST_PORT: String(port),
      BROWSER_TEST_DATABASE: 'sqlite:///' + path.join(temporary, 'test.db').replaceAll('\\', '/'),
      BROWSER_TEST_SECRET: randomBytes(32).toString('hex') },
    stdio: ['ignore', 'pipe', 'pipe'],
  });
  server.stdout.on('data', chunk => { logs += chunk; });
  server.stderr.on('data', chunk => { logs += chunk; });
  let ready = false;
  for (let attempt = 0; attempt < 40; attempt++) {
    if (server.exitCode !== null) throw Error('Test server failed: ' + logs);
    try { ready = (await fetch(base + '/api/session')).ok; } catch {}
    if (ready) break;
    await pause(200);
  }
  if (!ready) throw Error('Test server did not start: ' + logs);
  browser = await chromium.launch({ channel: process.env.BROWSER_CHANNEL || 'chrome', headless: true });
  const context = await browser.newContext({ viewport: { width: 1440, height: 1000 }, timezoneId: 'Asia/Kolkata' });
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.goto(base);
  await page.locator('#planner-form').waitFor();
  assert.equal(await page.locator('.brand-mark svg').count(), 1, 'Lucide icons are rendered');
  await page.locator('footer').scrollIntoViewIfNeeded();
  await page.waitForFunction(() => [...document.images].every(img => img.complete && img.naturalWidth > 0));
  await page.evaluate(() => window.scrollTo(0, 0));
  await snapshot(page, 'planner-desktop');

  await page.locator('[name=budget]').fill('23000');
  await page.locator('[name=notes]').fill('Vegetarian meals and a slower pace');
  await page.locator('[name=travellers]').selectOption('3');
  await page.locator('[data-action=destination][data-name=Goa]').click();
  assert.equal(await page.locator('[name=budget]').inputValue(), '23000');
  assert.equal(await page.locator('[name=notes]').inputValue(), 'Vegetarian meals and a slower pace');
  assert.equal(await page.locator('[name=travellers]').inputValue(), '3');
  await page.locator('[name=destination]').selectOption('Jaipur');
  assert.match(await page.locator('.location-tag').innerText(), /Jaipur/);
  const departure = new Date(); departure.setDate(departure.getDate() + 40);
  const start = departure.toLocaleDateString('en-CA', { timeZone: 'Asia/Kolkata' });
  await page.locator('[name=start_date]').fill(start);
  await page.locator('#planner-form [type=submit]').click();
  await page.locator('.day-card').first().waitFor();
  assert.equal(await page.locator('.day-card').count(), 3);
  await snapshot(page, 'itinerary-desktop');
  await page.getByRole('button', { name: 'Edit trip details', exact: true }).click();
  assert.equal(await page.locator('[name=budget]').inputValue(), '23000');
  await page.locator('#planner-form [type=submit]').click();
  await page.locator('[data-action=save]').waitFor();
  await page.locator('[data-action=save]').click();
  await page.locator('[data-action=auth-switch]').click();
  await page.locator('#auth-form [name=name]').fill('Browser traveller');
  await page.locator('#auth-form [name=email]').fill('traveller@browser.test');
  await page.locator('#auth-form [name=password]').fill('Browser-test-123');
  await page.locator('#auth-form [type=submit]').click();
  await page.waitForFunction(() => !document.querySelector('#dialog').open);
  await page.locator('[data-action=save]').click();
  await page.getByText('Saved · Version 1', { exact: true }).waitFor();

  await page.locator('.tabs [data-tab=budget]').click();
  await snapshot(page, 'budget-desktop');
  await page.locator('[data-tab=packing]').click();
  const firstCheck = page.locator('[data-packing="0"]');
  await firstCheck.check();
  assert.equal(await firstCheck.evaluate(el => document.activeElement === el), true, 'Packing retains focus');
  await page.locator('[data-tab=itinerary]').click();
  await page.locator('[data-tab=packing]').click();
  assert.equal(await page.locator('[data-packing="0"]').isChecked(), true);
  await page.evaluate(() => { window.print = () => { window.printedDays = document.querySelectorAll('.day-card').length; }; });
  await page.locator('[data-action=print]').click();
  assert.equal(await page.evaluate(() => window.printedDays), 3, 'Print includes the complete itinerary');
  assert.equal(await page.locator('.tabs [data-tab=packing]').getAttribute('class'), 'active');
  await page.setViewportSize({ width: 390, height: 844 });
  await snapshot(page, 'packing-mobile');
  assert.equal(await page.locator('.mobile-signout').isVisible(), true);
  await page.setViewportSize({ width: 1440, height: 1000 });

  await page.locator('[data-tab=assistant]').click();
  await page.locator('#chat-form [name=message]').fill('What is my budget?');
  await page.locator('#chat-form [type=submit]').click();
  await page.locator('.message').filter({ hasText: 'Demo assistant: estimated group expenses' }).waitFor();
  await page.locator('[data-action=revision][data-preset=economy]').click();
  await page.locator('[data-action=accept-revision]').waitFor();
  await page.locator('[data-action=accept-revision]').click();
  await page.getByText('Saved · Version 2', { exact: true }).waitFor();
  await page.locator('[data-tab=versions]').click();
  assert.equal(await page.locator('[data-action=version]').count(), 2);
  await page.locator('[data-action=version][data-version="1"]').click();
  await page.getByText('Saved · Version 1', { exact: true }).waitFor();
  await page.locator('[data-tab=weather]').click();
  await page.getByText('Check again closer to your trip', { exact: true }).waitFor();
  await page.locator('[data-action=feedback]').click();
  await page.locator('#feedback-form [name=rating]').selectOption('5');
  await page.locator('#feedback-form [name=comment]').fill('Clear itinerary and estimates');
  await page.locator('#feedback-form [type=submit]').click();
  await page.waitForFunction(() => !document.querySelector('#dialog').open);
  await page.locator('[data-action=nav][data-view=saved]').click();
  await page.locator('.saved-card').waitFor();
  await page.locator('#trip-search').fill('Goa');
  await page.getByText('No matching trips', { exact: true }).waitFor();
  await page.locator('#trip-search').fill('Jaipur');
  assert.equal(await page.locator('.saved-card').count(), 1);
  await page.locator('[data-action=open-trip]').click();
  await page.getByText('Saved · Version 2', { exact: true }).waitFor();
  const downloadEvent = page.waitForEvent('download');
  await page.locator('[data-action=export]').click();
  const download = await downloadEvent;
  assert.match(download.suggestedFilename(), /\.json$/);

  await page.locator('.profile [data-action=logout]').click();
  await page.locator('[data-view=planner].active').waitFor();
  await page.locator('.top-actions [data-action=auth]').click();
  await page.locator('#auth-form [name=email]').fill('admin@browser.test');
  await page.locator('#auth-form [name=password]').fill('Browser-test-123');
  await page.locator('#auth-form [type=submit]').click();
  await page.locator('[data-action=nav][data-view=admin]').waitFor();
  await page.locator('[data-action=nav][data-view=admin]').click();
  await page.getByRole('heading', { name: 'User accounts', exact: true }).waitFor();
  await snapshot(page, 'admin-desktop');
  assert.match(await page.locator('.admin-stack').innerText(), /Clear itinerary and estimates/);
  await page.locator('[data-action=nav][data-view=planner]').click();
  for (const width of [320, 390, 768, 1280]) {
    await page.setViewportSize({ width, height: 900 });
    await checkLayout(page, `planner ${width}`);
  }
  await page.setViewportSize({ width: 390, height: 844 });
  await snapshot(page, 'planner-mobile');
  await page.locator('[data-action=credits]').click();
  await page.locator('.credit-entry').first().waitFor();
  assert.equal(await page.locator('.credit-entry').count(), 6);
  assert.deepEqual(errors, [], 'No browser JavaScript errors');
  console.log('Browser workflow passed: forms, photos, accounts, save, budget, packing, chat, revisions, history, weather fallback, feedback, search, export and administration.');
  console.log('Layouts checked at 320, 390, 768, 1280 and 1440 pixels. Six screenshots saved in docs/screenshots.');
}

main().catch(error => { console.error(error.stack); process.exitCode = 1; }).finally(async () => {
  if (browser) await browser.close();
  if (server && server.exitCode === null) {
    server.kill();
    await new Promise(resolve => server.once('exit', resolve));
  }
  if (temporary) {
    assert.equal(path.dirname(path.resolve(temporary)), path.resolve(os.tmpdir()));
    assert.ok(path.basename(temporary).startsWith('ai-travel-planner-browser-'));
    await fs.rm(temporary, { recursive: true, force: true });
  }
});
