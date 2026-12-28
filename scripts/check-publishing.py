"""Check published posts and exercise the generator in an isolated site copy."""
from urllib.parse import unquote
import json
import shutil
import subprocess
from tempfile import TemporaryDirectory
from pathlib import Path
from xml.etree import ElementTree

from lxml import html
from PIL import Image

from publish import ROOT, SITE, publish


def check(root, assets=True):
    def document(path):
        return html.fromstring((root / path).read_text(encoding='utf8'))

    assert document('index.html').xpath('//meta[@name="google-site-verification"]/@content')
    blog = document('blog.html')
    categories = set(blog.xpath('//@data-blog-category'))
    catalogue = json.loads(subprocess.check_output([
        'node', '-e', "global.window={};require('./scripts/blog-posts.js');"
        "console.log(JSON.stringify(window.blogPosts))"], cwd=root))
    pages = [entry['url'] for entry in catalogue]
    assert pages == blog.xpath('//*[@id="blog-posts"]//a/@href'), 'Fallback order'
    assert sorted(pages) == sorted(p.name for p in root.glob('blogpost*.html')), 'Catalogue mismatch'
    locations = [el.text for el in ElementTree.parse(root / 'sitemap.xml').iterfind('.//{*}loc')]
    for entry in catalogue:
        path = entry['url']
        url = SITE + path
        assert locations.count(url) == 1, path
        assert entry['categories'] and set(entry['categories']) <= categories, path
        page = document(path)
        assert page.xpath('//link[@rel="canonical"]/@href') == [url], path
        assert page.xpath('//meta[@property="og:url"]/@content') == [url], path
        assert page.xpath('//script[@src="scripts/site-metrics.js"]'), path
        assert page.xpath('//footer//a[@href="privacy.html"]'), path
        assert page.xpath('//meta[@name="description"]/@content'), path
        assert page.xpath('//meta[@name="twitter:card"]/@content'), path
        schema = json.loads(page.xpath('//script[@type="application/ld+json"]/text()')[0])
        assert schema['@type'] == 'BlogPosting' and schema['url'] == url, path
        cover = page.xpath('//meta[@property="og:image"]/@content')[0]
        assert cover.startswith(SITE), path
        if assets:
            for asset in [entry['image'], entry.get('thumbnail', entry['image']), cover[len(SITE):]]:
                assert (root / unquote(asset)).is_file(), asset
    print('Checked', len(pages), 'articles')


def exercise():
    with TemporaryDirectory() as folder:
        private = Path(folder)
        root = private / 'site'
        root.mkdir()
        for pattern in ('blog*.html', 'index.html', 'sitemap.xml', 'scripts/blog*.js',
                        '_publishing/article.tpl', 'dist/css/*.css'):
            for source in ROOT.glob(pattern):
                target = root / source.relative_to(ROOT)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
        exif = Image.Exif()
        exif[274] = 6
        Image.new('RGB', (2400, 1200)).save(private / 'one.jpg', exif=exif)
        Image.new('RGB', (320, 240)).save(private / 'two.jpg')
        draft = private / 'draft.json'
        first = {'file': 'one.jpg', 'alt': 'Portrait & sky'}
        second = {'file': 'two.jpg', 'alt': 'Small landscape'}
        data = dict(slug='test-only', published='2026-12-27', title='Test & “snow”',
                    excerpt='A short introduction', description='Test </script> & café',
                    categories=['Photography'], tags=['testkeyword'],
                    blocks=[{'photos': [first]}, 'A <paragraph>', {'heading': 'Later'},
                            {'photos': [second, first], 'caption': 'Two views'}])
        for bad in [dict(alt=' '), dict(file='missing.jpg')]:
            data['blocks'][0]['photos'] = [dict(first, **bad)]
            draft.write_text(json.dumps(data))
            try:
                publish(draft, root, True)
            except (ValueError, FileNotFoundError):
                pass
            else:
                raise AssertionError(bad)
            assert not (root / 'images').exists()
        data['blocks'][0]['photos'] = [first]
        draft.write_text(json.dumps(data))
        page = publish(draft, root)
        assert not (root / page).exists()
        publish(draft, root, True)
        check(root, assets=False)
        article = html.fromstring((root / page).read_text(encoding='utf8'))
        assert article.xpath('//h1/text()') == [data['title']]
        assert article.xpath('//img/@loading') == ['eager', 'lazy', 'lazy']
        for tag, size in zip(article.xpath('//img'), [(1000, 2000), (320, 240), (1000, 2000)]):
            with Image.open(root / tag.get('src')) as image:
                assert image.size == size and not image.getexif()
            for candidate in tag.get('srcset').split(','):
                path, width = candidate.split()
                with Image.open(root / path) as image:
                    assert f'{image.width}w' == width
        try:
            publish(draft, root, True)
        except ValueError as error:
            assert 'already exists' in str(error)
        else:
            raise AssertionError('Duplicate accepted')
        print('Draft tests passed')
        # Exercise both Atlas modes in the isolated copy only.

        shutil.copyfile(ROOT / 'atlas.html', root / 'atlas.html')
        before = (root / 'atlas.html').read_bytes()
        data.update(slug='atlas-example', atlas='unknown-stop')
        draft.write_text(json.dumps(data))
        try:
            publish(draft, root, True)
        except ValueError as error:
            assert 'Atlas' in str(error)
        else:
            raise AssertionError('Unknown Atlas stop accepted')
        assert before == (root / 'atlas.html').read_bytes()
        for slug, spec in [('riga', 'riga'), ('sample-place', dict(
                place='sample-place', name='A & B', region='Test', lat=-21.1, lon=-3.2))]:
            data.update(slug='example-' + slug, atlas=spec, tags=['different'])
            draft.write_text(json.dumps(data))
            new_page = publish(draft, root, True)
            atlas = html.parse(str(root / 'atlas.html'))
            assert atlas.xpath(f'//article[@data-place="{slug}"]//a[@href="{new_page}"]')
            story = html.parse(str(root / new_page))
            assert story.xpath('//aside/a/@href') == ['atlas.html?place=' + slug]
        check(root, assets=False)
        yield root, page


def check_typography(browser, css):
    """Compare visible text against Bootstrap itself, including standalone pages."""
    pages = [p for p in sorted(ROOT.rglob('*.html'))
             if not set(p.relative_to(ROOT).parts) & {'node_modules', '.git'}
             and p.stat().st_size and '<body' in p.read_text().lower()]
    for width in (375, 1280):
        page = browser.new_page(viewport={'width': width, 'height': 812})
        page.route('https://**/*', lambda route: route.fulfill(body=css, content_type='text/css')
                   if route.request.url.endswith('/bootstrap.min.css') else route.abort())
        page.route('**/*', lambda route: route.abort() if route.request.resource_type in
                   ('image', 'media', 'font') else route.fallback())
        page.set_content('<body>Bootstrap</body>')
        page.add_style_tag(content=css)
        expected = page.evaluate('getComputedStyle(document.body).fontFamily')
        for path in pages:
            page.goto(path.as_uri())
            different = page.evaluate("""expected => Array.from(document.body.querySelectorAll('*'))
                .filter(e => !e.closest('pre,code,kbd,samp,svg,script,style,noscript')
                    && e.getClientRects().length
                    && (e.matches('input,select,textarea,button') ||
                        Array.from(e.childNodes).some(n => n.nodeType === 3 && n.textContent.trim()))
                    && getComputedStyle(e).fontFamily !== expected)
                .slice(0,5).map(e => [e.tagName, e.className, getComputedStyle(e).fontFamily])""", expected)
            assert not different, (path, width, different)
        print('Checked typography on', len(pages), 'pages at', width)
        page.close()


def browser_check(root, article, css):
    from playwright.sync_api import sync_playwright

    with sync_playwright() as driver:
        browser = driver.chromium.launch()
        check_typography(browser, css)
        for width in (375, 1280):
            page = browser.new_page(viewport={'width': width, 'height': 812})
            page.route('https://**/*', lambda route: route.abort())
            for filename in [article, 'blogpost9.html']:
                page.goto((root / filename).as_uri())
                page.evaluate('css => {const s=document.createElement("style"); s.textContent=css; document.head.prepend(s)}', css)
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), filename
                if filename == article:
                    for img in page.locator('figure img').all():
                        img.scroll_into_view_if_needed()
                        img.evaluate('img => img.decode()')
                        assert img.get_attribute('alt')
            for filename in ['folklore.html', 'blogpost10.html', 'blogpost11.html']:
                page.goto((ROOT / filename).as_uri())
                page.evaluate('css => {const s=document.createElement("style"); s.textContent=css; document.head.prepend(s)}', css)
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), filename
                assert page.locator('main h1').count() == 1
                for img in page.locator('main img').all():
                    img.evaluate('img => img.decode()')
                    assert img.get_attribute('alt')
            for term, category, target in [('Shuck', 'Folklore', 'blogpost10.html'),
                                           ('Dunwich', 'Folklore', 'blogpost11.html'),
                                           ('testkeyword', 'Photography', article),
                                           ('Riga', 'Travel', 'blogpost9.html')]:
                page.goto((root / 'blog.html').as_uri() + f'?search={term}&category={category}')
                assert page.locator(f'#blog-posts a[href="{target}"]').count(), term
            page.close()
        browser.close()


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--browser', type=Path, help='Path to Bootstrap 4.5.2 CSS')
    args = parser.parse_args()
    check(ROOT)
    for site, article in exercise():
        if args.browser:
            browser_check(site, article, args.browser.read_text())
