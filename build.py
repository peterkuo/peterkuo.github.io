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
import os
import re
import time

BASE = Path(__file__).resolve().parent
ROOT = 'https://peterkuo.github.io/'
OWNER = 'peterkuo'
NS = 'http://www.sitemaps.org/schemas/sitemap/0.9'
API = f'https://api.github.com/users/{OWNER}/repos?type=owner&per_page=100&sort=full_name&page='
FEATURED = ('webApps', 'BlinkView')
SUPPLEMENT = {'typing-test-zh'}
DIRECTORY_COMMIT = 'https://api.github.com/repos/peterkuo/webApps/commits/main'
ET.register_namespace('', NS)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def read(url):
    # Never follow a project redirect or forward credentials to another origin.
    if not (url.startswith(ROOT) or url.startswith(API) or url == DIRECTORY_COMMIT):
        raise ValueError(url)
    headers = {'User-Agent': 'peterkuo-pages-sitemap/1'}
    token = os.environ.get('GITHUB_TOKEN', '').strip()
    if token and url.startswith('https://api.github.com/'):
        headers['Authorization'] = 'Bearer ' + token
    req = Request(url, headers=headers)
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


def directory_entries(html):
    entries = re.findall(r'<a class="entry [a-z]+"(?:\s+data-region="[A-Z]{2}")?\s+href="https://peterkuo\.github\.io/([A-Za-z0-9][\w-]*)/"(?:\s+data-region="[A-Z]{2}")?>(?:(?!</a>).)*?<strong data-text="(app\d+)">', html, re.S)
    if (not entries or len(entries) != html.count('<a class="entry ')
            or len({n.lower() for n, _ in entries}) != len(entries)
            or any(n in FEATURED for n, _ in entries)
            or set(k for _, k in entries) != {'app'+str(i) for i in range(len(entries))}):
        raise ValueError('Incomplete directory markup')
    total = re.search(r'id="total">(\d+)</output>', html)
    if total and int(total[1]) != len(entries):
        raise ValueError('Directory count mismatch')
    return entries


def parse_locales(locale_src):
    dec = json.JSONDecoder()
    messages, pos = dec.raw_decode(locale_src, locale_src.index('{', locale_src.index('const messages =')))
    for m in re.finditer(r'Object\.entries\(\s*(?=\{)', locale_src[pos:]):
        patch, _ = dec.raw_decode(locale_src, pos + m.end())
        if isinstance(patch, dict):
            for code, labels in patch.items():
                if code in messages and isinstance(labels, dict):
                    messages[code].update(labels)
    return messages


PICKS = (
    ('typing-studio', '⌨️'),
    ('img-kb-fit', '🗜️'),
    ('sync-check', '💘'),
    ('xiangqi-master', '♟️'),
    ('chess-master', '♚'),
    ('note-paper', '📝'),
    ('mental-math', '🧮'),
    ('big-text-board', '🪧'),
    ('find-me', '🧭'),
    ('dice', '🎲'),
)


def directory_lists(source, name):
    """Read static slug arrays only. Never execute downloaded JavaScript."""
    block = re.search(r'const '+name+r'\s*=\s*\{(.*?)\n\};', source or '', re.S)
    if not block:
        raise ValueError('Missing directory data: '+name)
    body = block[1].replace('new Set(', '').replace('])', ']')
    body = re.sub(r'(\w+)\s*:', r'"\1":', body).replace("'", '"')
    groups = json.loads('{' + body.rstrip().rstrip(',') + '}')
    if not groups or any(not isinstance(items, list) or
                         not all(isinstance(s, str) and re.fullmatch(r'[\w-]+', s) for s in items)
                         for items in groups.values()):
        raise ValueError('Invalid directory data: '+name)
    return groups


def category_counts(directory, app, view):
    # Match webApps computeTags: explicit tags first, category only for untagged entries.
    listed = {slug for slug, _ in directory_entries(directory)}
    tags = directory_lists(app, 'TAG_SETS')
    groups = directory_lists(view, 'directoryGroups')
    audiences = directory_lists(app, 'AUDIENCE_SETS')
    fallback = re.search(r'const CAT_FALLBACK\s*=\s*\{(.*?)\};', app, re.S)
    if not fallback or not {'board','mahjong','cards','pdf'} <= tags.keys():
        raise ValueError('Missing public categories')
    mapping = dict(re.findall(r"(\w+):\s*'([\w-]+)'", fallback[1]))
    if not {'twoPlayer','cardGames','writingTools'} <= groups.keys() & mapping.keys():
        raise ValueError('Missing directory groups')
    members = {key: listed.intersection(items) for key, items in tags.items() if key != 'picks'}
    masters = {slug for slug in listed if slug.endswith('-master')}
    regional = {re.search(r'github\.io/([\w-]+)/', row)[1]
                for row in re.findall(r'<a class="entry [a-z]+"[^>]+>', directory) if 'data-region=' in row}
    remaining = listed.difference(masters, regional, *members.values(), *audiences.values())
    for group, items in groups.items():
        if mapping.get(group) in members:
            members[mapping[group]].update(remaining.intersection(items))
        remaining.difference_update(items)
    return dict(BOARD=len(members['board']), MASTERS=len(masters),
                CARDS=len(members['cards'] | members['mahjong']),
                MAHJONG=len(members['mahjong']), PDF=len(members['pdf']))


def render(sites, locale_src, counts):
    by_name = {s.name: s for s in sites}
    if not all(n in by_name for n in FEATURED):
        raise ValueError('Featured page missing, keep previous deployment')
    entries = directory_entries(by_name['webApps'].home)
    messages = parse_locales(locale_src)
    text = json.loads((BASE/'text.json').read_text('utf-8'))
    if len(text) != 18:
        raise ValueError('Check directory translations')
    links = {name:key for name,key in entries if name in by_name and name not in FEATURED}
    for name in sorted(set(by_name)-set(FEATURED)-links.keys(),key=str.casefold):
        links[name] = None
    entry_keys = dict(entries)
    labels = {}
    for lang, wording in text.items():
        m = messages[lang]
        meta_line = m.get('heroMeta', '')
        typing_name = m.get(entry_keys.get('typing-studio', 'app14'), 'Typing Studio')
        pick_titles = [m.get(entry_keys.get(slug, ''), slug) for slug, _ in PICKS]
        labels[lang] = [m['name'],m['auto'],m['language'],m['directory'],m['download'],m['help'],
                        *wording, pick_titles, meta_line, typing_name]
        if len(wording)!=5 or any(not v for v in labels[lang][:11]):
            raise ValueError(lang)
    picks_html = '\n'.join(
        '<a class="pick-card" href="{}" data-slug="{}"><span class="pick-ico" aria-hidden="true">{}</span><span class="pick-name">{}</span><span class="pick-go" aria-hidden="true">↗</span></a>'.format(
            escape(ROOT + slug + '/'), escape(slug), ico, escape(title))
        for (slug, ico), title in zip(PICKS, labels['en'][11]))
    template = (BASE/'home.html').read_text('utf-8')
    regions = re.findall(r'<a class="entry [a-z]+"[^>]*\bdata-region="([A-Z]{2})"', by_name['webApps'].home)
    html = (template.replace('<!--PICKS-->', picks_html)
            .replace('__PICK_COUNT__', str(len(PICKS)))
            .replace('__TOTAL__', str(len(entries)))
            .replace('__REGIONS__', str(len(set(regions))))
            .replace('__REGIONAL__', str(len(regions))))
    for key, count in counts.items():
        html = html.replace('__'+key+'__', str(count))
    html = html.replace('__TEXT__', json.dumps(labels,ensure_ascii=False).replace('<',r'\u003c'))
    maps = {link: urls for s in sites for link,urls in s.maps.items()}
    other = {ROOT} | {s.url for s in sites if s.fallback}
    print('Projects:', len(sites), 'leaf maps:', len(maps), 'unique URLs:', len(other.union(*maps.values())))
    print('Supplementary URLs:', ', '.join(sorted(other)))
    return {'index.html':html, 'sitemap.xml':xml(other),
            'sitemap-index.xml':xml([ROOT+'sitemap.xml', *maps], True),
            'robots.txt':'User-agent: *\nAllow: /\n\nSitemap: '+ROOT+'sitemap-index.xml\nSitemap: '+ROOT+'sitemap.xml\nSitemap: '+ROOT+'webApps/sitemap.xml\n'}


def build(fetch=read, directory_sha=''):
    if directory_sha and (not re.fullmatch('[a-f0-9]{40}', directory_sha)
                          or json.loads(fetch(DIRECTORY_COMMIT))['sha'] != directory_sha):
        raise ValueError('Stale directory dispatch')
    public = set(discover(fetch))
    directory = inspect_site('webApps', fetch)
    if not directory or not directory.maps:
        raise ValueError('Missing directory or its sitemap')
    counts = category_counts(directory.home, fetch(ROOT+'webApps/app.js'),
                             fetch(ROOT+'webApps/directory-view.js'))
    approved = {n for n, _ in directory_entries(directory.home)} | set(FEATURED)
    if not approved.issubset(public):
        raise ValueError('Directory includes unconfirmed Pages projects')
    names = sorted(approved - {'webApps'})
    with ThreadPoolExecutor(max_workers=5) as pool:
        results = list(pool.map(lambda name: inspect_site(name, fetch), names))
    for name, site in zip(names, results):
        if not site:
            raise ValueError('Missing or invalid public site: '+name)
        if site.fallback and name not in SUPPLEMENT:
            print(f'::notice::{name} has no valid project sitemap yet; indexing homepage in root sitemap.xml')
    sites = [directory, *results]
    return render(sites, fetch(ROOT+'webApps/locales.js'), counts)


def locations(body, kind):
    if not body or re.search(r'<!DOCTYPE|<!ENTITY', body, re.I):
        raise ValueError('Missing or unsafe previous sitemap')
    tree = ET.fromstring(body)
    values = {node.text for node in tree.iter('{'+NS+'}loc')}
    if (tree.tag != '{'+NS+'}'+kind or not values or
            not all(url and inside(url, ROOT) for url in values)):
        raise ValueError('Unverified root sitemap')
    return values


def compare_live(files, fetch=read):
    # Never let a transient outage, incomplete catalog or changed case erase old entries.
    live = {name: fetch(ROOT+('' if name == 'index.html' else name)) for name in files}
    if not all(live.values()):
        raise ValueError('Incomplete previous deployment')
    index, extra = 'sitemap-index.xml', 'sitemap.xml'
    previous = locations(live[index], 'sitemapindex')
    current = locations(files[index], 'sitemapindex')
    removed = locations(live[extra], 'urlset') - locations(files[extra], 'urlset')
    # Promotion from a direct homepage to a validated child sitemap is allowed.
    if previous - current or any(not any(link.startswith(url) for link in current) for url in removed):
        raise ValueError('Review removed sitemap or direct URL before deployment')
    return any(body.replace('\r\n', '\n') != files[name] for name, body in live.items())


if __name__ == '__main__':
    files = build(directory_sha=os.environ.get('DIRECTORY_SHA', ''))
    changed = compare_live(files)
    print('Deployment needed:', changed)
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as output:
            print('changed='+str(changed).lower(), file=output)
    out = BASE/'dist'
    out.mkdir(exist_ok=True)
    for name, content in files.items():
        (out/name).write_text(content, encoding='utf-8', newline='\n')
    (BASE/'index.html').write_text(files['index.html'], encoding='utf-8', newline='\n')
