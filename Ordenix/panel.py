from PyQt6.QtWidgets import *
from PyQt6.QtCore import Qt,QThread,pyqtSignal,QTimer
from PyQt6.QtGui import QDesktopServices
from pathlib import Path
import os,sys,time,shutil,threading,html
import equipo,servicios
from mapa import Map
from extras import Job,Finder
from visual import symbol
from ordenix import size,guard,BIN,growth,DATA
from guia import clean


class Reader(QThread):
    update=pyqtSignal(object)
    def __init__(self,root,light,discover,apps):
        super().__init__()
        self.root,self.light,self.discover,self.apps=root,light,discover,apps
        self.stop=threading.Event()
        self.result=None
        self.remains=[]
        self.inventory_error=False
    def run(self):
        try:
            if self.discover:self.apps=equipo.installed(self.stop)
            if self.discover and not self.stop.is_set():
                try:self.remains=servicios.refresh_inventory(self.apps)
                except Exception:self.inventory_error=True
            self.update.emit(equipo.Snapshot(self.root,apps=self.apps))
            self.result=equipo.scan(self.root,self.stop,self.update.emit,self.light,self.apps)
        except Exception as exc:self.result=exc


class Panel(QWidget):
    def __init__(self,w):
        super().__init__()
        self.w=w
        self.ready=False
        self.mapping=True
        self.changes=[]
        self.extra=None
        self.remains=[]
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.worker=None
        self.ori=equipo.Ori()
        self.tab='folders'
        self.current=[]
        self.stack=[]
        self.latest=None
        self.halt_close=False
        v=QVBoxLayout(self)
        v.setContentsMargins(18,20,24,15)
        v.setSpacing(12)
        top=w.line(v)
        self.title=w.label(top,'Almacenamiento','heading')
        top.addStretch()
        self.drive=QComboBox()
        self.drive.setMinimumWidth(115)
        self.drive.setStyleSheet("QComboBox {background:#e2ebff;color:#183a78;border-radius:7px;padding:9px} QAbstractItemView{background:white;color:#153768}")
        self.drive.activated.connect(lambda i:self.start(self.drive.itemData(i),True))
        top.addWidget(self.drive)
        w.button(top,"Detectar USB",self.detect)
        self.updatebtn=w.button(top,"Actualizar",lambda:self.start(self.drive.currentData(),True))
        self.cancel=w.button(top,"Detener",self.stop)
        card=QFrame()
        card.setObjectName('drivecard')
        card.setStyleSheet("""QFrame#drivecard{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #1c3568,stop:1 #2852a2);border-radius:15px}
        QFrame#drivecard QLabel{color:#ecf4ff}
        QFrame#drivecard QLabel#metric{font-size:26px;font-weight:700;color:white}
        QFrame#drivecard QProgressBar{background:#5773ae;border-radius:5px}
        QFrame#drivecard QProgressBar::chunk{background:#60e0c4;border-radius:5px}""")
        v.addWidget(card)
        disk=QVBoxLayout(card)
        disk.setContentsMargins(18,12,18,12)
        head=w.line(disk)
        self.free=w.label(head,'','metric')
        head.addStretch()
        self.used=w.label(head,'','hint')
        self.meter=QProgressBar()
        self.meter.setTextVisible(False)
        self.meter.setFixedHeight(10)
        disk.addWidget(self.meter)
        self.progress=w.label(disk,'','hint')
        split=w.line(v)
        v.setStretch(2,1)
        left=QVBoxLayout()
        split.addLayout(left,5)
        self.tabs={}
        tabs=w.line(left)
        for key,label in [('folders','Carpetas'),('files','Grandes'),('apps','Apps'),('games','Juegos'),('clean','Liberar')]:
            b=w.button(tabs,label,lambda key=key:self.showtab(key))
            b.setCheckable(True)
            b.setStyleSheet("QPushButton{padding:8px 5px} QPushButton:checked{background:#295eda;color:white;border-color:#295eda}")
            self.tabs[key]=b
        toolbar=w.line(left)
        self.up=w.button(toolbar,"↑",self.back)
        self.location=w.label(toolbar,"","hint")
        self.location.setMinimumWidth(1)
        self.location.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred)
        toolbar.setStretch(1,1)
        self.mapbtn=w.button(toolbar,"Lista",self.togglemap)
        self.filter=QLineEdit()
        self.filter.setPlaceholderText("Filtrar lista")
        self.filter.setMaximumWidth(145)
        self.filter.textChanged.connect(self.populate)
        toolbar.addWidget(self.filter)
        self.list=QTableWidget(0,2)
        self.list.verticalHeader().hide()
        self.list.verticalHeader().setDefaultSectionSize(43)
        self.list.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeMode.Stretch)
        self.list.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter)
        self.list.setColumnWidth(1,115)
        self.list.setShowGrid(False)
        self.list.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.list.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.list.cellDoubleClicked.connect(lambda *_:w.call(self.primary))
        self.list.itemSelectionChanged.connect(self.describe)
        left.addWidget(self.list,1)
        self.map=Map()
        self.map.chosen.connect(self.pick)
        left.addWidget(self.map,1)
        self.note=w.label(left,'','hint')
        self.note.setWordWrap(True)
        self.note.setMaximumHeight(54)
        buttons=w.line(left)
        self.action=w.button(buttons,"Analizar carpeta",self.primary,"primary")
        self.secondary=w.button(buttons,"Explorar",self.explore)
        self.markfolder=w.button(buttons,"Marcar en archivos",self.mark_folder)
        self.gaming=w.button(buttons,"Modo Gaming",self.game_plan)
        right=QFrame()
        right.setObjectName("card")
        split.addWidget(right,3)
        box=QVBoxLayout(right)
        box.setContentsMargins(13,13,13,13)
        headori=w.line(box)
        w.label(headori,"").setPixmap(symbol(5).scaled(30,30,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
        w.label(headori,"Ori","subtitle")
        headori.addStretch()
        w.label(headori,"●  Local","hint")
        w.button(headori,"Reiniciar",self.reset_ori).setStyleSheet("padding:4px;font-size:11px")
        self.chat=QTextBrowser()
        self.chat.setStyleSheet("border:none;background:transparent;font-size:14px")
        self.chat.document().setMaximumBlockCount(50)
        self.chat.setMinimumWidth(210)
        box.addWidget(self.chat,1)
        self.cta=w.button(box,"Ver recomendación",self.follow,"primary")
        self.cta.hide()
        chips=w.line(box)
        for title,prompt in [('¿Qué pesa más?','¿Qué carpeta pesa más?'),('Mi meta','¿Cuánto me falta?')]:
            b=w.button(chips,title,lambda p=prompt:self.ask(p))
            b.setStyleSheet('padding:5px;font-size:12px')
        line=w.line(box)
        self.input=QLineEdit()
        self.input.setMaxLength(160)
        self.input.setPlaceholderText("Necesito 30 GB libres")
        self.input.returnPressed.connect(lambda:w.call(lambda:self.ask(self.input.text())))
        line.addWidget(self.input,1)
        w.button(line,'→',lambda:self.ask(self.input.text())).setToolTip("Enviar")
        self.foot=w.label(v,'','hint')
        self.foot.setWordWrap(True)
        self.cancel.hide()

    def mark_folder(self):
        r=self.chosen()
        if not r or not r.path:return
        guard(r.path.parent)
        self.w.focus_path=r.path
        try:self.w.go(r.path.parent)
        except Exception:
            self.w.focus_path=None
            raise

    def game_plan(self):
        dlg=QDialog(self)
        dlg.setWindowTitle("Modo Gaming · Plan de espacio")
        dlg.resize(570,450)
        box=QVBoxLayout(dlg)
        self.w.label(box,"¿Qué juegos podrías quitar?","heading")
        self.w.label(box,"Simulación con tamaños declarados de todo el equipo. Revisa la unidad y tus partidas antes de desinstalar.","hint").setWordWrap(True)
        games=[g for g in self.snap.apps if g.game]
        view=QListWidget()
        box.addWidget(view)
        for g in games:
            row=QListWidgetItem(g.name+"    ·    "+(size(g.amount) if g.amount else "Sin tamaño"))
            row.setToolTip(str(g.path or g.note))
            row.setCheckState(Qt.CheckState.Unchecked)
            view.addItem(row)
        total=self.w.label(box,"Marca tus candidatos." if games else "No se detectaron juegos. Prueba Actualizar.","subtitle")
        def change(*_):
            chosen=[g for i,g in enumerate(games) if view.item(i).checkState()==Qt.CheckState.Checked]
            total.setText(f"{len(chosen)} juegos  ·  {size(sum(g.amount for g in chosen))} estimados  ·  {sum(not g.amount for g in chosen)} sin tamaño")
        view.itemChanged.connect(change)
        self.w.button(box,"Abrir Aplicaciones instaladas",lambda:self.navigate("appswin"))
        self.w.button(box,"Cerrar",dlg.accept,"primary")
        dlg.exec()

    def remember(self):
        if self.w.memory:
            self.w.goals[str(self.drive.currentData())]=self.ori.goal
            self.w.call(self.w.save)

    def monitoring(self):
        self.timer.stop()
        if self.w.monitor and self.ready:self.timer.start(15000)

    def tick(self):
        before=self.available
        self.disk()
        if self.available and abs(self.available-before)>1024**2:
            self.progress.setToolTip("Cambio desde la medición anterior: "+("+" if self.available>before else "−")+size(abs(self.available-before)))
        if self.ori.goal and before<self.ori.goal<=self.available:
            self.say("¡Meta alcanzada! Tienes "+size(self.available)+" libres.")

    def detect(self):
        if self.worker:return
        roots=equipo.drives()
        old=self.drive.currentData()
        self.drive.clear()
        for p in roots:self.drive.addItem("Unidad "+(p.drive or p.name),p)
        self.drive.setCurrentIndex(roots.index(old) if old in roots else 0)
        self.start(self.drive.currentData(),True)

    def togglemap(self):
        self.mapping=not self.mapping
        self.populate()

    def pick(self,r):
        if r in self.current:
            self.list.selectRow(self.current.index(r))
            self.note.setText(f"{r.name}  ·  {size(r.amount)}  ·  "+("Espera o detén el análisis." if self.worker else "Pulsa Analizar carpeta para entrar."))
            self.ori.focus=r
            self.ori.topic='folders'

    def background(self,fn):
        if self.extra:
            self.say("Estoy terminando la consulta anterior.")
            return
        self.extra=Job(fn)
        self.extra.finished.connect(self.end_extra)
        self.extra.start()

    def end_extra(self):
        value=self.extra.result
        self.extra.deleteLater()
        self.extra=None
        if isinstance(value,Exception):
            self.say(f"No pude completar la consulta. {value}")
        else:self.say(value)
        if self.halt_close:QTimer.singleShot(0,self.w.close)

    def residual(self):
        dlg=QDialog(self)
        dlg.setWindowTitle("Posibles restos de programas")
        dlg.resize(650,390)
        box=QVBoxLayout(dlg)
        self.w.label(box,"Las coincidencias pueden contener datos personales. No borres una carpeta solo porque aparezca aquí.","hint").setWordWrap(True)
        items=QListWidget()
        box.addWidget(items)
        for path,name in self.remains:items.addItem(f"{name}\n{path}")
        if not self.remains:
            self.w.label(box,"Sin coincidencias. Se necesitan inventarios de distintas instalaciones.","hint").setWordWrap(True)
        def review():
            if items.currentRow()>=0:
                p=self.remains[items.currentRow()][0]
                dlg.accept()
                self.w.go(p)
        self.w.button(box,"Explorar selección",review)
        self.w.button(box,"Cerrar",dlg.reject)
        dlg.exec()


    def reset_ori(self):
        self.chat.clear()
        self.ori=equipo.Ori()
        self.remember()
        self.cta.hide()
        self.say("Empecemos de nuevo. ¿Qué te gustaría revisar?")

    def launch(self,folder=None):
        if self.ready:
            self.disk()
            return
        roots=[folder] if folder else equipo.drives()
        for p in roots:self.drive.addItem(f"Unidad {p.drive or p.name}",p)
        self.ready=True
        if self.w.memory:self.ori.goal=self.w.goals.get(str(roots[0]),0)
        self.monitoring()
        if self.w.auto_update and servicios.PACKAGE_ID and not folder:
            self.background(lambda j:servicios.upgrade())
        if self.w.autoscan:
            self.start(roots[0],True)
            greeting=self.w.welcome()+". Soy Ori. Estoy revisando el espacio de tu equipo. ¿Cuánto quieres liberar?"
        else:
            self.snap=equipo.Snapshot(roots[0])
            self.disk()
            self.updatebtn.setText("Analizar")
            self.progress.setText("Análisis manual · Pulsa Analizar cuando quieras revisar el disco.")
            self.showtab("folders")
            greeting=self.w.welcome()+". Pulsa Analizar para ver tus carpetas y aplicaciones."
        if self.ori.goal:greeting+=" Recuerdo tu meta de "+size(self.ori.goal)+" libres."
        self.say(greeting)
        if self.w.voice:self.w.say(greeting)

    def disk(self):
        try:
            d=shutil.disk_usage(self.drive.currentData())
            self.available=d.free
            self.free.setText(size(d.free)+" libres")
            self.used.setText(f"{size(d.used)} usados de {size(d.total)}   ·   {100*d.used/max(1,d.total):.1f}%")
            self.meter.setValue(round(100*d.used/max(1,d.total)))
        except OSError:
            self.available=0
            self.free.setText("Unidad inaccesible")
            self.used.clear()
            self.meter.reset()

    def start(self,path,reset=False):
        if self.worker:return
        self.updatebtn.setText("Actualizar")
        if reset:self.stack=[]
        self.ori.focus=None
        self.ori.topic="folders"
        self.ori.previous=None
        self.cta.hide()
        if getattr(self,'snap',None) and self.snap.root.drive!=path.drive:self.ori.goal=0
        self.changes=[]
        if reset and self.w.memory:self.ori.goal=self.w.goals.get(str(path),0)
        apps=[] if reset else self.snap.apps
        self.snap=equipo.Snapshot(path,apps=apps)
        self.disk()
        self.worker=Reader(path,self.w.eco,reset and not getattr(self.w,"testing",False),apps)
        self.worker.update.connect(self.accept)
        self.worker.finished.connect(self.finish)
        self.drive.setEnabled(False)
        self.updatebtn.setEnabled(False)
        self.cancel.setEnabled(True)
        self.cancel.show()
        self.showtab('folders')
        self.progress.setText("Leyendo tamaños en segundo plano…")
        self.worker.start(QThread.Priority.LowPriority)

    def stop(self):
        if self.worker:
            self.worker.stop.set()
            self.cancel.setEnabled(False)
            self.progress.setText("Deteniendo el análisis…")

    def accept(self,snap):
        self.snap=snap
        status="Parcial" if snap.stopped else "Finalizado" if snap.complete else "Analizando"
        self.progress.setText(f"{status}   ·   {snap.count:,} archivos   ·   {snap.missed:,} omisiones   ·   {size(snap.direct)} en el nivel superior")
        if self.tab in ('folders','files') or not self.current:self.populate()

    def finish(self):
        job=self.worker
        result=job.result
        self.worker=None
        if job.discover and not job.stop.is_set():
            self.remains=job.remains
            if job.inventory_error:self.say("El inventario local no pudo actualizarse.")
        job.deleteLater()
        self.drive.setEnabled(True)
        self.updatebtn.setEnabled(True)
        self.cancel.hide()
        if isinstance(result,Exception):
            self.progress.setText("No se pudo completar la lectura.")
            self.say(str(result))
        else:
            self.accept(result)
            self.disk()
            if result.complete and not result.stopped and not getattr(self.w,"testing",False) and self.w.config==DATA/"settings.json":
                key=str(result.root)
                prev=self.w.baselines.pop(key,{})
                self.changes=growth(prev,[r for r in result.folders if r.note!="Parcial"])
                self.w.baselines[key]={r.name:r.amount for r in result.folders if r.note!="Parcial"}
                self.w.baselines=dict(list(self.w.baselines.items())[-10:])
                self.w.call(self.w.save)
                if self.changes:
                    diff,name=self.changes[0]
                    self.say(f"{name} creció {size(diff)} desde la lectura anterior. Revisa el contenido. Los permisos pueden afectar la comparación.")
            if not result.stopped and result.folders and not self.ori.turn:
                top=result.folders[0]
                self.say(f"La carpeta más grande de {result.root} es {top.name} ({size(top.amount)}). Puedes abrirla por niveles o preguntarme por tus juegos.")
        if self.halt_close:QTimer.singleShot(0,self.w.close)

    def showtab(self,tab):
        if tab in ("apps","games","files","folders") and tab!=self.ori.topic:
            self.ori.topic=tab
            self.ori.focus=None
        self.tab=tab
        for k,b in self.tabs.items():b.setChecked(k==tab)
        self.filter.clear()
        self.populate()

    def populate(self,*_):
        s=self.snap
        t=self.tab
        self.up.setVisible(bool(self.stack) and t in ('files','folders'))
        self.up.setEnabled(not self.worker)
        self.location.setText(str(s.root) if t in ('folders','files') else "Todo el equipo")
        self.location.setToolTip(self.location.text())
        self.list.setHorizontalHeaderLabels([dict(folders="Carpetas más grandes",files="Archivos más grandes",apps="Aplicaciones instaladas",games="Juegos detectados",clean="Opciones de limpieza")[t],"Tamaño" if t!='clean' else 'Acción'])
        old=self.chosen()
        actions=[
          equipo.Entry("Temporales y papelera de Windows",0,"windows"),
          equipo.Entry("Programas que ya no utilizas",0,"appswin"),
          equipo.Entry("Juegos instalados",0,"games"),
          equipo.Entry("Archivos grandes de esta unidad",0,"files"),
          equipo.Entry("Duplicados de tu carpeta de trabajo",0,"cleanup"),
          equipo.Entry("Papelera de tu carpeta de trabajo",0,"bin"),
          equipo.Entry("Posibles restos de programas",0,"residue")]
        rows=dict(folders=s.folders,files=s.files,apps=s.apps,games=[r for r in s.apps if r.game],clean=actions)[t]
        q=clean(self.filter.text().strip())
        self.current=[r for r in rows if q in clean(r.name+' '+r.note)]
        visible=t=="folders" and self.mapping
        self.mapbtn.setVisible(t=="folders")
        self.mapbtn.setText("Lista" if visible else "Mapa")
        self.map.setVisible(visible)
        self.list.setVisible(not visible)
        if visible:self.map.set_rows(self.current)
        self.list.setUpdatesEnabled(False)
        self.list.clearSelection()
        self.list.setRowCount(len(self.current))
        for i,r in enumerate(self.current):
            label=QTableWidgetItem(r.name)
            label.setToolTip(str(r.path or r.note))
            self.list.setItem(i,0,label)
            self.list.setItem(i,1,QTableWidgetItem("Revisar" if t=='clean' else ("≥ "+size(r.amount) if r.amount else "Incompleto") if t=="folders" and r.note=="Parcial" else size(r.amount) if r.amount or t not in ('apps','games') else "Sin dato"))
        if old is not None and old not in self.current and self.ori.focus==old:
            self.ori.focus=None
        self.list.setUpdatesEnabled(True)
        if old in self.current:self.list.selectRow(self.current.index(old))
        self.foot.setText({"folders":"Hasta 150 carpetas directas. Tamaños lógicos aproximados. Los enlaces y las rutas sin permiso se omiten.",
        "files":"Hasta 60 archivos de mayor tamaño. Selecciona uno para ir a su carpeta. El tamaño no indica que se pueda borrar.",
        "apps":"Inventario del equipo. Tamaños declarados, a veces incompletos. No se suman al espacio ocupado.",
        "games":"Detección aproximada por Steam, Epic y rutas de instalación. Puede faltar algún juego o aparecer un lanzador.",
        "clean":"Los cambios requieren revisión. La papelera local sigue ocupando espacio hasta eliminar definitivamente su contenido."}[t])
        self.action.setText(dict(folders="Analizar carpeta",files="Localizar archivo",apps="Desinstalar en Windows",games="Desinstalar en Windows",clean="Revisar")[t])
        self.gaming.setVisible(t=="games")
        self.markfolder.setVisible(t=="folders")
        self.secondary.setVisible(t in ('folders','apps','games'))
        self.describe()

        if visible:self.foot.setText("Mapa de las 12 carpetas más grandes. Porcentajes respecto al área mostrada. Selecciona un bloque para explorar.")
    def chosen(self):
        indexes=self.list.selectionModel().selectedRows()
        if indexes and indexes[0].row()<len(self.current):return self.current[indexes[0].row()]

    def describe(self):
        r=self.chosen()
        self.markfolder.setEnabled(bool(r and r.path and not self.worker and BIN not in r.path.parts))
        self.secondary.setEnabled(bool(r and r.path and BIN not in r.path.parts))
        self.action.setEnabled(bool(r) and not (self.tab=='folders' and self.worker))
        if not self.current:
            self.note.setText("Recopilando datos…" if self.worker else "No hay coincidencias disponibles.")
        elif not r:self.note.setText("Selecciona una fila para ver sus opciones.")
        elif self.tab=='clean':self.note.setText("Se abrirá la herramienta correspondiente para revisar la selección.")
        elif self.tab=='folders' and self.worker:self.note.setText("Espera a que termine o detén el análisis para profundizar.")
        else:
            self.ori.focus=r
            self.ori.topic=self.tab
            detail=str(r.path or r.note)
            if self.tab in ('apps','games'):detail=r.note+" · "+str(r.path or "Ruta no declarada")
            self.note.setText(detail)
            self.note.setToolTip(detail)

    def primary(self):
        r=self.chosen()
        if not r:return
        if self.tab=='folders':
            if r.path and BIN in r.path.parts:
                self.say('Para revisar la papelera abre la carpeta de origen y selecciona Papelera.')
                return
            if not self.worker and r.path:
                self.stack.append(self.snap.root)
                self.start(r.path)
        elif self.tab=='files':self.explore()
        elif self.tab=='clean':self.navigate(r.note)
        else:
            if self.w.confirm(f"¿Abrir Aplicaciones instaladas y copiar «{r.name}» al portapapeles? Pega el nombre en el buscador de Windows y revisa el editor antes de desinstalar."):
                QApplication.clipboard().setText(r.name)
                self.navigate('appswin')

    def back(self):
        if self.stack and not self.worker:self.start(self.stack.pop())

    def explore(self):
        r=self.chosen()
        if not r or not r.path:return
        path=r.path.parent if self.tab=='files' else r.path
        if self.tab=='files':self.w.pending_query=r.name
        try:self.w.go(path)
        except Exception:
            self.w.pending_query=""
            raise

    def navigate(self,action):
        if action=="index":Finder(self.w).exec()
        elif action=="residue":self.residual()
        elif action=="map":
            self.mapping=True
            self.showtab("folders")
        elif action in self.tabs:self.showtab(action)
        elif action in ('appswin','windows'):
            if sys.platform!='win32':raise ValueError("Esta acción requiere Windows.")
            os.startfile("ms-settings:appsfeatures" if action=="appswin" else "ms-settings:storagesense")
        elif action in ('cleanup','browse','bin'):
            self.w.view({'cleanup':1,'browse':0,'bin':3}[action])

    def say(self,text,user=False):
        color=("#97bbff" if self.w.dark else "#285ccb") if not user else ("#61d6bc" if self.w.dark else "#137562")
        self.chat.append(f'<p style="margin-bottom:9px"><b style="color:{color}">{"Tú" if user else "Ori"}</b><br>{html.escape(text)}</p>')
        self.chat.verticalScrollBar().setValue(self.chat.verticalScrollBar().maximum())

    def ask(self,text):
        if not text.strip():return
        self.input.clear()
        self.disk()
        self.say(text,True)
        if clean(text.strip()).startswith("ia:"):
            self.cta.hide()
            if not self.w.model:
                self.say("En Servicios escribe el nombre de tu modelo local de Ollama para usar IA. También puedes preguntarme sin el prefijo IA.")
                return
            context=f"Equipo: {size(self.available)} libres. Tema: {self.ori.topic}. Meta: {size(self.ori.goal) if self.ori.goal else 'sin fijar'}."
            model=self.w.model
            self.say("Consultando el modelo local…")
            self.background(lambda j:servicios.ask_model(model,text.split(":",1)[1],context))
            return
        if clean(text.strip()) in ('si','dale','ok','hazlo','vamos','abrir','ver','muestrame') and self.cta.isVisible():
            self.follow()
            return
        q=clean(text)
        if any(word in q for word in ("crecio","crecieron","crecimiento","aumento")):
            self.cta.hide()
            self.say("Cambios destacados · "+", ".join(n+" +"+size(d) for d,n in self.changes[:3]) if self.changes else "Necesito dos análisis de la misma ubicación y un aumento de al menos 256 MiB y 20 % para destacar un cambio.")
            return
        if "gaming" in q:
            self.showtab("games")
            self.game_plan()
            return
        if "carpeta" in q and any(t in q for t in ("borrar","eliminar","papelera")):
            self.cta.hide()
            self.say("Selecciona una carpeta y pulsa Marcar en archivos. Puedes marcar más elementos y enviarlos a Papelera. Desde esa misma ubicación abre Papelera para restaurar o eliminar definitivamente.")
            return
        old=self.ori.goal
        reply=self.ori.respond(text,self.snap,self.available)
        if old!=self.ori.goal:self.remember()
        self.say(reply.text)
        self.cta.setText("Mostrar carpeta" if self.mapping and reply.action=="folders" and reply.entry else reply.button)
        self.cta.setVisible(bool(reply.action))
        if self.w.voice:self.w.say(reply.text)

    def follow(self):
        reply=self.ori.previous
        if not reply:return
        self.navigate(reply.action)
        if reply.entry in self.current:
            if self.tab=="folders" and self.mapping and reply.entry not in self.current[:12]:
                self.togglemap()
            index=self.current.index(reply.entry)
            self.list.selectRow(index)
            self.list.scrollToItem(self.list.item(index,0))
            if self.tab=="folders" and self.mapping:self.pick(reply.entry)
