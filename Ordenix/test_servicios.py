import tempfile,unittest,threading
from pathlib import Path
from unittest.mock import patch
from equipo import Entry,Ori,Snapshot
from servicios import build_index,search_index,refresh_inventory,ask_model,upgrade

class Services(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name).resolve()
        self.folder=self.root/'Datos'
        self.folder.mkdir()
        self.db=self.root/'index.sqlite'
        self.stop=threading.Event()
    def test_names(self):
        (self.folder/'Física_100%.pdf').touch()
        (self.folder/'otra').mkdir()
        (self.folder/'otra'/'Fisica.docx').touch()
        (self.folder/'.privado').touch()
        self.assertEqual(build_index(self.folder,self.stop,self.db),(2,0))
        self.assertEqual(len(search_index('fisica',self.db)[1]),2)
        self.assertEqual(len(search_index('_100%',self.db)[1]),1)
        self.assertFalse(search_index("x' OR 1=1 --",self.db)[1])
    def test_cancel(self):
        (self.folder/'foto').touch()
        build_index(self.folder,self.stop,self.db)
        self.stop.set()
        self.assertIsNone(build_index(self.folder,self.stop,self.db))
        self.assertEqual(search_index("foto",self.db)[0][2],1)
    def test_residue(self):
        rec=self.root/'record.json'
        game=Entry("Juego",100,"Steam",self.folder,True)
        other=Entry("Editor",0,"Windows")
        self.assertFalse(refresh_inventory([game,other],rec))
        self.assertIn((self.folder,"Juego"),refresh_inventory([other],rec))
        self.assertTrue(self.folder.is_dir())
        self.assertFalse(refresh_inventory([game],rec))
    def test_guarded_channel(self):
        with self.assertRaises(ValueError):upgrade()
    def test_ollama(self):
        with self.assertRaises(ValueError):ask_model("cloud","hola","")
        with patch("servicios.http.client.HTTPConnection") as http:
            r=http.return_value.getresponse.return_value
            r.status=200
            r.read.return_value=b'{"message":{"content":"Respuesta local"}}'
            self.assertEqual(ask_model("local:test","hola",""),"Respuesta local")
            self.assertEqual(http.call_args.args[0],"127.0.0.1")
    def test_dialog(self):
        s=Snapshot(self.root,folders=[Entry("A",400,""),Entry("B",200,"")])
        ori=Ori()
        self.assertIn("600",ori.respond("compara las dos carpetas",s,0).text)
        self.assertEqual(ori.respond("muéstrame el mapa",s,0).action,"map")
        self.assertEqual(ori.respond("buscar rápido",s,0).action,"index")
        self.assertEqual(ori.respond("restos",s,0).action,"residue")
