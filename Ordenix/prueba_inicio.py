from app import *
import tempfile
from unittest.mock import patch
a=QApplication([])
a.setStyle('Fusion')
with tempfile.TemporaryDirectory() as td:
    root=Path(td).resolve()
    with patch.object(Window,'save',lambda w:None),patch('equipo.drives',return_value=[root]):
        w=Window(defer=True)
        w.nick="Alex"
        w.dark=False
        w.voice=w.auto_update=False
        w.apply_theme()
        def accept():
            dlg=a.activeModalWidget()
            if not dlg:return
            if 'capture' in sys.argv:
                dlg.grab().save('Ordenix_1.3_Bienvenida.png')
            for c in dlg.findChildren(QCheckBox):
                if c.text().startswith("Analizar"):c.setChecked(False)
            dlg.accept()
        QTimer.singleShot(250,accept)
        assert bienvenida.guide(w,True)
        assert w.intro_seen and not w.autoscan
        w.add(root)
        w.show()
        a.processEvents()
        assert w.pc.worker is None and w.pc.ready
        w.close()
print("Inicio manual verificado")
