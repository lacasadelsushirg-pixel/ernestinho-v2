import unittest
import tempfile
from pathlib import Path
import importlib.util
import hashlib
spec=importlib.util.spec_from_file_location("memory",str(Path(__file__).with_name("reconcile_translation_memory.py")))
memory=importlib.util.module_from_spec(spec)
spec.loader.exec_module(memory)

class MemoryReconcile(unittest.TestCase):
 def test_exact_hash_conflict_and_context(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp)
   file=root/"index.html"
   html='<html><head><title>Prueba</title><meta name="description" content="Texto de prueba"></head><body><p>Hola mundo</p><img alt="Foto"/><script>invisible</script></body></html>'
   file.write_text(html,encoding="utf-8")
   entry={"route":"/","language":"fr","source_hostinger_sha256":hashlib.sha256(file.read_bytes()).hexdigest(),
          "draft_pairs":[{"es":"Hola mundo","fr":"Bonjour"},{"es":"Hola mundo","fr":"Salut"},{"es":"Foto","fr":"Photo"},{"es":"invisible","fr":"invisible"},{"es":"Texto de prueba","fr":"Texte test"}]}
   r=memory.reconcile(root,entry,True)
   self.assertEqual(r["exact_current_node_matches"],2)
   self.assertEqual(r["conflicts"],1)
   self.assertTrue(r["source_sha_matches_record"])
   self.assertFalse(r["approved"])
   self.assertEqual(file.read_text(encoding="utf-8"),html)
   self.assertIn("img@alt",next(x["contexts"] for x in r["candidates"] if x["source"]=="Foto"))
 def test_source_scope(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp)
   with self.assertRaises(ValueError): memory.reconcile(root,{"route":"/fr/"})
   with self.assertRaises(ValueError): memory.reconcile(root,{"route":"/../"})
   self.assertEqual(memory.reconcile(root,{"route":"/missing/"})["state"],"source-file-missing")
if __name__=="__main__": unittest.main(verbosity=2)
