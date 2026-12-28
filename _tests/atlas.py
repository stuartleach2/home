"""Exercise only the isolated atlas. Keep screenshots in CI artifacts."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright, expect

server = ThreadingHTTPServer(('127.0.0.1', 0), SimpleHTTPRequestHandler)
Thread(target=server.serve_forever, daemon=True).start()
url = f'http://127.0.0.1:{server.server_port}/atlas.html'

with sync_playwright() as driver:
    browser = driver.chromium.launch(args=['--enable-unsafe-swiftshader'])
    for width, height in [(390, 844), (1366, 900)]:
        page = browser.new_page(viewport=dict(width=width, height=height))
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.on('console', lambda msg: print(msg.text) if msg.type in ('warning','error') else None)
        page.goto(url)
        expect(page.locator('#sky')).to_be_visible()
        expect(page.locator('article:visible h2')).to_have_text('Kefalonia')
        page.wait_for_timeout(1300)
        page.screenshot(path=f'atlas-{width}.png', full_page=True)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.click('#play')
        expect(page.locator('#play')).to_contain_text('Pause')
        page.wait_for_timeout(2800)
        page.screenshot(path=f'atlas-flight-{width}.png', full_page=True)
        page.click('#play')
        expect(page.locator('#play')).to_contain_text('Play')
        page.emulate_media(reduced_motion='reduce')
        for i in range(page.locator('article').count()):
            page.select_option('#places', str(i))
            page.locator('article:visible img').evaluate('img => img.decode()')
            expect(page.locator('.pin.active')).to_be_visible()
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        expect(page.locator('article:visible h2')).to_have_text('Riga')
        page.click('#play')
        expect(page.locator('article:visible h2')).to_have_text('Kefalonia')
        page.click('#prev')
        expect(page.locator('article:visible h2')).to_have_text('Riga')
        page.click('#next')
        expect(page.locator('article:visible h2')).to_have_text('Kefalonia')
        assert not errors, errors
        page.close()

    page = browser.new_page()
    page.add_init_script('HTMLCanvasElement.prototype.getContext = () => null')
    page.goto(url)
    expect(page.locator('#sky')).to_be_hidden()
    page.click('#next')
    expect(page.locator('article:visible h2')).to_have_text('Southwold')
    plain = browser.new_page(java_script_enabled=False)
    plain.goto(url)
    expect(plain.locator('article:visible')).to_have_count(8)
    browser.close()
server.shutdown()
