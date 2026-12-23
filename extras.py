from PyQt6.QtCore import Qt,QThread,QTimer,pyqtSignal
from PyQt6.QtWidgets import *
from pathlib import Path
import threading,os,time
import servicios
from ordenix import size,signature

class Job(QThread):
    progress=pyqtSignal(int)
    def __init__(self,fn):
        super().__init__()
        self.stop=threading.Event()
        self.fn=fn
    def run(self):
        try:self.result=self.fn(self)
        except Exception as e:self.result=e


class Finder(QDialog):
    def __init__(self,w):
        super().__init__(w)
        self.w=w
        self.setWindowTitle("Búsqueda indexada")
        self.resize(790,500)
        self.job=None
        v=QVBoxLayout(self)
        self.status=w.label(v,"","hint")
        self.status.setWordWrap(True)
        row=w.line(v)
        self.q=QLineEdit()
        self.q.setPlaceholderText("Buscar por nombre dentro de la carpeta indexada…")
        row.addWidget(self.q,1)
        self.create=w.button(row,"Indexar carpeta",self.index,"primary")
        self.erase=w.button(row,"Borrar índice",self.delete)
        self.waiter=QTimer(self)
        self.waiter.setSingleShot(True)
        self.waiter.timeout.connect(lambda:w.call(self.search))
        self.q.textChanged.connect(lambda:self.waiter.start(180))
        self.entries=QListWidget()
        self.entries.itemDoubleClicked.connect(lambda *_:w.call(self.open_result))
        v.addWidget(self.entries,1)
        w.label(v,"Hasta 100 resultados. Vuelve a indexar para recoger cambios. El índice local contiene nombres y rutas.","hint").setWordWrap(True)
        self.go=w.button(v,"Localizar en Mis archivos",self.open_result)
        self.search()

    def delete(self):
        if QMessageBox.question(self,"Borrar índice","¿Eliminar el catálogo de búsquedas de este equipo? Los archivos originales se conservan.")==QMessageBox.StandardButton.Yes:
            servicios.INDEX.unlink(missing_ok=True)
            self.search()
    def reject(self):
        if self.job:self.job.stop.set()
        else:super().reject()
    def closeEvent(self,event):
        if self.job:
            self.job.stop.set()
            event.ignore()
        else:event.accept()
    def index(self):
        if self.job:
            self.job.stop.set()
            return
        name=QFileDialog.getExistingDirectory(self,"Indexar una carpeta",str(self.w.folder))
        if not name:return
        self.waiter.stop()
        self.status.setText("Creando índice local…")
        self.job=Job(lambda j:servicios.build_index(name,j.stop,progress=j.progress.emit))
        self.job.progress.connect(lambda n:self.status.setText(f"{n:,} archivos registrados…"))
        self.job.finished.connect(self.finished_job)
        self.create.setText("Cancelar")
        for widget in (self.erase,self.go,self.q,self.entries):widget.setEnabled(False)
        self.job.start(QThread.Priority.LowPriority)
    def finished_job(self):
        result=self.job.result
        self.job.deleteLater()
        self.job=None
        self.create.setText("Indexar carpeta")
        for widget in (self.erase,self.go,self.q,self.entries):widget.setEnabled(True)
        self.w.call(self.search)
        if isinstance(result,Exception):self.status.setText(str(result))
        elif result is None:self.status.setText("Cancelado. Se conserva el índice anterior.")
        else:self.status.setText(self.status.text()+f" · {result[1]} omisiones")
    def search(self):
        self.entries.clear()
        meta,self.rows=servicios.search_index(self.q.text())
        self.status.setText(f"{meta[0]}   ·   {meta[2]:,} archivos   ·   "+time.strftime('%d/%m %H:%M',time.localtime(meta[1])) if meta else "Elige una carpeta para crear tu primer índice de nombres.")
        for path,n in self.rows:
            self.entries.addItem(f"{Path(path).name}   ·   {size(n)}\n{Path(path).parent}")
    def open_result(self):
        if self.job:return
        i=self.entries.currentRow()
        if i<0:return
        p=Path(self.rows[i][0])
        if p.resolve(strict=True)!=p:raise ValueError("La ruta cambió. Actualiza el índice.")
        signature(p)
        self.accept()
        self.w.pending_query=p.name
        self.w.go(p.parent)


def settings(w):
    d=QDialog(w)
    d.setWindowTitle("Servicios opcionales")
    d.resize(530,340)
    v=QVBoxLayout(d)
    w.label(v,"Monitor de almacenamiento","subtitle")
    watch=QCheckBox("Actualizar el espacio libre cada 15 segundos")
    watch.setChecked(w.monitor)
    v.addWidget(watch)
    w.label(v,"Solo mientras Ordenix está abierto. No vuelve a recorrer las carpetas.","hint").setWordWrap(True)
    w.label(v,"Ori con Ollama","subtitle")
    model=QLineEdit(w.model)
    model.setPlaceholderText("Nombre de un modelo local ya instalado")
    v.addWidget(model)
    w.label(v,"Escribe IA: seguido de tu pregunta. Se enviarán el texto y las cifras de espacio a Ollama en este PC. Puede consumir varios GB de RAM. Deja vacío para desactivar.","hint").setWordWrap(True)
    memory=QCheckBox("Recordar mi meta de espacio por unidad al cerrar")
    memory.setChecked(w.memory)
    v.addWidget(memory)
    w.label(v,"Al desactivarlo se borran las metas guardadas. Los mensajes no se guardan.","hint").setWordWrap(True)
    updates=QCheckBox("Buscar actualizaciones con WinGet al abrir")
    updates.setEnabled(bool(servicios.PACKAGE_ID))
    updates.setChecked(bool(servicios.PACKAGE_ID and w.auto_update))
    v.addWidget(updates)
    if not servicios.PACKAGE_ID:w.label(v,"Disponible cuando Ordenix tenga un paquete oficial publicado.","hint")
    w.button(v,"Guardar",d.accept,"primary")
    if d.exec():
        w.model=model.text().strip()
        w.monitor=watch.isChecked()
        w.memory=memory.isChecked()
        w.goals={str(w.pc.drive.currentData()):w.pc.ori.goal} if w.memory and w.pc.ori.goal else {} if not w.memory else w.goals
        w.auto_update=updates.isChecked()
        w.pc.monitoring()
        w.save()
