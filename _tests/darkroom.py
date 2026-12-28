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
        page = browser.new_page(device_scale_factor=3 if width == 390 else 1, viewport=dict(width=width, height=900))
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto(url)
        expect(page.locator('#edit')).to_be_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        expect(page.locator('#preset')).to_have_value('neutral')
        expect(page.locator('#preset option[value=stuart]')).to_have_count(0)
        # Compare with the whole responsive image, including on high-density phones.
        assert page.evaluate('''() => {
            const edit = document.querySelector('#edit');
            const ref = document.createElement('canvas');
            ref.width = edit.width;
            ref.height = edit.height;
            ref.getContext('2d').drawImage(document.querySelector('#source'), 0, 0, ref.width, ref.height);
            const pixels = c => c.getContext('2d').getImageData(0,0,c.width,c.height).data;
            const expected = pixels(ref);
            return pixels(edit).every((v,i) => Math.abs(v-expected[i]) <= 1);
        }''')
        page.screenshot(path=f'darkroom-{width}.png', full_page=True)
        page.locator('#split').press('ArrowRight')
        expect(page.locator('#split')).to_have_value('51')
        page.click('[aria-controls="framing"]')
        page.click('#portrait')
        page.wait_for_function('document.querySelector("#edit").height > document.querySelector("#edit").width')
        page.locator('#zoom').press('ArrowRight')
        expect(page.locator('#horizontal')).to_be_enabled()
        page.locator('#vertical').press('End')
        expect(page.locator('#verticalOut')).to_have_text('50%')
        page.select_option('#preset', 'mono')
        expect(page.locator('#monoOut')).to_have_text('100%')
        page.locator('#mono').press('Home')
        expect(page.locator('#monoOut')).to_have_text('0%')
        page.select_option('#preset', 'neutral')
        page.locator('#contrast').press('ArrowRight')
        expect(page.locator('#contrastOut')).to_have_text('1%')
        page.click('#full')
        expect(page.locator('#split')).to_have_value('0')
        page.click('#reset')
        expect(page.locator('#square')).to_have_attribute('aria-pressed','true')
        expect(page.locator('#preset')).to_have_value('neutral')
        expect(page.locator('#brightnessOut')).to_have_text('0%')
        expect(page.locator('#contrastOut')).to_have_text('0%')
        expect(page.locator('#zoom')).to_have_value('100')
        expect(page.locator('#split')).to_have_value('50')
        page.wait_for_function('document.querySelector("#edit").height === document.querySelector("#edit").width')
        for look in ('north', 'wash', 'dusk', 'neutral'):
            page.select_option('#preset', look)
            expect(page.locator('#preset')).to_have_value(look)
        page.click('[aria-controls="tone"]')
        page.click('#tryDusk')
        expect(page.locator('#blueOut')).to_have_text('60%')
        expect(page.locator('#goldOut')).to_have_text('35%')
        page.screenshot(path=f'darkroom-blue-{width}.png', full_page=True)
        for tool, sliders in [('tone', ['blue','gold','balance']),
                              ('light', ['highlights','shadows','brightness']),
                              ('colour', ['temperature','saturation']),
                              ('finish', ['vignette','grain'])]:
            page.click(f'[aria-controls="{tool}"]')
            for slider in sliders:
                page.locator('#'+slider).press('ArrowRight')
                value = page.locator('#'+slider).input_value()
                expect(page.locator('#'+slider+'Out')).to_have_text(value + '%')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert not errors, errors
        page.goto(url.replace('darkroom.html','darkroom/camera.html'))
        expect(page.locator('#preview')).to_be_visible()
        expect(page.locator('#loading')).to_be_hidden()
        expect(page.locator('#ev')).to_have_text('0 EV')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.screenshot(path=f'darkroom-lab-{width}.png', full_page=True)
        def sample():
            return page.locator('#preview').evaluate("""el => {
              const ctx = el.getContext('2d');
              return [ctx.getImageData(330,150,150,150),ctx.getImageData(320,410,120,48)]
                .map(img => img.data.reduce((a,b) => (31*a+b)|0,0));
            }""")
        initial = sample()
        page.click('[data-shot="0,4,2"]')
        shallow = sample()
        assert shallow[0] != initial[0] and shallow[1] == initial[1]
        page.click('[data-shot="3,0,2"]')
        fast = sample()
        assert fast[0] != initial[0] and fast[1] == initial[1]
        page.click('[data-shot="3,4,8"]')
        assert sample()[1] != initial[1]
        page.click('#challenge')
        expect(page.locator('#ev')).to_have_text('-2 EV')
        for control in ('aperture','iso'):
            page.click('#challenge')
            for _ in range(2):
                page.locator('#'+control).press('ArrowLeft' if control=='aperture' else 'ArrowRight')
            expect(page.locator('#ev')).to_have_text('0 EV')
        page.click('#original')
        expect(page.locator('#photo')).to_be_visible()
        page.click('#reset')
        expect(page.locator('#study')).to_have_attribute('aria-pressed','true')
        assert sample() == initial
        assert not errors, errors
        # Check both routes from Learning with the same Bootstrap version as the site.
        page.route('https://**/*', lambda route: route.abort())
        page.route('**/bootstrap.min.css', lambda route: route.fulfill(
            path='layout/node_modules/bootstrap/dist/css/bootstrap.min.css', content_type='text/css'))
        page.goto(url.replace('darkroom.html', 'tech.html'))
        cards = page.locator('#playground .play-card')
        expect(cards).to_have_count(2)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        for n, path in enumerate(('darkroom/camera.html', 'darkroom.html')):
            expect(cards.nth(n)).to_have_attribute('href', path)
            assert cards.nth(n).locator('img').evaluate('img => img.naturalWidth > 0')
        boxes = [cards.nth(n).bounding_box() for n in range(2)]
        assert (boxes[0]['y'] == boxes[1]['y']) == (width >= 768)
        page.locator('#playground').screenshot(path=f'darkroom-play-{width}.png', animations='disabled')
        page.close()
    browser.close()
server.shutdown()
