import json
import unittest
import xml.etree.ElementTree as ET
from build import API, BASE, ROOT, NS, build, discover, inspect_site, read_map, xml


def project(name):
    return dict(name=name,has_pages=True,private=False,owner={'login':'peterkuo'})


def fixture():
    tools = '<a class="entry blue" href="'+ROOT+'webClock/"><strong data-text="app0">Clock</strong></a>'
    words = {k:dict(name=k, auto='auto', language='language', directory='directory',
                    download='download', help='help', app0='Clock') for k in json.loads((BASE/'text.json').read_text('utf-8'))}
    pages = {'webClock','webApps','BlinkView','new.project','Missing','Excluded'}
    records = [project(n) for n in sorted(pages)] + [project('peterkuo.github.io'),
        dict(project('Internal'), private=True), dict(project('Source'), has_pages=False)]
    return {API+'1':json.dumps(records), ROOT+'webApps/': tools,
            ROOT+'webApps/locales.js': 'const messages = '+json.dumps(words)+';',
            ROOT+'webClock/':'<title>Clock</title>',ROOT+'BlinkView/':'<title>BlinkView</title>',
            ROOT+'Excluded/':'<meta name="robots" content="noindex, follow">',
            ROOT+'new.project/':'<title>New</title>',ROOT+'webClock/sitemap.xml':xml([ROOT+'webClock/'])}


def links(doc):
    return [el.text for el in ET.fromstring(doc).iter('{'+NS+'}loc')]


class Checks(unittest.TestCase):
    def test_new_site_and_exclusions(self):
        files = build(fixture().get)
        self.assertEqual(set(files),{'index.html','sitemap-index.xml','sitemap.xml','robots.txt'})
        self.assertEqual(set(links(files['sitemap.xml'])),{ROOT,ROOT+'webApps/',ROOT+'BlinkView/',ROOT+'new.project/'})
        self.assertEqual(set(links(files['sitemap-index.xml'])),{ROOT+'webClock/sitemap.xml',ROOT+'sitemap.xml'})
        self.assertEqual(files['index.html'].count('data-kind="other">'),1)
        self.assertIn(ROOT+'new.project/', files['index.html'])
        self.assertNotIn('__TOTAL__',files['index.html'])

    def test_switch_from_supplement_to_leaf(self):
        f = fixture()
        url = ROOT+'new.project/'
        f[url+'sitemap.xml'] = xml([url,url+'?lang=zh-TW'])
        files = build(f.get)
        self.assertNotIn(url,links(files['sitemap.xml']))
        self.assertIn(url+'sitemap.xml',links(files['sitemap-index.xml']))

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
        self.assertEqual(len(discover(f.get)),106)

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
