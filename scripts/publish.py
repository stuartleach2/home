"""Prepare a new photographic essay from a private JSON draft."""
import argparse
import json
import re
from calendar import month_name
from datetime import date
from html import escape
from pathlib import Path
from string import Template
from tempfile import TemporaryDirectory

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
SITE = 'https://www.stuartleachphotography.com/'
AUTHOR = 'Stuart Leach'


def required(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('Expected non-empty text')
    return value.strip()


def photo(source, output, number, alt):
    with Image.open(source) as original:
        image = ImageOps.exif_transpose(original).convert('RGB')
    image.thumbnail((1600, 2000), Image.Resampling.LANCZOS)
    width, height = image.size
    image.info.clear()
    large = output / f'{number:02}.webp'
    image.save(large, quality=89)
    small = large
    candidates = f'images/{output.name}/{large.name} {width}w'
    if width > 800:
        small = output / f'{number:02}-800.webp'
        image.thumbnail((800, height), Image.Resampling.LANCZOS)
        image.save(small, quality=87)
        candidates = f'images/{output.name}/{small.name} 800w, ' + candidates
    src = f'images/{output.name}/{large.name}'
    loading = 'eager' if number == 1 else 'lazy'
    tag = (f'<img class="blog-img" src="{src}" srcset="{candidates}" '
           f'sizes="(max-width: 880px) 100vw, 800px" width="{width}" height="{height}" '
           f'alt="{escape(alt)}" loading="{loading}" decoding="async">')
    return tag, dict(image=src, imageWidth=width, imageHeight=height,
                     thumbnail=f'images/{output.name}/{small.name}', imageAlt=alt)


def metadata(entry, description, published):
    url = SITE + entry['url']
    image = SITE + entry['image']
    title = entry['title']
    data = {'@context': 'https://schema.org', '@type': 'BlogPosting',
            'headline': title, 'description': description, 'url': url,
            'image': image, 'mainEntityOfPage': url, 'inLanguage': 'en-GB',
            'datePublished': published.isoformat(),
            'author': {'@type': 'Person', 'name': AUTHOR, 'url': SITE + 'about.html'}}
    lines = [f'<title>{escape(title)}</title>', f'<link rel="canonical" href="{url}">',
             f'<meta name="description" content="{escape(description)}">']
    shared = {'title': title, 'description': description, 'image': image,
              'image:alt': entry['imageAlt']}
    for prefix, attr, fields in [
        ('og', 'property', dict(shared, url=url, type='article', locale='en_GB',
                                site_name='Stuart Leach Photography')),
        ('twitter', 'name', dict(shared, card='summary_large_image'))
    ]:
        for key, value in fields.items():
            lines.append(f'<meta {attr}="{prefix}:{key}" content="{escape(value)}">')
    schema = json.dumps(data, ensure_ascii=False).replace('<', r'\u003c')
    lines.append(f'<script type="application/ld+json">{schema}</script>')
    return '\n    '.join(lines)


def connect_atlas(spec, root, files, entry):
    """Link to a known stop or append one approved destination."""
    atlas = (root / 'atlas.html').read_text(encoding='utf8')
    new = isinstance(spec, dict)
    key = required(spec['place'] if new else spec)
    if not re.fullmatch('[a-z0-9]+(-[a-z0-9]+)*', key):
        raise ValueError('Invalid Atlas place key')
    if new:
        if f'data-place="{key}"' in atlas:
            raise ValueError('Existing destination. Use its place key alone.')
        name, region = (required(spec[k]) for k in ('name', 'region'))
        lat, lon = (spec[k] for k in ('lat', 'lon'))
        for value, limit in [(lat, 90), (lon, 180)]:
            if type(value) not in (float, int) or not -limit <= value <= limit:
                raise ValueError('Invalid Atlas coordinates')
        marker = '</article>\n</section>'
        if atlas.count(marker) != 1:
            raise ValueError('Check the Atlas section')
        card = (f'<article data-place="{key}" data-lat="{lat:.2f}" data-lon="{lon:.2f}">\n'
                f'<img loading="lazy" src="{entry["thumbnail"]}" alt="{escape(entry["imageAlt"])}">\n'
                f'<small>{escape(region)}</small><h2>{escape(name)}</h2>\n'
                f'<p>{escape(entry["excerpt"])}</p>\n')
        atlas = atlas.replace(marker, '</article>\n' + card + marker)
    # Match the static Atlas template and fail closed if its structure changes.
    matches = list(re.finditer(
        rf'<article data-place="{key}" data-lat="([-.0-9]+)" data-lon="([-.0-9]+)">(.*?)</article>',
        atlas, re.S))
    if len(matches) != 1 or f'href="{entry["url"]}"' in atlas:
        raise ValueError('Unknown or duplicate Atlas destination or story')
    stop = matches[0]
    lat, lon = map(float, stop.group(1, 2))
    heading = re.search(r'<h2>([^<]+)</h2>', stop[3])
    if not heading:
        raise ValueError('Missing Atlas heading')
    link = f'<a href="{entry["url"]}">{escape(entry["title"])}</a>\n'
    files['atlas.html'] = atlas[:stop.end(3)] + link + atlas[stop.end(3):]
    coords = (f'{abs(lat):.2f}° {"S" if lat < 0 else "N"} · '
              f'{abs(lon):.2f}° {"W" if lon < 0 else "E"}')
    aside = (f'<aside class="atlas-link" aria-label="Photographic atlas">\n'
             f'        <strong>{heading[1]}</strong> <span>{coords}</span>\n'
             f'        <a href="atlas.html?place={key}">Find this place on the Atlas '
             '<span aria-hidden="true">→</span></a>\n      </aside>\n    ')
    article = files[entry['url']]
    if article.count('</head>') != 1 or article.count('</main>') != 1:
        raise ValueError('Check the article template')
    files[entry['url']] = article.replace('</head>', '<link rel="stylesheet" href="atlas/links.css">\n</head>').replace('</main>', aside + '</main>')


def prepare(draft, root, stage):
    if draft.is_relative_to(root):
        raise ValueError('Keep the draft outside the repository')
    data = json.loads(draft.read_text(encoding='utf8'))
    slug = required(data['slug'])
    if not re.fullmatch('[a-z0-9]+(-[a-z0-9]+)*', slug):
        raise ValueError('Use a lowercase slug with letters, digits and hyphens')
    if (root / 'images' / slug).exists():
        raise ValueError('Image folder already exists')
    numbers = [int(p.stem[8:]) for p in root.glob('blogpost*.html') if p.stem[8:].isdigit()]
    page = f'blogpost{max(numbers, default=0)+1}.html'
    index, catalogue, sitemap = 'blog.html', 'scripts/blog-posts.js', 'sitemap.xml'
    files = {p: (root / p).read_text(encoding='utf8') for p in (index, catalogue, sitemap)}
    if any(page in value for value in files.values()):
        raise ValueError(f'{page} already referenced')
    categories = set(re.findall(r'data-blog-category="([^"]+)"', files[index]))
    for key in ('categories', 'tags', 'blocks'):
        if not isinstance(data[key], list) or not data[key]:
            raise ValueError(f'Expected a non-empty list for {key}')
    if not set(data['categories']) <= categories:
        raise ValueError(f'Choose categories from {sorted(categories)}')
    published = date.fromisoformat(data['published'])
    posted = f'{month_name[published.month]} {published.year}'
    title, excerpt = required(data['title']), required(data['excerpt'])
    entry = dict(title=title, url=page, posted=posted, excerpt=excerpt, author=AUTHOR,
                 authorUrl='about.html', categories=data['categories'],
                 tags=[required(tag) for tag in data['tags']])
    body = [f'<h1 class="h2 blog-post-title">{escape(title)}</h1>',
            f'<p class="blog-post-meta">{posted} by <a href="about.html">{AUTHOR}</a></p>',
            f'<p><strong>{escape(excerpt)}</strong></p>']
    output = stage / 'images' / slug
    output.mkdir(parents=True)
    number = 0
    for block in data['blocks']:
        if isinstance(block, str):
            body.append(f'<p>{escape(required(block))}</p>')
        elif set(block) == {'heading'}:
            body.append('<h2 class="h3">' + escape(required(block['heading'])) + '</h2>')
        elif 'photos' in block and block['photos'] and set(block) <= {'photos', 'caption'}:
            tags = []
            for item in block['photos']:
                source = (draft.parent / required(item['file'])).resolve()
                if not source.is_relative_to(draft.parent) or source.is_relative_to(root):
                    raise ValueError('Keep photographs in the private draft folder')
                number += 1
                tag, info = photo(source, output, number, required(item['alt']))
                if number == 1:
                    entry.update(info)
                tags.append(tag)
            layout = 'portrait' if info['imageHeight'] > info['imageWidth'] else 'wide'
            if len(tags) > 1:
                layout = 'group'
            caption = escape(block.get('caption', ''))
            if caption:
                caption = f'<figcaption class="blog-caption">{caption}</figcaption>'
            body.append(f'<figure class="{layout}"><div>{"".join(tags)}</div>{caption}</figure>')
        else:
            raise ValueError(f'Unknown block {block!r}')
    if not number:
        raise ValueError('Include a cover photograph')
    template = Template((root / '_publishing/article.tpl').read_text(encoding='utf8'))
    files[page] = template.substitute(metadata=metadata(entry, required(data['description']), published),
                                      article='\n            '.join(body), year=published.year)
    if 'atlas' in data:
        connect_atlas(data['atlas'], root, files, entry)
    obj = json.dumps(entry, ensure_ascii=False, indent=4).replace('\n', '\n    ')
    for path, marker, replacement in [
        (index, '<div id="blog-posts"><ul>', f'<div id="blog-posts"><ul>\n                    <li><a href="{page}">{escape(title)}</a></li>'),
        (catalogue, 'window.blogPosts = [', 'window.blogPosts = [\n    ' + obj + ','),
        (sitemap, '</urlset>', f'  <url><loc>{SITE}{page}</loc></url>\n</urlset>')
    ]:
        if files[path].count(marker) != 1:
            raise ValueError(f'Check insertion point in {path}')
        files[path] = files[path].replace(marker, replacement)
    for path, content in files.items():
        (stage / path).parent.mkdir(parents=True, exist_ok=True)
        (stage / path).write_text(content, encoding='utf8')
    return page, output, files


def publish(draft, root=ROOT, write=False):
    with TemporaryDirectory(dir=root if write else None) as tmp:
        stage = Path(tmp)
        page, output, files = prepare(draft.resolve(), root, stage)
        print('Writing' if write else 'Preview only', *files, 'images/' + output.name)
        if write:
            (root / 'images').mkdir(exist_ok=True)
            output.rename(root / 'images' / output.name)
            for path in files:
                (stage / path).replace(root / path)
        return page


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('draft', type=Path)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    publish(args.draft, write=args.write)
