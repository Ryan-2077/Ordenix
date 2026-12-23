from app import *
import tempfile
a=QApplication([])
a.setStyle('Fusion')
tmp=tempfile.TemporaryDirectory()
p=Path(tmp.name)/'Descargas'
p.mkdir()
for d in ('Universidad','Proyectos','Fotografías'):(p/d).mkdir()
for i,n in enumerate(['Presupuesto.xlsx','Tutorial.mp4','Apuntes.pdf','Física.pdf','Código.py','Música.mp3','Recursos.zip','Paisaje.png','Clip.mp4','Campus.jpg']):
 with (p/n).open('wb') as f:f.truncate([2,18,8,8,1,9,12,19,15,14][i]*1048576)
(p/'Notas.txt').write_text('Ideas para Ordenix\n\n• Organizar las facturas por año.\n• Revisar los documentos duplicados.\n• Guardar una copia de los apuntes.',encoding='utf8')
w=Window(p)
w.config=p/'.settings'
w.nick="Missael"
w.show()
def wait():
 for i in range(2000):
  a.processEvents()
  if not w.jobs:break
  time.sleep(.003)
 assert not w.jobs
 for i in range(6):a.processEvents()
def shot(name):
 wait()
 if 'capture' in sys.argv:
  w.address.setText(str(p.relative_to(p.parent)))
  w.grab().save('/mnt/data/Ordenix-'+name+'.png')
wait()
w.favs=[str(p/d) for d in ('Universidad','Proyectos','Fotografías')]
w.favorites()
w.view(4)
shot('Inicio')
w.dash.ask.setText("¿Qué archivo pesa más?")
w.chat()
assert "Paisaje.png" in w.dash.message.toPlainText()
w.dash.ask.setText("Sí")
w.chat()
wait()
assert w.mode==0 and w.total==1
w.view(4)
wait()
w.toggle_theme()
w.dash.ask.setText("¿Cuánto espacio queda?")
w.chat()
shot('Ori')
w.toggle_theme()
assert w.dash.stats[1][0].text()=='11'
from PyQt6.QtGui import QImage
img=QImage(480,320,QImage.Format.Format_RGB32)
img.fill(QColor("#e1edff"))
paint=QPainter(img)
for i,h in enumerate([80,175,100,240,155,205]):
 paint.fillRect(44+i*68,288-h,45,h,QColor(COLORS[i]))
paint.end()
img.save(str(p/"Informe.png"))
w.view(0)
wait()
w.toggle_layout()
w.toggle_panel()
from visual import similar_images
img.save(str(p/'Informe2.png'))
assert len(similar_images(inspect_folder(p,180)[0],w.stop)[0])==1
assert thumbnail(next(r for r in w.shown if r.path.name=='Informe.png'),84).width()==84
w.tiles.setCurrentRow(next(i for i,r in enumerate(w.shown) if r.path.name=='Notas.txt'))
assert 'Ideas' in w.details.toPlainText()
w.toggle_theme()
w.tiles.setCurrentRow(next(i for i,r in enumerate(w.shown) if r.path.name=='Notas.txt'))
shot('Cuadricula')
w.view(2)
shot('Disco')
w.view(0)
wait()
w.toggle_layout()
w.grid.selectRow(3)
wait()
assert len(w.selected())==1
w.toggle_panel()
w.toggle_theme()
w.view(1)
wait()
assert w.grid.rowCount()>=1
print("OK")
