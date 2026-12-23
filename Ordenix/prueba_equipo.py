import tempfile,sys,time
from pathlib import Path
from app import QApplication,Window
from equipo import Entry
a=QApplication([])
a.setStyle('Fusion')
def wait():
    for _ in range(3000):
        a.processEvents()
        if not w.jobs and not w.pc.worker:break
        time.sleep(.003)
    assert not w.jobs and not w.pc.worker
    for _ in range(8):a.processEvents()

with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()/'Equipo de prueba'
    root.mkdir()
    for i,name in enumerate(['Juegos','Universidad','Vídeos','Descargas','Documentos','Música','Proyectos']):
        folder=root/name
        folder.mkdir()
        with (folder/'muestra.txt').open('wb') as f:f.truncate((9-i)*16384)
    from unittest.mock import patch
    with patch("equipo.drives",return_value=[root]),patch("equipo.installed",return_value=[]):
        w=Window()
        wait()
    w.testing=True
    w.config=root.parent/'config.tmp'
    w.show()
    wait()
    w.nick="Alex"
    assert w.browser.isHidden() and not w.pc.isHidden()
    wait()
    pc=w.pc
    assert len(pc.current)==7 and pc.current[0].name=='Juegos'
    pc.ask("¿Qué carpeta pesa más?")
    pc.ask("¿Y la segunda?")
    assert pc.ori.focus.name=="Universidad"
    pc.follow()
    wait()
    assert pc.chosen().name=="Universidad"
    if "capture" in sys.argv:
        pc.location.setText(root.name)
        pc.note.setText("Universidad")
        pc.chat.clear()
        pc.say("Hola, Alex. ¿Qué te gustaría revisar en este equipo?")
        pc.ask("¿Qué carpeta pesa más?")
        pc.ask("¿Y la segunda?")
        wait()
        w.grab().save("Ordenix_1.2_Mapa.png")
    pc.map.repaint()
    wait()
    assert pc.map.rows
    pc.pick(pc.current[1])
    assert pc.chosen().name=="Universidad"
    pc.mark_folder()
    wait()
    assert len(w.selected())==1 and w.selected()[0].path==root/'Universidad'
    w.computer()
    w.memory=True
    pc.ask("Necesito 20 GB libres")
    assert w.goals[str(root)]==20*1024**3
    pc.reset_ori()
    assert w.goals[str(root)]==0
    pc.ask("¿Qué creció?")
    pc.togglemap()
    assert pc.list.isVisible()
    pc.togglemap()
    pc.primary()
    wait()
    assert pc.snap.root==root/'Universidad'
    pc.back()
    wait()
    pc.showtab('files')
    pc.list.selectRow(0)
    pc.explore()
    wait()
    assert w.mode==0 and w.folder==root/'Juegos'
    w.computer()
    pc.showtab('clean')
    assert len(pc.current)==7
    pc.showtab('games')
    from extras import Finder
    import servicios
    with patch('servicios.INDEX',root.parent/'local.db'),patch('extras.servicios.search_index',return_value=(None,[])):
        f=Finder(w)
        f.show()
        wait()
        f.reject()
    w.monitor=True
    pc.monitoring()
    assert pc.timer.isActive()
    w.monitor=False
    pc.monitoring()
    assert not pc.timer.isActive()
    w.close()
    print('Panel de equipo OK')
