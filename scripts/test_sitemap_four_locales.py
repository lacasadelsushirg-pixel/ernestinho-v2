#!/usr/bin/env python3
"""Sitemap regression tests: actual output files, not a simulated validator."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree as ET

SCRIPT = Path(__file__).with_name('build_sitemap.py')
ORIGIN = 'https://www.ernestinhocarioca.com.br'
PREFIX = {'es':'','pt-BR':'/pt','en':'/en','fr':'/fr'}

class SitemapTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
    def tearDown(self):
        self.temp.cleanup()
    def make(self, groups, bad_route=None, noindex=None, pilot=False, duplicate=False):
        rows=[]
        for source, languages in groups.items():
            alternatives={lang:ORIGIN+PREFIX[lang]+source for lang in languages}
            alternatives['x-default']=ORIGIN+source
            for lang in languages:
                route=PREFIX[lang]+source
                file=self.root/route.lstrip('/')/'index.html'
                file.parent.mkdir(parents=True,exist_ok=True)
                links=''.join(f'<link rel="alternate" hreflang="{l}" href="{href}">' for l,href in alternatives.items() if not(route==bad_route and l=='fr'))
                robots='<meta name="robots" content="noindex">' if route==noindex else ''
                file.write_text(f'<html lang="{lang}"><head><title>Fixture for {lang}</title><meta name="description" content="Test fixture"><meta property="og:title" content="Fixture"><meta property="og:description" content="Test fixture"><meta property="og:url" content="{ORIGIN+route}">{robots}<link rel="canonical" href="{ORIGIN+route}">{links}</head><body>'+' '.join(['fixture']*30)+'</body></html>')
                rows.append({'route':route,'source':source,'language':{'pt-BR':'PT'}.get(lang,lang.upper()),'indexable':True})
        if duplicate:rows.append(rows[0])
        manifest=self.root/'locale-manifest.json'
        manifest.write_text(json.dumps({'pilot':pilot,'indexablePerLanguage':len(groups),'routes':rows}))
        return manifest
    def run_sitemap(self, manifest, *flags):
        return subprocess.run([sys.executable,str(SCRIPT),'--root',str(self.root),'--manifest',str(manifest),*flags],capture_output=True,text=True)
    def test_all_four_and_xml_alternates(self):
        m=self.make({'/': list(PREFIX),'/guia/dinero/':list(PREFIX)})
        r=self.run_sitemap(m,'--require-four-locales')
        self.assertEqual(r.returncode,0,r.stderr)
        urls=ET.parse(self.root/'sitemap.xml').getroot()
        self.assertEqual(len(urls),8)
        for row in urls:self.assertEqual(len(row),6)
    def test_existing_three_and_mixed_groups(self):
        m=self.make({'/':list(PREFIX),'/guia/dinero/':['es','pt-BR','en']})
        r=self.run_sitemap(m)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(len(ET.parse(self.root/'sitemap.xml').getroot()),7)
        self.assertNotEqual(self.run_sitemap(m,'--require-four-locales').returncode,0)
    def test_reject_nonreciprocal(self):
        m=self.make({'/':list(PREFIX)},bad_route='/en/')
        self.assertIn('nonreciprocal', self.run_sitemap(m).stderr)
        self.assertFalse((self.root/'sitemap.xml').exists())
    def test_reject_noindex_candidate(self):
        m=self.make({'/':list(PREFIX)},noindex='/fr/')
        self.assertIn('missing from the sitemap',self.run_sitemap(m).stderr)
        self.assertFalse((self.root/'sitemap.xml').exists())
    def test_reject_pilot_and_duplicates(self):
        m=self.make({'/':list(PREFIX)},pilot=True)
        self.assertIn('pilot build',self.run_sitemap(m).stderr)
        m=self.make({'/':list(PREFIX)},duplicate=True)
        self.assertIn('Duplicate indexable',self.run_sitemap(m).stderr)
    def test_reject_orphan_french_group(self):
        m=self.make({'/':list(PREFIX),'/guia/dinero/':['fr']})
        self.assertIn('Incomplete locale group', self.run_sitemap(m).stderr)
    def test_audit_checkpoint_actual_sitemap_and_four_locale_counts(self):
        m=self.make({'/':list(PREFIX),'/guia/dinero/':list(PREFIX)})
        result=self.run_sitemap(m,'--require-four-locales')
        self.assertEqual(result.returncode,0,result.stderr)
        report=self.root/'audit'
        env={**os.environ,'EC_DIST_ROOT':str(self.root),'EC_QA_OUT':str(report),'EC_REQUIRE_FOUR_LOCALES':'1'}
        audit=subprocess.run([sys.executable,str(SCRIPT.with_name('audit_multilingual.py'))],env=env,capture_output=True,text=True)
        self.assertEqual(audit.returncode,0,audit.stdout+audit.stderr)
        summary=json.loads((report/'QA_GENERATED_SUMMARY.json').read_text())
        self.assertEqual(summary['indexable_by_locale'],{'es':2,'pt-BR':2,'en':2,'fr':2})
        self.assertEqual(summary['missing_french_count'],0)
        self.assertEqual(summary['failed'],0)
    def test_french_redirect_guard_uses_unlocalized_route(self):
        # The real project redirect list may change; use the actual first compatible redirect.
        config=json.loads((SCRIPT.parent.parent/'vercel.json').read_text())
        source=next((x['source'].rstrip('/')+'/' for x in config['redirects'] if x['source'].startswith('/') and ':' not in x['source'] and '*' not in x['source']),None)
        self.assertIsNotNone(source)
        m=self.make({source:list(PREFIX)})
        self.assertIn('missing from the sitemap',self.run_sitemap(m).stderr)

if __name__=='__main__':unittest.main(verbosity=2)
