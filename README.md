# Stuart Leach Photography Website

Static photography portfolio and blog for [www.stuartleachphotography.com](https://www.stuartleachphotography.com/). The site is built from plain HTML, CSS, JavaScript, and image/audio assets so it can be served directly by GitHub Pages.

## Site overview

- `index.html` is the homepage.
- `gallery.html` links to the individual gallery rooms.
- `galleryroom*.html` files contain the current gallery collections.
- `blog.html` is the blog index page.
- `blogpost*.html` files are individual blog posts.
- `about.html` and `contact.html` are standalone information pages.
- `images/` contains newer grouped image collections and supporting media.
- Root-level image files are older gallery/blog assets that are still referenced by existing pages.
- `scripts/` contains small local JavaScript and maintenance scripts.
- `dist/css/styles.css` is reserved for shared styles, but most styling currently remains inline in the HTML pages.

## GitHub Pages deployment

The repository is designed to deploy as a GitHub Pages static site. The `CNAME` file configures the custom domain:

```text
www.stuartleachphotography.com
```

Avoid changing public file paths or deleting referenced assets unless all links are checked, because existing pages and external links may depend on them.

## Local preview

From the repository root, run a simple local web server:

```bash
python3 -m http.server 8000
```

Then open <http://localhost:8000/> in a browser.

## Link audit

Run the local link audit before committing changes:

```bash
python3 scripts/audit-links.py
```

The audit checks local links, scripts, stylesheets, images, and CSS `url(...)` references. It intentionally ignores external URLs, `mailto:`, `tel:`, data URLs, JavaScript URLs, and same-page hash links.

## Asset Structure

Current image and media assets are grouped under `images/` by collection or purpose:

```text
images/
├── aurora/
├── boats/
├── kefalonia/
├── kefalonianconversations/
├── misc/
├── music/
├── suffolk/
├── turtles/
└── waterfalls/
```

- New images should go in the most appropriate folder under `images/`.
- Avoid placing image files in the repository root.
- Preserve filenames unless all references are updated in the same PR.
- GitHub Pages is case-sensitive, so `.jpg` and `.JPG` are different files.
- Gallery pages may reference images directly from collection folders.
- Blog images may be referenced both in individual `blogpost*.html` files and in `scripts/blog-posts.js` metadata.
- When moving blog images, update both the post content and the metadata where relevant.

Run the link audit after moving or renaming assets:

```bash
python3 scripts/audit-links.py
```

## Blog posts

Blog posts currently use a hybrid static approach:

- `scripts/blog-posts.js` stores the metadata used to render the blog index cards on `blog.html`.
- Each `blogpost*.html` file is a standalone static post page.

When adding or changing a post, update both the individual `blogpost*.html` page and the corresponding entry in `scripts/blog-posts.js` so the blog index stays in sync.

## Publishing a photographic essay

Say “let’s do what we did with Riga” and share the story and photographs. The agent follows AGENTS.md.

Use a clean branch from main, Python 3.10+ and Node.js. Keep the virtual environment and private draft folder outside the checkout. Install dependencies with `python -m pip install pillow lxml`. Put draft.json beside the source photographs. Export originals in sRGB as JPEG or PNG first if needed.

~~~json
{
  "slug": "example-walk",
  "published": "2026-12-27",
  "title": "A walk in the snow",
  "excerpt": "The line that opens the story and appears on the blog card.",
  "description": "A short summary for search results and social previews.",
  "categories": ["Photography", "Reflections"],
  "tags": ["snow", "winter"],
  "blocks": [
    {"photos": [{"file": "cover.jpg", "alt": "Footprints crossing a snow-covered field"}]},
    "The first paragraph.",
    {"heading": "The way home"},
    {"photos": [
      {"file": "gate.jpg", "alt": "Frost on a wooden gate"},
      {"file": "lane.jpg", "alt": "A lane winding between white hedges"}
    ], "caption": "On the way home."}
  ]
}
~~~

Choose categories from blog.html. Use a fresh lowercase slug and the actual publication date. The first photograph supplies the cover and sharing image. Each string becomes a paragraph. Text is escaped. Add links or special formatting in the resulting HTML before review.

~~~sh
python scripts/publish.py ../private/draft.json
python scripts/publish.py ../private/draft.json --write
python scripts/audit-links.py
python scripts/check-publishing.py
git status --short
~~~

The first command lists the proposed files without changing the site. The second creates the next numbered article, WebP derivatives and updates the catalogue, HTML fallback and sitemap. Edit existing articles directly. The generator refuses an existing image directory. Never commit the private draft or the temporary test site.

The browser check uses local Bootstrap CSS and Chromium at 375 and 1280 pixels with external requests blocked. See the publishing workflow for installation and the optional `--browser` argument. Check the live mobile menu and social card separately.

### Optional Atlas connection

Leave out the atlas field for a story without a location. To add a link in both directions, include a top-level field such as `"atlas": "riga"` in the private draft. Reuse the exact data-place value from atlas.html.

For a new stop use a new key and approved, approximate public coordinates. This example illustrates the format only.

~~~json
"atlas": {"place":"cambridge","name":"Cambridge","region":"England","lat":52.21,"lon":0.12}
~~~

The new stop uses the first photograph, its alt text and the excerpt. It joins the end of the tour. Check the pin and both links in the preview branch. Never use sensitive locations or extract coordinates automatically.
