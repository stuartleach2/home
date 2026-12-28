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
        page.close()
    browser.close()
server.shutdown()
