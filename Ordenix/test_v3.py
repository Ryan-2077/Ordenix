from ordenix import *
import tempfile,unittest


class Engine(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder=Path(temp.name).resolve()
        self.p=self.folder/"a.bin"
        self.p.write_bytes(b"%PDF-1.4")
        self.item=Item(self.p,signature(self.p),"")
        self.dest=self.folder/"out"
        self.dest.mkdir()

    def test_duplicates(self):
        (self.folder/"b.txt").write_bytes(self.p.read_bytes())
        (self.folder/"c.txt").write_bytes(b"abcdefgh")
        rows,err=advice(inspect_folder(self.folder,180)[0],180)
        self.assertEqual(len(rows),1)
        self.assertIn("Duplicado",rows[0][1])

    def test_rules(self):
        self.assertEqual(classify(self.p),"Documentos")
        m=smart_plan(self.folder,[self.item],[("*.bin","Estudio")])[0]
        self.assertEqual(m.destination.parent.name,"Estudio")
        with self.assertRaises(ValueError):
            smart_plan(self.folder,[self.item],[("*","../oops")])

    def test_bin(self):
        trash(self.item)
        self.assertFalse(self.p.exists())
        r,=recycle(self.folder)
        self.p.write_bytes(b"new")
        with self.assertRaises(FileExistsError):recover(r,self.folder)
        self.p.unlink()
        recover(r,self.folder)
        self.assertEqual(self.p.read_bytes(),b"%PDF-1.4")

    def test_purge(self):
        trash(self.item)
        r,=recycle(self.folder)
        recover(r,self.folder,True)
        self.assertFalse(r.path.exists())

    def test_transfer(self):
        transfer(self.item,self.dest)
        transfer(self.item,self.dest,True)
        self.assertFalse(self.p.exists())
        self.assertEqual(len(list(self.dest.iterdir())),2)

    def test_zip(self):
        compress([self.item],self.folder,"demo.zip")
        path=self.folder/"demo.zip"
        extract(Item(path,signature(path),""))
        self.assertEqual((self.folder/"demo"/self.p.name).read_bytes(),self.p.read_bytes())

    def test_traversal(self):
        for n in ["../escape","/etc/test","C:/file","sub\\name","CON","x:ads"]:
            p=self.folder/"evil.zip"
            # Mantener el nombre original aun cuando zipfile normalice separadores.
            token = "X" * len(n)
            with zipfile.ZipFile(p,"w") as z:z.writestr(token,"test")
            raw=p.read_bytes()
            self.assertEqual(raw.count(token.encode()),2)
            p.write_bytes(raw.replace(token.encode(),n.encode()))
            with self.assertRaises(ValueError):extract(Item(p,signature(p),""))
            self.assertFalse((self.folder/"evil").exists())

    def test_nested_zip(self):
        p=self.folder/"nested.zip"
        with zipfile.ZipFile(p,"w") as z:z.writestr("sub/name","ok")
        extract(Item(p,signature(p),""))
        self.assertEqual((self.folder/"nested/sub/name").read_text(),"ok")

    def test_storage(self):
        transfer(self.item,self.dest)
        self.assertEqual(sum(storage(self.folder)[0].values()),16)

    def test_changed(self):
        self.p.write_bytes(b"changed")
        with self.assertRaises(ValueError):trash(self.item)
        self.assertTrue(self.p.exists())
