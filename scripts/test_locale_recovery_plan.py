import unittest
import tempfile
from pathlib import Path
import importlib.util

# When run from the repository, import the exact planner without executing main.
spec = importlib.util.spec_from_file_location("planner", str(Path(__file__).with_name("plan_locale_recovery.py")))
planner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(planner)

class RecoveryPlanTest(unittest.TestCase):
    def test_locale_routes(self):
        self.assertEqual(planner.locale_of("/fr/guia/dinero/"),("fr","/guia/dinero/"))
        self.assertEqual(planner.locale_of("/pt/"),("pt-BR","/"))
        self.assertFalse(planner.route_valid("/../"))
        self.assertFalse(planner.route_valid("//"))
        self.assertFalse(planner.route_valid("/a?secret/"))
    def test_sitemap_checks(self):
        with tempfile.TemporaryDirectory() as tmp:
            file=Path(tmp)/"sitemap.xml"
            good="<urlset><url><loc>"+planner.ORIGIN+"/fr/</loc></url></urlset>"
            file.write_text(good, encoding="utf-8")
            self.assertEqual(planner.read_sitemap(file),{"/fr/"})
            file.write_text(good.replace("</urlset>","<url><loc>"+planner.ORIGIN+"/fr/</loc></url></urlset>"),encoding="utf-8")
            with self.assertRaises(ValueError): planner.read_sitemap(file)
            file.write_text(good.replace(planner.ORIGIN,"https://not-the-origin.test"),encoding="utf-8")
            with self.assertRaises(ValueError): planner.read_sitemap(file)
    def test_parser_signals_without_modification(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            file=root/"index.html"
            html=('<html lang="es"><head><title>Título</title><meta name="description" content="Descripción">'
                  '<link rel="canonical" href="'+planner.ORIGIN+'/"><meta name="robots" content="noindex">'
                  '<style>.hero{background:url(abc.webp)}</style></head><body><p>Contenido de prueba</p>'
                  '<picture><source srcset="fr.webp 2x"><img src="es.webp" alt="Foto"></picture>'
                  '<script>do_not_extract_this()</script><a href="/foo/">Enlace</a></body></html>')
            file.write_text(html,encoding="utf-8")
            d=planner.inspect(root,"/","es",{"es":"/","fr":"/fr/"})
            self.assertIn("noindex",d["warnings"])
            self.assertIn("hreflang",d["warnings"])
            self.assertIn(("style","url","abc.webp"),d["resources"])
            self.assertIn(("source","srcset","fr.webp 2x"),d["resources"])
            self.assertNotIn("do_not_extract_this()",d["text"])
            self.assertEqual(file.read_text(encoding="utf-8"),html)
            self.assertEqual(planner.inspect(root,"/fr/","fr",{"es":"/"})["state"],"file-missing")
    def test_duplicate_hreflang_fails_closed(self):
        p=planner.Inspect()
        with self.assertRaises(ValueError):
            p.feed('<link rel="alternate" hreflang="fr" href="/fr/"><link rel="alternate" hreflang="fr" href="/x/">')

if __name__ == "__main__":
    unittest.main(verbosity=2)
