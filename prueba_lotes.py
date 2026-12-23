from app import *
import tempfile
from unittest.mock import patch
a=QApplication([])
a.setStyle("Fusion")
def wait():
    for _ in range(2500):
        a.processEvents()
        if not w.jobs:break
        time.sleep(.003)
    assert not w.jobs
    for _ in range(8):a.processEvents()

with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp).resolve()/'Descargas'
    p.mkdir()
    for i,n in enumerate(['Clases','Fotos','Proyectos','Vídeos']):
        d=p/n/'2026'
        d.mkdir(parents=True)
        with (d/'ejemplo.bin').open('wb') as f:f.truncate((i+1)*1048576)
    for name in ['Notas.txt','Viaje.jpg','Tutorial.mp4','Lectura.pdf','Backup.zip','Audio.mp3']:
        with (p/name).open('wb') as f:f.truncate(524288)
    w=Window(p)
    w.testing=True
    w.config=p.parent/'config.tmp'
    w.resize(1160,740)
    w.show()
    wait()
    assert len(w.sizes)==4 and w.grid.item(0,2).text()=="1.0 MiB"
    for n in ['Clases','Fotos','Lectura.pdf']:
        i=next(i for i,r in enumerate(w.shown) if r.path.name==n)
        w.grid.item(i,0).setCheckState(Qt.CheckState.Checked)
    assert len(w.selected())==3 and w.summary(w.selected())=='3.5 MiB'
    w.sort(2)
    wait()
    assert len(w.selected())==3
    if 'capture' in sys.argv:
        w.address.setText('Descargas')
        w.grab().save('Ordenix_1.4_Seleccion.png')
    w.confirm=lambda _:False
    w.discard()
    assert (p/'Fotos').is_dir()
    w.confirm=lambda _:True
    w.discard()
    wait()
    assert not (p/'Fotos').exists()
    expected=["Clases","Fotos","Lectura.pdf"]
    for attempt in range(4):
        w.view(4)
        wait()
        names=sorted(r.note for r in recycle(p))
        count=w.dash.stats[2][0].text()
        if count=="3" and names==expected:break
        print(f"Papelera, intento {attempt+1}: panel={count!r}, recuperables={names!r}, detalle={w.desc.toolTip()!r}",flush=True)
        time.sleep(.15*(attempt+1))
    assert names==expected, f"Papelera: se esperaban {expected}, se encontraron {names}"
    assert count=="3", f"El panel indica {count!r} para {names}"
    w.view(3)
    wait()
    assert len(w.rows)==3
    w.mark_page()
    w.restore(False)
    wait()
    assert (p/'Clases'/'2026'/'ejemplo.bin').is_file() and (p/'Lectura.pdf').is_file()
    w.view(0)
    wait()
    w.mark_page()
    QTimer.singleShot(100,lambda:a.activeModalWidget().accept())
    w.discard()
    wait()
    w.view(3)
    wait()
    w.mark_page()
    QTimer.singleShot(100,lambda:a.activeModalWidget().accept())
    with patch.object(QInputDialog,'getText',return_value=('NO',True)):w.restore(True)
    assert len(recycle(p))==10
    QTimer.singleShot(100,lambda:a.activeModalWidget().accept())
    with patch.object(QInputDialog,'getText',return_value=('ELIMINAR',True)):w.restore(True)
    wait()
    assert not recycle(p) and w.recovered
    w.close()
    print('Lotes y confirmaciones OK')
