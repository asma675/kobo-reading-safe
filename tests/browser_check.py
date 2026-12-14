"""Optional Chromium smoke checks. Requires Playwright and Chromium."""
import subprocess,sys,time,pathlib,os
from playwright.sync_api import sync_playwright,expect
root=pathlib.Path(__file__).resolve().parents[1]
server=subprocess.Popen([sys.executable,str(root/'server.py'),'--port','8766'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
 time.sleep(.5)
 with sync_playwright() as p:
  browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'),args=['--no-sandbox'])
  page=browser.new_page(viewport={'width':1440,'height':1000},accept_downloads=True)
  errors=[];page.on('pageerror',lambda err:errors.append(str(err)))
  html=(root/'web/index.html').read_text().replace('<link rel="stylesheet" href="style.css">','<style>'+(root/'web/style.css').read_text()+'</style>').replace('<script defer src="core.js"></script>','').replace('<script defer src="app.js"></script>','');page.set_content(html);page.add_script_tag(content=(root/'web/core.js').read_text());page.add_script_tag(content=(root/'web/app.js').read_text());expect(page.get_by_role('heading',name='Keep your reading life safe.')).to_be_visible()
  page.screenshot(path=str(root/'preview.png'),full_page=True)
  page.locator('.nav[data-page=compare]').click();expect(page.get_by_text('5 findings · 0 new book records.')).to_be_visible()
  page.locator('#filter').select_option('High');expect(page.locator('tbody tr')).to_have_count(3)
  page.get_by_role('button',name='View saved text').first.click();expect(page.locator('dialog')).to_be_visible();expect(page.locator('dialog')).to_contain_text('Make room for the quiet things.');page.get_by_role('button',name='Close').click()
  with page.expect_download() as d:page.get_by_role('button',name='Export report').click()
  assert d.value.suggested_filename=='reading-safe-comparison.json'
  page.locator('.nav[data-page=library]').click();page.locator('#search').fill('quiet');expect(page.locator('.book')).to_have_count(1)
  page.locator('.nav[data-page=overview]').click();page.locator('#file').set_input_files(str(root/'samples/before.json'));expect(page.locator('#mode')).to_have_text('Local session');expect(page.get_by_text('Import both snapshots')).to_be_visible()
  with page.expect_file_chooser() as fc:page.locator('[data-import=after]').click()
  fc.value.set_files(str(root/'samples/after.json'));expect(page.get_by_text('5 potential changes need a closer look.',exact=False)).to_be_visible(timeout=10000)
  page.locator('.nav[data-page=compare]').click();expect(page.locator('tbody tr')).to_have_count(5)
  page.set_viewport_size({'width':390,'height':844});page.locator('.nav[data-page=overview]').click();assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
  assert not errors,errors
  browser.close()
 print('Browser smoke checks passed: navigation, filtering, saved text, export, search, JSON imports, mobile viewport.')
finally:server.terminate();server.wait(timeout=5)
