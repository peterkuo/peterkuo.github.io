import json
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET
from build import API, BASE, ROOT, NS, DIRECTORY_COMMIT, build, compare_live, discover, inspect_site, read_map, xml


def project(name):
    return dict(name=name,has_pages=True,private=False,owner={'login':'peterkuo'})


def fixture():
    tools = '<a class="entry blue" href="'+ROOT+'webClock/" data-region="TW"><strong data-text="app0">Clock</strong></a>'
    tools += '<a class="entry blue" href="'+ROOT+'typing-test-zh/"><strong data-text="app1">Typing</strong></a>'
    words = {k:dict(name=k, auto='auto', language='language', directory='directory',
                    download='download', help='help', app0='Clock', app1='Typing') for k in json.loads((BASE/'text.json').read_text('utf-8'))}
    pages = {'webClock','webApps','BlinkView','new.project','Missing','Excluded','typing-test-zh'}
    records = [project(n) for n in sorted(pages)] + [project('peterkuo.github.io'),
        dict(project('Internal'), private=True), dict(project('Source'), has_pages=False)]
    return {API+'1':json.dumps(records), ROOT+'webApps/': tools,
            ROOT+'webApps/app.js': """const TAG_SETS = {
              board: new Set(['typing-test-zh','not-listed']), cards: new Set([]),
              mahjong: new Set([]), pdf: new Set([]), picks: new Set(['typing-test-zh'])
};
const AUDIENCE_SETS = {
              kids: new Set([])
};
const CAT_FALLBACK = {twoPlayer:'board', cardGames:'cards', writingTools:'pdf'};""",
            ROOT+'webApps/directory-view.js': """const directoryGroups = {
              twoPlayer: [], cardGames: [], writingTools: ['webClock','typing-test-zh']
};""",
            ROOT+'typing-test-zh/':'<title>Typing</title>',
            ROOT+'webApps/sitemap.xml':xml([ROOT+'webApps/']),
            ROOT+'BlinkView/sitemap.xml':xml([ROOT+'BlinkView/']),
            ROOT+'webApps/locales.js': 'const messages = '+json.dumps(words)+';',
            ROOT+'webClock/':'<title>Clock</title>',ROOT+'BlinkView/':'<title>BlinkView</title>',
            ROOT+'Excluded/':'<meta name="robots" content="noindex, follow">',
            ROOT+'new.project/':'<title>New</title>',ROOT+'webClock/sitemap.xml':xml([ROOT+'webClock/'])}


def links(doc):
    return [el.text for el in ET.fromstring(doc).iter('{'+NS+'}loc')]


class Checks(unittest.TestCase):
    def test_pick_count_follows_the_curated_list(self):
        for size in (2, 11):
            picks = tuple(('example-' + str(i), '*') for i in range(size))
            with patch('build.PICKS', picks):
                html = build(fixture().get)['index.html']
            self.assertEqual(html.count('class="pick-card"'), size)
            self.assertIn(f'<small id="picksSub">{size} everyday favorites', html)
            self.assertIn(f'精挑 {size} 款代表作', html)
            self.assertNotIn('__PICK_COUNT__', html)
            for line in html.splitlines():
                if "picksSub:'" in line:
                    self.assertIn(str(size), line.split("picksSub:'")[1].split("'")[0])

    def test_category_refresh(self):
        data = fixture()
        key = ROOT+'webApps/app.js'
        html = build(data.get)['index.html']
        self.assertIn('1 款棋類', html)
        self.assertIn('0 款工具・檔案不離機', html)
        data[key] = data[key].replace("'typing-test-zh','not-listed'", "'not-listed'")
        html = build(data.get)['index.html']
        self.assertIn('0 款棋類', html)
        self.assertIn('1 款工具・檔案不離機', html)
        data[key] = data[key].replace('new Set([])', 'new Set(["typing-test-zh"])', 2)
        html = build(data.get)['index.html']
        self.assertIn('1 款牌類', html)
        self.assertIn('1 大麻將', html)
        self.assertNotRegex(html, r'__[A-Z]+__')
        data[key] = ''
        with self.assertRaises(ValueError):
            build(data.get)

    def test_regional_counts(self):
        data = fixture()
        html = build(data.get)['index.html']
        self.assertIn('1 個國家與地區 · 1 款工具', html)
        data[ROOT+'webApps/'] = data[ROOT+'webApps/'].replace('typing-test-zh/">', 'typing-test-zh/" data-region="TW">')
        html = build(data.get)['index.html']
        self.assertIn('1 個國家與地區 · 2 款工具', html)
        self.assertNotIn('__REGION', html)

    def test_shortcuts_flagship(self):
        html = (BASE/'home.html').read_text(encoding='utf-8')
        self.assertIn('id="shortcutsLink" href="' + ROOT + 'shortcuts/"', html)
        self.assertIn("get('shortcutsLink').href='" + ROOT + "shortcuts/?lang='+lang", html)
        self.assertIn("shortcutsTitle:'iPhone 捷徑館'", html)

    def test_typing_flagship(self):
        html = (BASE/'home.html').read_text(encoding='utf-8')
        self.assertIn(ROOT+'typing-studio/?lang=zh-TW&amp;kb=zhuyin', html)
        self.assertIn("get('zhuyinPractice').hidden=!isZh", html)
        self.assertIn("isZh?'teachers/zh-tw/':'teachers/'", html)
        self.assertIn("typingTeachers:'40 分鐘教案與教材包'", html)
        for line in html.splitlines():
            if 'typingDesc' in line:
                self.assertNotIn('100%', line)
                self.assertNotIn('完全オフライン', line)

    def test_new_site_and_exclusions(self):
        files = build(fixture().get)
        self.assertEqual(set(files),{'index.html','sitemap-index.xml','sitemap.xml','robots.txt'})
        self.assertEqual(set(links(files['sitemap.xml'])),{ROOT,ROOT+'typing-test-zh/'})
        self.assertEqual(set(links(files['sitemap-index.xml'])),{ROOT+'webClock/sitemap.xml',ROOT+'sitemap.xml',ROOT+'webApps/sitemap.xml',ROOT+'BlinkView/sitemap.xml'})
        self.assertNotIn(ROOT+'new.project/', files['index.html'])
        self.assertNotIn('__TOTAL__',files['index.html'])

    def test_switch_from_supplement_to_leaf(self):
        f = fixture()
        url = ROOT+'typing-test-zh/'
        f[url+'sitemap.xml'] = xml([url,url+'?lang=zh-TW'])
        files = build(f.get)
        self.assertNotIn(url,links(files['sitemap.xml']))
        self.assertIn(url+'sitemap.xml',links(files['sitemap-index.xml']))

    def test_approved_new_listing_and_no_change(self):
        f = fixture()
        previous = build(f.get)
        live = {ROOT+('' if k=='index.html' else k):v for k,v in previous.items()}
        self.assertFalse(compare_live(previous, live.get))
        f[ROOT+'webApps/'] += '<a class="entry blue" href="'+ROOT+'fresh/"><strong data-text="app2">Fresh</strong></a>'
        f[API+'1'] = json.dumps(json.loads(f[API+'1'])+[project('fresh')])
        f[ROOT+'webApps/locales.js'] = f[ROOT+'webApps/locales.js'].replace('"app0":','"app2":"Fresh","app0":')
        f[ROOT+'fresh/'] = '<title>Fresh</title>'
        with_fallback = build(f.get)
        self.assertIn(ROOT+'fresh/', links(with_fallback['sitemap.xml']))
        self.assertTrue(compare_live(with_fallback, live.get))
        f[ROOT+'fresh/sitemap.xml'] = xml([ROOT+'fresh/'])
        current = build(f.get)
        self.assertNotIn(ROOT+'fresh/', links(current['sitemap.xml']))
        self.assertIn(ROOT+'fresh/sitemap.xml', links(current['sitemap-index.xml']))
        live_fallback = {ROOT+('' if k=='index.html' else k):v for k,v in with_fallback.items()}
        self.assertTrue(compare_live(current, live_fallback.get))
        live[ROOT+'sitemap-index.xml'] = current['sitemap-index.xml']
        with self.assertRaises(ValueError):
            compare_live(previous, live.get)

    def test_reject_exclusion_missing_and_private(self):
        for url, body in [('webClock/', '<meta name="robots" content="noindex">'),
                          ('webClock/', None)]:
            f=fixture()
            f[ROOT+url]=body
            with self.assertRaises(ValueError):
                build(f.get)
        f=fixture()
        f[ROOT+'webClock/sitemap.xml']=None
        fallback=build(f.get)
        self.assertIn(ROOT+'webClock/', links(fallback['sitemap.xml']))
        f=fixture()
        f[ROOT+'webApps/']=f[ROOT+'webApps/'].replace('webClock/', 'Internal/')
        with self.assertRaises(ValueError):
            build(f.get)

    def test_dispatch_rechecks_commit(self):
        f=fixture()
        f[DIRECTORY_COMMIT]=json.dumps({'sha':'b'*40})
        with self.assertRaises(ValueError):
            build(f.get,'a'*40)
        self.assertEqual(build(f.get,'b'*40),build(f.get))

    def test_private_external_wrong_case(self):
        for url in ['https://example.org/','https://peterkuo.github.io/WebClock/',ROOT+'webClock/%2e%2e/Else/']:
            with self.assertRaises(ValueError):
                read_map(ROOT+'webClock/sitemap.xml', ROOT+'webClock/', xml([url]),lambda _:None)
        for html in ['<meta http-equiv="refresh" content="0">','<link rel="canonical" href="https://example.org/">']:
            self.assertIsNone(inspect_site('webClock',lambda _:html))

    def test_flatten_child_index(self):
        f=fixture()
        base=ROOT+'webClock/'
        f[base+'sitemap.xml']=xml([base+'child.xml'],True)
        f[base+'child.xml']=xml([base])
        files=build(f.get)
        self.assertIn(base+'child.xml',links(files['sitemap-index.xml']))
        self.assertNotIn(base+'sitemap.xml',links(files['sitemap-index.xml']))

    def test_dtd_and_empty(self):
        for data in ['<!DOCTYPE html><html/>',xml([])]:
            with self.assertRaises(ValueError):
                read_map(ROOT+'a/sitemap.xml',ROOT+'a/',data,lambda _:None)

    def test_more_than_one_page(self):
        f=fixture()
        f[API+'2']=f[API+'1']
        f[API+'1']=json.dumps([project('extra'+str(i)) for i in range(100)])
        self.assertEqual(len(discover(f.get)),107)

    def test_outage(self):
        with self.assertRaises(ValueError):
            discover(lambda _: '[]')
        f=fixture()
        def interrupted(url):
            if url==ROOT+'webClock/sitemap.xml':
                raise TimeoutError
            return f.get(url)
        with self.assertRaises(TimeoutError):
            build(interrupted)

    def test_count_only_root(self):
        html=build(fixture().get)['index.html']
        self.assertEqual(html.count('taione.goatcounter.com/count'),1)
        self.assertIn('location.origin===',html)
        self.assertIn("['/', '/index.html'].includes(location.pathname)",html)
        self.assertNotIn('serviceWorker.register',html)
        self.assertIn('google-site-verification',html)
        self.assertIn('msvalidate.01',html)
        self.assertNotIn('__TEXT__',html)

    def test_highest_prisoner_entry(self):
        html=build(fixture().get)['index.html']
        self.assertIn('最高囚徒',html)
        self.assertIn('一部關於權力、國家與自由的長篇小說',html)
        self.assertIn('沈維國頭一回看見自己出殯，看了十一分鐘，叫人倒回去一點。',html)
        self.assertIn('七卷六十章，二十一萬五千字',html)
        self.assertIn('開始閱讀',html)
        self.assertIn('https://peterkuo.github.io/highest-prisoner/',html)
        self.assertIn('https://peterkuo.github.io/highest-prisoner/assets/river.png',html)
