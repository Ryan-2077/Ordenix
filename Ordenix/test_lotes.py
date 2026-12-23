import unittest,tempfile,threading
from ordenix import *
from equipo import Entry

class Lotes(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base=Path(temp.name).resolve()
        self.p=self.base/"Datos"
        self.p.mkdir()
        self.d=self.p/"Trabajo"
        self.d.mkdir()
        (self.d/"Sub").mkdir()
        self.doc=self.d/"Sub"/"Archivo"
        self.doc.write_bytes(b"abc")
        (self.d/".oculto").write_bytes(b"hello")
        self.r=inspect_folder(self.p,90)[0][0]
        self.est=measure(self.d)
    def send(self):
        trash_tree(self.r,self.p,self.est)
        return recycle(self.p)[0]
    def test_recursive(self):
        self.assertEqual((self.est.total,self.est.count,self.est.missed),(8,2,0))
    def test_empty(self):
        empty=self.d/'empty'
        empty.mkdir()
        self.assertEqual(measure(empty).total,0)
    def test_rename_restore(self):
        r=self.send()
        self.assertFalse(self.d.exists())
        recover_tree(r,self.p)
        self.assertEqual(self.doc.read_bytes(),b'abc')
        self.assertFalse(recycle(self.p))
    def test_conflict(self):
        r=self.send()
        self.d.mkdir()
        with self.assertRaises(FileExistsError):recover_tree(r,self.p)
        self.assertTrue(r.path.exists())
    def test_changed(self):
        self.doc.write_bytes(b'new content')
        with self.assertRaises(ValueError):self.send()
        self.assertTrue(self.doc.exists())
    def test_changed_bin(self):
        r=self.send()
        e=measure(r.path)
        (r.path/'nuevo').touch()
        with self.assertRaises(ValueError):recover_tree(r,self.p,True,e)
        self.assertTrue(r.path.exists())
    def test_purge(self):
        r=self.send()
        recover_tree(r,self.p,True,measure(r.path))
        self.assertFalse(r.path.exists())
    def test_cancel(self):
        stop=threading.Event()
        stop.set()
        with self.assertRaises(InterruptedError):measure(self.d,stop)
    def test_bad_meta(self):
        r=self.send()
        r.path.with_suffix('.folder').write_text('["../escape",[]]')
        self.assertFalse(recycle(self.p))
        with self.assertRaises(ValueError):recover_tree(r,self.p)
    def test_foreign(self):
        with self.assertRaises(ValueError):trash_tree(self.r,self.base,self.est)
    def test_link(self):
        try:(self.d/'link').symlink_to(self.p,target_is_directory=True)
        except OSError:self.skipTest("Sin permiso para crear enlaces")
        e=measure(self.d)
        self.assertEqual(e.missed,1)
        with self.assertRaises(ValueError):trash_tree(self.r,self.p,e)
    def test_growth(self):
        g=1024**3
        self.assertEqual(growth({'a':g,'b':10*g},[Entry('a',2*g,''),Entry('b',11*g,''),Entry('c',4*g,'')]),[(g,'a')])
