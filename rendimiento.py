"""Medición local de la ventana principal y dos modos con archivos desechables."""
import os,sys,tempfile,time
from pathlib import Path
from app import QApplication,Window

def rss():
    if sys.platform=="win32":
        import ctypes as c
        class Memory(c.Structure):
            _fields_=[("cb",c.c_ulong),("faults",c.c_ulong),("peak",c.c_size_t),("working",c.c_size_t),("extra",c.c_size_t*6)]
        m=Memory()
        m.cb=c.sizeof(m)
        if not c.windll.psapi.GetProcessMemoryInfo(c.c_void_p(-1),c.byref(m),m.cb):
            return "N/D"
        return f"{m.working/1048576:.1f} MiB"
    if Path("/proc/self/status").exists():
        return f"{int(Path('/proc/self/status').read_text().split('VmRSS:')[1].split()[0])/1024:.1f} MiB"
    return "N/D"

app=QApplication([])
app.setStyle('Fusion')
def wait():
    for i in range(5000):
        app.processEvents()
        if not w.jobs and not w.pc.worker:break
        time.sleep(.004)
    assert not w.jobs
    for i in range(10):app.processEvents()

with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp).resolve()
    for i in range(1000):(path/f'archivo{i:04d}.txt').touch()
    w=Window(path)
    w.testing=True
    w.show()
    wait()
    w.computer(path)
    wait()
    assert w.pc.snap.count==1000
    print("Mi equipo con 1000 archivos",rss())
    w.view(4)
    wait()
    print("Carpeta con 1000 archivos",rss())
    w.view(0)
    wait()
    for eco in (True,False):
        w.eco=eco
        w.render(0)
        wait()
        assert w.next.isVisible()
        print("Ligero" if eco else "Normal",w.grid.rowCount(),"filas",rss())
        w.next.click()
        wait()
        assert w.page==1
        w.render(999)
        assert not w.next.isVisible() and w.shown[-1].path.name=="archivo0999.txt"
    w.close()
