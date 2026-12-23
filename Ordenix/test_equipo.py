from equipo import *
import unittest,tempfile

class TestEquipo(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name).resolve()
        self.snap=Snapshot(self.root,apps=[Entry('Azul',400,'Steam',self.root,True),Entry('Fuego',300,'Epic',self.root,True),Entry('Editor',200,'Ejemplo')])
        self.ori=Ori()
    def ask(self,q):return self.ori.respond(q,self.snap,5*1024**3)
    def test_goal(self):
        self.assertIn("15.0 GiB",self.ask("necesito 20 GB libres").text)
        self.assertIn("15.0 GiB",self.ask("cuánto falta").text)
        self.assertIn("4.0 GiB",self.ask("liberar 4 GB").text)
    def test_context(self):
        self.ask('¿qué juego pesa más?')
        self.assertIn('Fuego',self.ask('y el segundo').text)
        self.assertIn(str(self.root),self.ask('¿dónde está?').text)
        self.assertIn("desinstalador",self.ask('¿lo borro?').text)
    def test_manual(self):
        self.assertEqual(self.ask("desinstala").action,"appswin")
        self.assertEqual(self.ask("temporales").action,"windows")
    def test_scan(self):
        for i in range(175):
            d=self.root/str(i)
            d.mkdir()
            (d/'data').write_bytes(b'a'*(i+1))
        (self.root/'top').write_bytes(b'123')
        s=scan(self.root)
        self.assertEqual((s.count,len(s.files),len(s.folders),s.direct),(176,60,150,3))
        self.assertEqual(s.folders[0].amount,175)
        self.assertEqual(s.total,15403)
    def test_cancel(self):
        stop=threading.Event()
        stop.set()
        self.assertTrue(scan(self.root,stop).stopped)
    def test_installer(self):
        r=installed_entry('Steam App 9',{'DisplayName':'Prueba','EstimatedSize':1024}.get)
        self.assertTrue(r.game)
        self.assertEqual(r.amount,1048576)
        self.assertIsNone(installed_entry('a',{'DisplayName':'x','SystemComponent':1}.get))
    def test_steam(self):
        (self.root/'common'/'Demo').mkdir(parents=True)
        f=self.root/'appmanifest_1.acf'
        f.write_text('"name" "Demo" "installdir" "Demo" "SizeOnDisk" "500"')
        self.assertEqual(manifest(f).amount,500)
    def test_epic(self):
        f=self.root/'demo.item'
        f.write_text(json.dumps(dict(DisplayName="Demo",InstallLocation=str(self.root),InstallSize=400)))
        self.assertEqual(manifest(f).amount,400)
    def test_links(self):
        try:(self.root/'loop').symlink_to(self.root,target_is_directory=True)
        except OSError:self.skipTest("Enlaces no disponibles")
        self.assertEqual(scan(self.root).missed,1)
