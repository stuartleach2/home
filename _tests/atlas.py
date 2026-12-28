"""Verify the atlas and the routes into it. Keep screenshots in CI artifacts."""
from pathlib import Path
from urllib.parse import urljoin
from xml.etree import ElementTree
from lxml import html
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright, expect

server = ThreadingHTTPServer(('127.0.0.1', 0), SimpleHTTPRequestHandler)
Thread(target=server.serve_forever, daemon=True).start()
url = f'http://127.0.0.1:{server.server_port}/atlas.html'

root = html.parse('atlas.html')
routes = {}
for article in root.xpath('//article'):
    slug = article.get('data-place')
    assert slug and slug not in routes
    routes[slug] = article.findtext('h2')
    for filename in article.xpath('a/@href'):
        back = html.parse(filename).xpath('//aside[@class="atlas-link"]/a/@href')
        assert back == ['atlas.html?place=' + slug], filename

locations = [e.text for e in ElementTree.parse('sitemap.xml').iterfind('.//{*}loc')]
assert locations.count('https://www.stuartleachphotography.com/atlas.html') == 1
for path in [*Path('.').glob('*.html'), Path('_publishing/article.tpl')]:
    nav = html.parse(str(path)).xpath('//nav//a/@href')
    if 'gallery.html' in nav:
        pos = nav.index('gallery.html')
        assert nav[pos:pos+3] == ['gallery.html', 'atlas.html', 'blog.html'], path

with sync_playwright() as driver:
    browser = driver.chromium.launch(args=['--enable-unsafe-swiftshader'])
    last = list(routes.values())[-1]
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
        expect(page.locator('article:visible h2')).to_have_text(last)
        page.click('#play')
        expect(page.locator('article:visible h2')).to_have_text('Kefalonia')
        page.click('#prev')
        expect(page.locator('article:visible h2')).to_have_text(last)
        page.click('#next')
        expect(page.locator('article:visible h2')).to_have_text('Kefalonia')
        for slug, name in routes.items():
            page.goto(url + '?place=' + slug)
            expect(page.locator('article:visible h2')).to_have_text(name)
            expect(page.locator('.pin.active')).to_have_attribute('data-name', name)
            assert page.locator('.pin.active').evaluate(
                'el => Math.abs(parseFloat(el.style.left)-50)<0.1 && Math.abs(parseFloat(el.style.top)-50)<0.1')

        page.route('https://**/*', lambda route: route.abort())
        page.goto(urljoin(url, 'index.html'))
        page.evaluate('css => {const s=document.createElement("style"); s.textContent=css; document.head.prepend(s)}',
                      Path('layout/node_modules/bootstrap/dist/css/bootstrap.min.css').read_text())
        page.add_script_tag(path='layout/node_modules/jquery/dist/jquery.min.js')
        page.add_script_tag(path='layout/node_modules/bootstrap/dist/js/bootstrap.bundle.min.js')
        assert page.locator(".atlas-feature h2, .atlas-feature p").evaluate_all(
            "nodes => nodes.length === 3 && nodes.every(el => getComputedStyle(el).color === 'rgb(255, 255, 255)')")
        preview = page.locator('.atlas-feature img')
        preview.scroll_into_view_if_needed()
        preview.evaluate('img => img.decode()')
        assert page.locator('.atlas-feature').evaluate('el => el.scrollWidth <= el.clientWidth')
        assert not page.locator('script[src*="atlas.js"]').count()
        page.locator('.atlas-feature').screenshot(path=f'atlas-home-{width}.png')
        if width < 992:
            page.locator('.navbar-toggler').click()
        expect(page.locator('nav a[href="atlas.html"]')).to_be_visible()
        page.locator('nav a[href="atlas.html"]').click()
        expect(page.locator('article:visible h2')).to_have_text('Kefalonia')
        assert not errors, errors
        page.close()

    page = browser.new_page()
    page.add_init_script('HTMLCanvasElement.prototype.getContext = () => null')
    page.goto(url)
    expect(page.locator('#sky')).to_be_hidden()
    page.click('#next')
    expect(page.locator('article:visible h2')).to_have_text('Southwold')
    page.goto(url + '?place=riga')
    expect(page.locator('article:visible h2')).to_have_text('Riga')
    page.goto(url + '?place=unknown')
    expect(page.locator('article:visible h2')).to_have_text('Kefalonia')
    plain = browser.new_page(java_script_enabled=False)
    plain.goto(url)
    expect(plain.locator('article:visible')).to_have_count(len(routes))
    browser.close()
server.shutdown()
