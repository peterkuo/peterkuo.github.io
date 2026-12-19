"""Build the GitHub Pages root. Read only public metadata and same-origin documents."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, unquote
from urllib.request import HTTPRedirectHandler, Request, build_opener
from xml.etree import ElementTree as ET
import json
import re
import time

BASE = Path(__file__).resolve().parent
ROOT = 'https://peterkuo.github.io/'
OWNER = 'peterkuo'
NS = 'http://www.sitemaps.org/schemas/sitemap/0.9'
API = f'https://api.github.com/users/{OWNER}/repos?type=owner&per_page=100&sort=full_name&page='
FEATURED = ('webApps', 'BlinkView')
ET.register_namespace('', NS)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def read(url):
    # Never follow a project redirect or forward credentials to another origin.
    if not (url.startswith(ROOT) or url.startswith(API)):
        raise ValueError(url)
    req = Request(url, headers={'User-Agent': 'peterkuo-pages-sitemap/1'})
    for delay in [0, 1, 3]:
        time.sleep(delay)
        try:
            with build_opener(NoRedirect).open(req, timeout=16) as r:
                if 'noindex' in r.headers.get('X-Robots-Tag','').lower():
                    return None
                data = r.read(50 * 1024**2 + 1)
                if len(data) > 50 * 1024**2:
                    raise ValueError('Larger than a sitemap: ' + url)
                return data.decode('utf-8-sig')
        except HTTPError as e:
            if e.code in (301, 302, 303, 307, 308, 404, 410):
                return None
            if e.code < 500 and e.code != 429 or delay == 3:
                raise
        except (URLError, TimeoutError):
            if delay == 3:
                raise


def discover(fetch):
    sites = set()
    page = 1
    while True:
        repos = json.loads(fetch(API + str(page)))
        if not isinstance(repos, list):
            raise ValueError('Invalid repository response')
        for item in repos:
            name = item['name']
            if (item.get('private', True) or not item.get('has_pages')
                    or item['owner']['login'].lower() != OWNER
                    or name.lower() == OWNER + '.github.io'
                    or not re.fullmatch(r'[\w.-]+', name, re.ASCII) or name in ('.','..')):
                continue
            sites.add(name)
        if len(repos) < 100:
            break
        page += 1
    if not set(FEATURED).issubset(sites):
        raise ValueError('Missing existing featured sites. Check API before deploying.')
    return sorted(sites, key=str.casefold)


class Head(HTMLParser):
    def __init__(self, body):
        super().__init__()
        self.skip, self.canonical, self.sitemaps = False, '', []
        self.feed(body)

    def handle_starttag(self, tag, attrs):
        a = {k: v or '' for k, v in attrs}
        if tag == 'meta':
            tokens = re.split(r'[\s,]+', a.get('content', '').lower())
            if a.get('name','').lower() in ('robots','googlebot','bingbot') and set(tokens) & {'none','noindex'}:
                self.skip = True
            if a.get('http-equiv','').lower() == 'refresh':
                self.skip = True
        if tag == 'link':
            if a.get('rel', '').lower() == 'canonical':
                self.canonical = a.get('href','')
            if a.get('rel', '').lower() == 'sitemap':
                self.sitemaps.append(a.get('href',''))


def inside(url, prefix):
    u = urlsplit(url)
    path = unquote(u.path)
    return (url.startswith(prefix) and not u.fragment and '\\' not in path
            and not any(p in ('.','..') for p in path.split('/')))


def read_map(url, prefix, data, fetch):
    """Only link to leaf sitemaps. Validate scope before listing them."""
    if re.search(r'<!DOCTYPE|<!ENTITY', data, re.I):
        raise ValueError('DTD not permitted')
    root = ET.fromstring(data)
    tag = {f'{{{NS}}}sitemapindex': 'sitemap', f'{{{NS}}}urlset': 'url'}.get(root.tag)
    if not tag:
        raise ValueError('Unknown map format')
    locs = [(el.findtext(f'{{{NS}}}loc') or '').strip() for el in root.findall(f'{{{NS}}}{tag}')]
    if not locs or len(locs) > 50000 or not all(inside(u,prefix) for u in locs):
        raise ValueError('Empty, oversized or out-of-scope sitemap')
    if tag == 'url':
        return {url: set(locs)}
    leaves = {}
    for child in sorted(set(locs)):
        content = fetch(child)
        if not content or re.search(r'<!DOCTYPE|<!ENTITY',content,re.I) or ET.fromstring(content).tag != f'{{{NS}}}urlset':
            raise ValueError('Missing or nested sitemap index')
        leaves.update(read_map(child,prefix,content,fetch))
    return leaves


@dataclass
class Site:
    name: str
    url: str
    maps: dict
    fallback: bool
    home: str = ''


def inspect_site(name, fetch):
    prefix = ROOT + name + '/'
    html = fetch(prefix)
    if not html:
        return None
    head = Head(html)
    if head.skip or head.canonical and not inside(absolute(head.canonical, prefix), prefix):
        return None
    maps = {}
    choices = [absolute(s, prefix) for s in head.sitemaps] + [prefix+'sitemap.xml', prefix+'sitemap-index.xml']
    for url in dict.fromkeys(choices):
        if not inside(url, prefix):
            continue
        doc = fetch(url)
        if doc:
            try:
                maps = read_map(url, prefix, doc, fetch)
            except (ValueError, ET.ParseError) as err:
                print(f'::warning::{name} skipped invalid map: {err}')
                continue
            break
    homepage = absolute(head.canonical, prefix) if head.canonical else prefix
    return Site(name, homepage, maps, not any(homepage in locs for locs in maps.values()), html)


def absolute(path, prefix):
    from urllib.parse import urljoin
    return urljoin(prefix, path)


def xml(urls, is_index=False):
    tag, item = ('sitemapindex', 'sitemap') if is_index else ('urlset', 'url')
    root = ET.Element(f'{{{NS}}}{tag}')
    for url in sorted(set(urls)):
        el = ET.SubElement(root, f'{{{NS}}}{item}')
        ET.SubElement(el, f'{{{NS}}}loc').text = url
    ET.indent(root, space='  ')
    return ET.tostring(root, encoding='utf-8', xml_declaration=True).decode() + '\n'


def render(sites, locale_src):
    by_name = {s.name: s for s in sites}
    if not all(n in by_name for n in FEATURED):
        raise ValueError('Featured page missing, keep previous deployment')
    # Read only the public directory's markup and JSON literal. Never run downloaded JS.
    entries = re.findall(r'<a class="entry[^"]*"\s+href="https://peterkuo\.github\.io/([\w.-]+)/"[^>]*>.*?<strong data-text="(app\d+)">', by_name['webApps'].home, re.S)
    if not entries or set(k for _,k in entries) != {'app'+str(i) for i in range(len(entries))}:
        raise ValueError('Incomplete directory markup')
    messages = json.JSONDecoder().raw_decode(locale_src.split('const messages =',1)[1].lstrip())[0]
    text = json.loads((BASE/'text.json').read_text('utf-8'))
    if len(text) != 18:
        raise ValueError('Check directory translations')
    links = {name:key for name,key in entries if name in by_name and name not in FEATURED}
    for name in sorted(set(by_name)-set(FEATURED)-links.keys(),key=str.casefold):
        links[name] = None
    labels = {}
    for lang, wording in text.items():
        m = messages[lang]
        labels[lang] = [m['name'],m['auto'],m['language'],m['directory'],m['download'],m['help'],
                        *wording,[m[k] if k else name for name,k in links.items()]]
        if len(wording)!=5 or any(not v for v in labels[lang][:-1]):
            raise ValueError(lang)
    tools = '\n'.join('<a class="tool" href="{}" data-kind="{}">{}</a>'.format(
        escape(by_name[name].url), 'app' if key else 'other', escape(title))
        for (name,key),title in zip(links.items(),labels['en'][-1]))
    template = (BASE/'home.html').read_text('utf-8')
    template = template.replace('__SECTION__','All projects' if None in links.values() else 'Browser tools')
    html = template.replace('<!--TOOLS-->',tools).replace('__TOTAL__',str(len(links)))
    html = html.replace('__TEXT__', json.dumps(labels,ensure_ascii=False).replace('<',r'\u003c'))
    maps = {link: urls for s in sites for link,urls in s.maps.items()}
    other = {ROOT} | {s.url for s in sites if s.fallback}
    print('Projects:', len(sites), 'leaf maps:', len(maps), 'unique URLs:', len(other.union(*maps.values())))
    print('Supplementary URLs:', ', '.join(sorted(other)))
    return {'index.html':html, 'sitemap.xml':xml(other),
            'sitemap-index.xml':xml([ROOT+'sitemap.xml', *maps], True),
            'robots.txt':'Sitemap: '+ROOT+'sitemap-index.xml\n'}


def build(fetch=read):
    names = discover(fetch)
    with ThreadPoolExecutor(max_workers=5) as pool:
        results = list(pool.map(lambda name:inspect_site(name,fetch), names))
    for name, result in zip(names,results):
        if not result:
            print('Skipped unpublished, redirected or excluded project:', name)
    return render([site for site in results if site],fetch(ROOT+'webApps/locales.js'))


if __name__ == '__main__':
    files = build()
    out = BASE/'dist'
    out.mkdir(exist_ok=True)
    for name,content in files.items():
        (out / name).write_text(content,encoding='utf-8',newline='\n')
    # Ignored, local portal for the webapp-kit preview catalog.
    (BASE/'index.html').write_text(files['index.html'],encoding='utf-8',newline='\n')
