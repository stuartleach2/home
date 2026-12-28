"""Run with the preview workflow's Chromium installation."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright, expect

server = ThreadingHTTPServer(('127.0.0.1', 0), SimpleHTTPRequestHandler)
Thread(target=server.serve_forever, daemon=True).start()
url = f'http://127.0.0.1:{server.server_port}/darkroom.html'
with sync_playwright() as driver:
    browser = driver.chromium.launch()
    for width in (390, 1366):
        page = browser.new_page(viewport=dict(width=width, height=900))
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto(url)
        expect(page.locator('#edit')).to_be_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.screenshot(path=f'darkroom-{width}.png', full_page=True)
        page.locator('#split').press('ArrowRight')
        expect(page.locator('#split')).to_have_value('51')
        page.click('#portrait')
        page.wait_for_function('document.querySelector("#edit").height > document.querySelector("#edit").width')
        page.locator('#mono').press('Home')
        expect(page.locator('#monoOut')).to_have_text('0%')
        page.locator('#contrast').press('ArrowRight')
        expect(page.locator('#contrastOut')).to_have_text('1%')
        page.click('#full')
        expect(page.locator('#split')).to_have_value('0')
        page.click('#reset')
        expect(page.locator('#square')).to_have_attribute('aria-pressed','true')
        expect(page.locator('#monoOut')).to_have_text('100%')
        expect(page.locator('#split')).to_have_value('50')
        page.wait_for_function('document.querySelector("#edit").height === document.querySelector("#edit").width')
        assert not errors, errors
        page.close()
    browser.close()
server.shutdown()
