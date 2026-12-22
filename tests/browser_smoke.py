"""Dev test: pip install playwright; playwright install chromium.
Serve repository on 8770 before running this script.
"""
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch(headless=True,args=['--no-sandbox']);page=b.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto('http://127.0.0.1:8770/');page.wait_for_function("document.querySelector('#version').textContent.includes('0.2.0')")
 page.locator('#query').fill('test golf');page.locator('#must').fill('under $100\nshipping');page.locator('#request button').click();assert page.locator('#links a').count()==5
 page.locator('#title').fill('<script>alert(1)</script>');page.locator('#url').fill('https://example.com/item');page.locator('#offer button').click();assert page.locator('#offers select').count()==2
 page.locator('#offers select').first.select_option('PASS');page.reload();page.locator('#history button').first.click();assert page.locator('#offers select').first.input_value()=='PASS';assert not errors,errors
 page.set_viewport_size({'width':360,'height':800});assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
 print('Browser tests PASS: request, links, candidate, condition, persistence, mobile width, no script errors')
 b.close()
