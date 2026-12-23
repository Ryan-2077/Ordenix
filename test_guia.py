from ordenix import *
from guia import *
import tempfile,unittest,threading


class Assistant(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder=Path(tmp.name).resolve()
        for n,d in [('Examen física.pdf',b'%PDF-1.4'),('entrada.txt',b'Factura 2026 para consultoria'),('copia.txt',b'%PDF-1.4')]:
            (self.folder/n).write_bytes(d)
        self.rows=inspect_folder(self.folder,180)[0]
        self.s=summary(self.rows,180)

    def ask(self,q):
        return answer(q,self.rows,self.s,2048,180)

    def test_greeting(self):
        self.assertIn('noches',greeting("Alex",22))
        self.assertIn('Alex',greeting("Alex",10))

    def test_safe(self):
        self.assertIn('No borré',self.ask('elimina todo').text)
        self.assertEqual(len(list(self.folder.iterdir())),3)

    def test_search(self):
        self.assertEqual(sum(matches(r,'ext:pdf fisica <1mb') for r in self.rows),1)
        self.assertFalse(any(matches(r,'>1gb') for r in self.rows))

    def test_largest(self):
        self.assertEqual(self.ask('¿Qué archivo pesa más?').query,'entrada.txt')

    def test_duplicates(self):
        self.assertEqual(self.s['candidates'],2)
        self.assertEqual(self.ask('duplicados').view,1)
        self.assertEqual(len(advice(self.rows,180)[0]),1)

    def test_empty(self):
        self.assertFalse(summary([],180)['count'])
        self.assertTrue(suggest(summary([],180)).text)

    def test_topics(self):
        names={m.destination.parent.name for m in smart_plan(self.folder,self.rows,[],True)}
        self.assertIn('Estudios',names)
        self.assertIn('Facturas y recibos',names)
        self.assertIn('Personal',{m.destination.parent.name for m in smart_plan(self.folder,self.rows,[('*.pdf','Personal')],True)})

    def test_series(self):
        plan=rename_plan(self.folder,self.rows,'Clase')
        for r in plan:move_without_overwrite(r.source,r.destination,r.signature)
        for r in plan:undo_move(r)
        self.assertTrue(all(r.path.exists() for r in self.rows))

    def test_no_replace(self):
        (self.folder/'Bloque 001.txt').touch()
        with self.assertRaises(ValueError):rename_plan(self.folder,self.rows,'Bloque')

    def test_cancel(self):
        stop=threading.Event()
        stop.set()
        self.assertFalse(advice(self.rows,180,stop)[0])
        self.assertFalse(storage(self.folder,stop)[0])

    def test_space(self):
        self.assertIn("2.0 KiB",self.ask("espacio libre").text)
