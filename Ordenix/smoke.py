from app import *
import tempfile
a=QApplication([])
a.setStyle("Fusion")
tmp=tempfile.TemporaryDirectory()
p=Path(tmp.name)/"Descargas"
p.mkdir()
for name in ["Proyectos","Universidad","Fotografías"]:(p/name).mkdir()
for i,name in enumerate(["Apuntes de física.pdf","Apuntes de física (1).pdf","Costa del Pacífico.jpg","Diseño de personajes.png","Instalador.tmp","Música de fondo.mp3","Práctica de Python.zip","Informe del semestre.docx","Clase de cálculo.mp4"]):
 f=p/name
 with f.open('wb') as out:
  out.write(bytes([max(1,i)]))
  out.truncate(max(i,1)*1250000)
 t=time.time()-(240 if i in (4,7) else 7+i)*86400
 os.utime(f,(t,t))
w=Window(p)
w.testing=True
w.show()
def wait():
 for _ in range(1500):
  a.processEvents()
  if not w.jobs:break
  time.sleep(.002)
 assert not w.jobs
 a.processEvents()
wait()
print(w.grid.rowCount())
assert w.grid.rowCount()==12
w.grab().save(str(p.parent/'Ordenix-explorador.png'))
w.view(1)
wait()
assert w.grid.rowCount()==3,w.grid.rowCount()
w.grab().save(str(p.parent/'Ordenix-limpieza.png'))
w.grid.selectRow(0)
w.confirm=lambda text:True
w.discard()
wait()
w.view(3)
wait()
assert w.grid.rowCount()==1
w.grid.selectRow(0)
w.restore(False)
wait()
assert not w.grid.rowCount()
w.view(2)
wait()
assert w.grid.rowCount()>0
w.add(p/'Proyectos')
wait()
w.tabs.setCurrentIndex(0)
wait()
assert w.folder==p
print('OK')
