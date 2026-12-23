import sys,os,threading,guia,extras,bienvenida
os.environ.setdefault("QT_OPENGL","software")
def stage(name):
    if "--probar-inicio" in sys.argv and sys.stderr is not None:
        print("[Inicio] "+name, file=sys.stderr,flush=True)
stage("Importando Qt 6")
from ordenix import *
from visual import theme,Dashboard,thumbnail,excerpt,symbol,COLORS
from PyQt6.QtCore import QSize
import ordenix
if not getattr(sys,"frozen",False): ordenix.APP_PATH=Path(__file__).resolve()
from PyQt6.QtCore import Qt,QUrl,QMimeData,QThread,pyqtSignal,QTimer
from PyQt6.QtGui import QAction,QDesktopServices,QDrag,QColor,QIcon,QPixmap,QPainter,QFont
from PyQt6.QtWidgets import *

STYLE = """
QWidget {font: 10pt 'Segoe UI','DejaVu Sans'; color:#25334b}
QMainWindow,QWidget#main,QDialog {background:#f7f9fc}
QFrame#rail {background:#16243c;border-radius:0}
#rail QLabel,#rail QPushButton {color:#dce6fb;background:transparent;text-align:left}
#rail QPushButton {padding:7px 11px;border:0}
#rail QPushButton:hover,#rail QPushButton:checked {background:#304769;color:white}
#rail QLabel#brand {font-size:23px;font-weight:700;color:white}
#rail QLabel#small {color:#95aac8;font-size:11px;font-weight:600}
QLabel#heading {font-size:24px;font-weight:700;color:#172b49}
QLabel#hint {color:#5b708a}
QPushButton,QToolButton,QLineEdit,QSpinBox {padding:8px 11px;border:1px solid #dae2ee;border-radius:7px;background:white}
QPushButton:hover,QToolButton:hover {background:#e9effc}
QPushButton#primary {background:#295eda;color:white;border:1px solid #295eda;font-weight:600}
QPushButton#primary:hover {background:#184cc1}
QPushButton#danger {color:#ae2939}
QTableWidget {background:white;border:1px solid #dee5f0;border-radius:9px;outline:none;selection-background-color:#e1ecff;selection-color:#1648ac}
QTableWidget::item {border-bottom:1px solid #eef2f7;padding:5px}
QHeaderView::section {background:#edf2fa;border:0;padding:10px;color:#506580;font-weight:600}
QTabBar::tab {min-width:120px;background:#e8eef7;padding:8px 21px;margin-right:2px;border-radius:6px}
QTabBar::tab:selected {background:#dce8ff;color:#174fc4;font-weight:600}
QProgressBar {border:none;background:#e3ebf8;border-radius:4px;height:8px}
QProgressBar::chunk {background:#3974ea;border-radius:4px}
QMenu {background:white;padding:5px} QMenu::item {padding:7px 20px} QMenu::item:selected {background:#e0ecff}
"""
def badge(kind):
    colors={"Carpeta":"#de9727","Documentos":"#3370db","Imágenes":"#9062cf","Audio":"#148d7c","Vídeos":"#d15b77","Comprimidos":"#bc7729"}
    pix=QPixmap(26,26)
    pix.fill(Qt.GlobalColor.transparent)
    p=QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(colors.get(kind,"#6682a5")))
    if kind=="Carpeta":
        p.drawRoundedRect(1,4,12,8,2,2)
        p.drawRoundedRect(1,7,24,16,3,3)
    else:
        p.drawRoundedRect(3,1,20,24,4,4)
        p.setPen(Qt.GlobalColor.white)
        p.drawLine(8,10,18,10)
        p.drawLine(8,14,16,14)
    p.end()
    return QIcon(pix)


class Worker(QThread):
    part=pyqtSignal(object)
    done=pyqtSignal(object)
    def __init__(self,fn):
        super().__init__()
        self.fn=fn
    def run(self):
        try:
            result=self.fn()
        except Exception as e:
            result=e
        self.done.emit(result)


class Grid(QTableWidget):
    def __init__(self,win):
        super().__init__(0,4)
        self.win=win
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.DragDrop)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setShowGrid(False)
        self.verticalHeader().hide()
        self.verticalHeader().setDefaultSectionSize(44)
        self.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter)
        self.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeMode.Stretch)
        self.setIconSize(QPixmap(24,24).size())
    def startDrag(self,actions):
        if self.win.mode!=0:return
        mime=QMimeData()
        mime.setUrls([QUrl.fromLocalFile(str(r.path)) for r in self.win.selected() if r.sig])
        if mime.urls():
            drag=QDrag(self)
            drag.setMimeData(mime)
            drag.exec(Qt.DropAction.CopyAction)
    def dragEnterEvent(self,e):
        if self.win.mode==0 and e.mimeData().hasUrls():
            e.setDropAction(Qt.DropAction.CopyAction)
            e.accept()
    dragMoveEvent=dragEnterEvent
    def dropEvent(self,e):
        if self.win.mode!=0:return
        paths=[Path(u.toLocalFile()) for u in e.mimeData().urls() if u.isLocalFile()]
        i=self.indexAt(e.position().toPoint()).row()
        folder=self.win.folder
        if i>=0 and not self.win.shown[i].sig:
            folder=self.win.shown[i].path
        e.setDropAction(Qt.DropAction.CopyAction)
        e.accept()
        self.win.call(lambda:self.win.drop(paths,folder))


class Window(QMainWindow):
    def __init__(self,start=None,defer=False):
        super().__init__()
        self.setWindowTitle("Ordenix 1.4.0")
        self.setWindowIcon(QIcon(symbol(5)))
        self.dark=self.tiles_mode=self.panel_on=False
        self.sizes={}
        self.marked={}
        self.focus_path=None
        self.measuring=threading.Event()
        self.updating=False
        self.recovered=[]
        self.baselines={}
        self.memory=False
        self.goals={}
        self.intro_seen=False
        self.autoscan=True
        self.nick=Path.home().name[:24].title()
        self.startpath=self.pending_query=""
        self.voice=self.eco=self.monitor=self.auto_update=False
        self.model=""
        self.themes=True
        self.activity=[]
        self.age_limit=180
        self.speaker=None
        self.greeted=False
        self.stop=threading.Event()
        self.landing=start is None
        self.resize(1280,790)
        self.setMinimumSize(1000,620)
        self.setStyleSheet(STYLE)
        self.config=DATA/"settings.json"
        self.favs,self.rules,self.clip,self.undo=[],[],[],[]
        self.mode=self.page=0
        self.sortcol=0
        self.rev=False
        self.shown,self.rows=[],[]
        self.jobs=[]
        if self.config.exists() and "--probar-inicio" not in sys.argv and Path(sys.argv[0]).name not in {"smoke.py","test_ui.pyw","rendimiento.py","prueba_equipo.py","prueba_inicio.py","prueba_lotes.py"}:
            try:
                data=json.loads(self.config.read_text(encoding="utf8"))
                self.memory=data.get("memory",False)
                self.goals=data.get("goals",{}) if self.memory else {}
                self.recovered=data.get("recovered",[])
                self.baselines=data.get("baselines",{})
                self.intro_seen=data.get("intro_seen",False)
                self.autoscan=data.get("autoscan",True)
                self.dark=data.get("dark",False)
                self.nick=data.get("nick",self.nick)
                self.voice=data.get("voice",False)
                self.monitor=data.get("monitor",False)
                self.model=data.get("model","")
                self.auto_update=data.get("auto_update",False)
                self.themes=data.get("topics",True)
                self.eco=data.get("eco",False)
                self.activity=data.get("activity",[])[:50]
                self.age_limit=data.get("days",180)
                self.startpath=data.get("startpath","")
                self.favs=data["favorites"]
                self.rules=data["rules"]
            except Exception:
                QMessageBox.warning(self,"Preferencias","No se pudieron leer las preferencias.")
        center=QWidget()
        center.setObjectName("main")
        self.setCentralWidget(center)
        horizontal=QHBoxLayout(center)
        horizontal.setContentsMargins(0,0,0,0)
        rail=QFrame()
        rail.setObjectName("rail")
        rail.setFixedWidth(202)
        horizontal.addWidget(rail)
        self.left=QVBoxLayout(rail)
        self.left.setContentsMargins(13,16,13,12)
        self.left.setSpacing(1)
        brand=self.line(self.left)
        self.label(brand,"").setPixmap(symbol(5).scaled(35,35,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
        self.label(brand,"Ordenix","brand")
        brand.addStretch()
        self.left.addSpacing(5)
        self.label(self.left,"   ESPACIO DE TRABAJO","small")
        self.pcbutton=self.button(self.left,"Mi equipo",self.computer)
        self.pcbutton.setCheckable(True)
        self.pcbutton.setIcon(QIcon(symbol(2)))
        self.pcbutton.setIconSize(QSize(19,19))
        self.nav=[None]*5
        for i,t in [(0,"Mis archivos"),(4,"Ori en carpeta"),(1,"Limpieza"),(2,"Por categoría"),(3,"Papelera")]:
            b=self.button(self.left,t,lambda i=i:self.view(i))
            b.setCheckable(True)
            b.setIcon(QIcon(symbol(i)))
            b.setIconSize(QSize(19,19))
            self.nav[i]=b
        self.button(self.left,"Buscar en índice",lambda:extras.Finder(self).exec()).setShortcut("Ctrl+K")
        self.left.addSpacing(2)
        self.label(self.left,"   FAVORITOS","small")
        self.favbox=QVBoxLayout()
        favscroll=QScrollArea()
        favscroll.setWidgetResizable(True)
        favscroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        favscroll.setStyleSheet("QScrollArea,QWidget#fav {background:transparent;border:none}")
        container=QWidget()
        container.setObjectName("fav")
        container.setLayout(self.favbox)
        self.favbox.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.favbox.setContentsMargins(0,0,0,0)
        favscroll.setWidget(container)
        self.left.addWidget(favscroll,1)
        self.favorites()
        self.button(self.left,"Guía y privacidad",lambda:bienvenida.guide(self))
        self.button(self.left,"Servicios",lambda:extras.settings(self))
        self.button(self.left,"Actividad",self.history_dialog)
        self.button(self.left,"Preferencias",self.preferences)
        self.themebtn=self.button(self.left,"Modo oscuro",self.toggle_theme)
        self.button(self.left,"⚙   Mis reglas",self.edit_rules)
        self.button(self.left,"＋   Abrir carpeta",self.choose)
        from panel import Panel
        self.pc=Panel(self)
        self.pc.hide()
        horizontal.addWidget(self.pc,1)
        self.browser=QWidget()
        horizontal.addWidget(self.browser,1)
        body=QVBoxLayout(self.browser)
        body.setContentsMargins(18,20,26,17)
        body.setSpacing(12)
        top=self.line(body)
        self.tabs=QTabBar()
        self.tabs.setTabsClosable(True)
        self.tabs.setExpanding(False)
        self.tabs.setElideMode(Qt.TextElideMode.ElideNone)
        self.tabs.setUsesScrollButtons(True)
        self.tabs.currentChanged.connect(lambda i:self.call(self.change))
        self.tabs.tabCloseRequested.connect(self.close_tab)
        top.addWidget(self.tabs,1)
        self.button(top,"＋",lambda:self.add(self.folder)).setToolTip("Nueva pestaña")
        self.search=QLineEdit()
        self.search.setPlaceholderText("Buscar · ext:pdf >1mb")
        self.search.setToolTip("Combina palabras con ext:pdf, tipo:imagenes, >10mb, <2gb o >180d")
        self.search.setClearButtonEnabled(True)
        self.search.setFixedWidth(210)
        top.addWidget(self.search)
        self.search.textChanged.connect(self.unmark)
        path=self.line(body)
        self.button(path,"↑",lambda:self.go(self.folder.parent)).setToolTip("Subir un nivel")
        self.address=QLineEdit()
        path.addWidget(self.address,1)
        self.address.returnPressed.connect(lambda:self.call(lambda:self.go(Path(self.address.text()).expanduser())))
        self.star=self.button(path,"☆",self.favorite)
        self.star.setToolTip("Añadir o quitar de favoritos")
        self.button(path,"Actualizar",self.refresh)
        title=self.line(body)
        self.heading=self.label(title,"","heading")
        title.addStretch()
        self.layoutbtn=self.button(title,"Cuadrícula",self.toggle_layout)
        self.panelbtn=self.button(title,"Vista previa",self.toggle_panel)
        self.age=self.label(title,"Antiguos desde")
        self.days=QSpinBox()
        self.days.setRange(1,36500)
        self.days.setValue(self.age_limit)
        self.days.setSuffix(" días")
        title.addWidget(self.days)
        self.apply=self.button(title,"Analizar",self.refresh,"primary")
        self.desc=self.label(body,"","hint")
        self.desc.setWordWrap(True)
        self.bar=QProgressBar()
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(8)
        body.addWidget(self.bar)
        self.actions=self.line(body)
        self.grid=Grid(self)
        self.dash=Dashboard(self)
        body.addWidget(self.dash,1)
        self.content=QWidget()
        area=QHBoxLayout(self.content)
        area.setContentsMargins(0,0,0,0)
        body.addWidget(self.content,1)
        area.addWidget(self.grid,1)
        self.tiles=QListWidget()
        self.tiles.setViewMode(QListView.ViewMode.IconMode)
        self.tiles.setMovement(QListView.Movement.Static)
        self.tiles.setResizeMode(QListView.ResizeMode.Adjust)
        self.tiles.setGridSize(QSize(145,125))
        self.tiles.setIconSize(QSize(84,72))
        self.tiles.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.tiles.itemDoubleClicked.connect(lambda it:self.call(lambda:self.open(self.shown[self.tiles.row(it)])))
        self.tiles.itemSelectionChanged.connect(self.status)
        area.addWidget(self.tiles,1)
        self.panel=QFrame()
        self.panel.setObjectName('preview')
        self.panel.setFixedWidth(248)
        area.addWidget(self.panel)
        side=QVBoxLayout(self.panel)
        self.caption=self.label(side,"","subtitle")
        self.caption.setWordWrap(True)
        self.picture=self.label(side,"")
        self.picture.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.details=QTextEdit()
        self.details.setReadOnly(True)
        side.addWidget(self.details,1)
        for widget in (self.grid,self.tiles):
            widget.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            widget.customContextMenuRequested.connect(lambda pos,widget=widget:self.popup(widget,pos))
        self.apply_theme()
        self.grid.cellDoubleClicked.connect(lambda i,c:self.call(lambda:self.open(self.shown[i])))
        self.grid.horizontalHeader().sectionClicked.connect(self.sort)
        self.grid.itemSelectionChanged.connect(self.status)
        self.grid.itemChanged.connect(self.checked)
        self.tiles.itemChanged.connect(self.checked)
        bottom=self.line(body)
        self.markbtn=self.button(bottom,"Marcar página",self.mark_page)
        self.clearbtn=self.button(bottom,"Limpiar",self.unmark)
        self.info=self.label(bottom,"","hint")
        self.cancel=self.button(bottom,"Cancelar análisis",self.stop.set)
        self.cancel.hide()
        bottom.addStretch()
        self.prev=self.button(bottom,"‹",lambda:self.render(self.page-1))
        self.next=self.button(bottom,"›",lambda:self.render(self.page+1))
        self.actions_list=[]
        for k,fn in [("Ctrl+C",lambda:self.copy(False)),("Ctrl+X",lambda:self.copy(True)),("Ctrl+V",self.paste),("Ctrl+T",lambda:self.add(self.folder)),("Ctrl+F",self.search.setFocus),("F5",self.refresh),("Delete",self.discard)]:
            a=QAction(self)
            a.setShortcut(k)
            a.triggered.connect(lambda _,fn=fn:self.call(fn) if not isinstance(self.focusWidget(),QLineEdit) else None)
            self.addAction(a)
            self.actions_list.append(a)
        home=Path.home()
        if start is None and self.startpath and Path(self.startpath).is_dir() and BIN not in Path(self.startpath).parts:
            start=Path(self.startpath)
        self.initial_dir=start or next((home/n for n in ("Downloads","Descargas","Documents") if (home/n).is_dir()),home)
        if not defer:self.add(self.initial_dir)

    def computer(self,initial=None):
        self.measuring.set()
        self.pcbutton.setChecked(True)
        for b in self.nav:b.setChecked(False)
        self.browser.hide()
        self.pc.show()
        for a in self.actions_list:a.setEnabled(False)
        self.pc.launch(initial)

    def welcome(self):
        return guia.greeting(self.nick)

    def chat(self):
        question=self.dash.ask.text().strip()
        if not question or self.mode!=4 or not hasattr(self,'profile'):return
        self.dash.ask.clear()
        if guia.clean(question).strip("¡!¿?. ") in {"si","vale","vamos","hazlo","dale","ok"} and self.current_reply.label:
            self.follow_reply()
            return
        reply=guia.answer(question,[r for r,t in self.rows],self.profile,self.free,self.days.value())
        self.reply(reply,question)
        if self.voice:self.say(reply.text)

    def reply(self,reply,question=""):
        self.current_reply=reply
        self.dash.question.setText(question if question else "Sugerencia para esta carpeta")
        self.dash.message.setPlainText(reply.text)
        self.dash.question.setToolTip(question)
        self.dash.act.setText(reply.label)
        self.dash.act.setVisible(bool(reply.label))

    def follow_reply(self):
        answer=self.current_reply
        self.pending_query=answer.query
        self.view(answer.view)

    def say(self,text):
        if self.speaker and self.speaker.poll() is None:self.speaker.terminate()
        try:
            self.speaker=guia.speak(text)
            self.check_voice()
        except OSError:
            self.info.setText("Voz de Windows no disponible. Puedes seguir usando el chat.")

    def check_voice(self):
        if not self.speaker:return
        if self.speaker.poll() is None:QTimer.singleShot(650,self.check_voice)
        elif self.speaker.returncode:self.info.setText("No se pudo reproducir la voz de Windows.")

    def similar(self):
        from visual import similar_images
        rows=[r for r,t in self.rows]
        def show(result):
            pairs,count=result
            self.desc.setText(f"Comparé {count} imágenes. Encontré {len(pairs)} pares parecidos.")
            if not pairs:return
            dialog=QDialog(self)
            dialog.setWindowTitle("Comparar imágenes")
            dialog.resize(690,395)
            layout=QVBoxLayout(dialog)
            title=self.label(layout,"","subtitle")
            columns=self.line(layout)
            cards=[]
            for _ in range(2):
                part=QVBoxLayout()
                columns.addLayout(part,1)
                picture=self.label(part,"")
                picture.setAlignment(Qt.AlignmentFlag.AlignCenter)
                caption=self.label(part,"")
                caption.setWordWrap(True)
                cards.append((picture,caption))
            self.label(layout,"El parecido es una estimación. Esta vista no elimina archivos.","hint")
            nav=self.line(layout)
            index=0
            def display(n):
                nonlocal index
                index=n%len(pairs)
                title.setText(f"Par {index+1} de {len(pairs)}")
                for r,(pic,name) in zip(pairs[index],cards):
                    pix=thumbnail(r,245)
                    pic.clear()
                    if pix:pic.setPixmap(pix)
                    name.setText(r.path.name+" · "+size(r.sig[2]))
            self.button(nav,"Anterior",lambda:display(index-1))
            self.button(nav,"Siguiente",lambda:display(index+1))
            self.button(nav,"Cerrar",dialog.accept,"primary")
            display(0)
            dialog.exec()
        self.task(lambda:similar_images(rows,self.stop),show,True)

    def preferences(self):
        dlg=QDialog(self)
        dlg.setWindowTitle("Preferencias de Ordenix")
        dlg.resize(500,365)
        form=QVBoxLayout(dlg)
        self.label(form,"¿Cómo quieres que te salude Ori?","subtitle")
        nick=QLineEdit(self.nick)
        nick.setMaxLength(24)
        form.addWidget(nick)
        self.label(form,"Carpeta del explorador y la limpieza","hint")
        bar=self.line(form)
        folder=QLineEdit(self.startpath)
        folder.setPlaceholderText("Descargas por defecto")
        bar.addWidget(folder,1)
        self.button(bar,"Elegir",lambda:folder.setText(QFileDialog.getExistingDirectory(dlg,"Carpeta inicial") or folder.text()))
        voice=QCheckBox("Leer el saludo y las respuestas con la voz de Windows")
        voice.setChecked(self.voice)
        voice.setEnabled(sys.platform=="win32")
        form.addWidget(voice)
        topics=QCheckBox("Proponer carpetas de estudios, facturas y trabajo")
        topics.setChecked(self.themes)
        form.addWidget(topics)
        eco=QCheckBox("Modo ligero · menos filas y sin miniaturas en cuadrícula")
        eco.setChecked(self.eco)
        form.addWidget(eco)
        age=QSpinBox()
        age.setRange(1,36500)
        age.setValue(self.days.value())
        age.setPrefix("Antiguos desde ")
        age.setSuffix(" días")
        form.addWidget(age)
        self.button(form,"Guardar preferencias",dlg.accept,"primary")
        if dlg.exec():
            newpath=folder.text().strip()
            if newpath:
                dest=Path(newpath).expanduser().resolve(strict=True)
                if not dest.is_dir() or BIN in dest.parts:raise ValueError("Elige una carpeta válida.")
                newpath=str(dest)
            self.startpath=newpath
            self.nick=nick.text().strip()
            self.themes,self.voice,self.eco=topics.isChecked(),voice.isChecked(),eco.isChecked()
            if not self.voice and self.speaker and self.speaker.poll() is None:self.speaker.terminate()
            self.days.setValue(age.value())
            self.save()
            if self.mode==4:self.heading.setText(self.welcome())
            self.refresh()

    def rename_series(self):
        items=self.files()
        prefix,ok=QInputDialog.getText(self,"Renombrar en serie","Prefijo para los archivos numerados desde 001")
        if ok:self.preview(guia.rename_plan(self.folder,items,prefix.strip()))

    def history_dialog(self):
        dlg=QDialog(self)
        dlg.setWindowTitle("Actividad local · últimos 50 lotes")
        dlg.resize(640,360)
        box=QVBoxLayout(dlg)
        self.label(box,"Cambio de espacio libre tras el borrado definitivo","subtitle")
        peak=max([1]+[abs(v) for k,v in self.recovered])
        for k,v in self.recovered[:6]:
            bar=QProgressBar()
            bar.setRange(0,1000)
            bar.setValue(round(abs(v)*1000/peak))
            bar.setFormat(k+"   ·   "+("+" if v>=0 else "−")+size(abs(v)))
            bar.setMinimumHeight(25)
            box.addWidget(bar)
        self.label(box,"Medición del disco. Otras aplicaciones pueden influir en el resultado.","hint")
        rows=QListWidget()
        rows.addItems(self.activity or ["Aún no hay operaciones por lotes."])
        box.addWidget(rows)
        def clear_history():
            self.activity=[]
            self.recovered=[]
            self.baselines={}
            self.save()
            dlg.accept()
        self.button(box,"Borrar historial",clear_history)
        dlg.exec()

    def toggle_theme(self):
        self.dark=not self.dark
        self.apply_theme()
        if self.pc.isHidden():self.render(self.page)
        self.save()

    def apply_theme(self):
        self.setStyleSheet(theme(STYLE,self.dark))
        self.themebtn.setText('Modo claro' if self.dark else 'Modo oscuro')
        self.dash.ring.dark=self.dark
        self.dash.ring.update()

    def toggle_layout(self):
        self.tiles_mode=not self.tiles_mode
        self.layoutbtn.setText("Lista" if self.tiles_mode else "Cuadrícula")
        self.render(0)

    def toggle_panel(self):
        self.panel_on=not self.panel_on
        self.panel.setVisible(self.panel_on)
        self.panelbtn.setText("Cerrar vista" if self.panel_on else "Vista previa")
        self.preview_item()

    def preview_item(self):
        if not self.panel_on or self.mode!=0:return
        rows=self.selected()
        self.picture.clear()
        self.details.clear()
        self.caption.setText("Selecciona un archivo")
        if len(rows)!=1:return
        r=rows[0]
        self.caption.setText(r.path.name)
        if not r.sig:
            value=self.sizes.get(r.path)
            self.details.setPlainText(self.amount(r)+(f" · {value.count} archivos · {value.missed} omisiones" if value else ""))
            return
        try:
            pix=thumbnail(r,220)
            if r.path.suffix.lower()==".pdf" and r.sig[2]<25*1024*1024 and signature(r.path)==r.sig:
                from visual import pdf_preview
                pix=pdf_preview(r.path)
            if pix:self.picture.setPixmap(pix)
            self.details.setPlainText(size(r.sig[2])+"  ·  "+category(r.path)+"\n\n"+(excerpt(r) or ("" if pix else "Sin vista previa para este formato.")))
        except Exception:
            self.details.setPlainText("No se pudo leer el archivo.")

    def popup(self,widget,pos):
        if self.mode in (2,4):return
        item=widget.itemAt(pos)
        if item and not item.isSelected():
            widget.clearSelection()
            item.setSelected(True)
        menu=QMenu(self)
        def add(t,fn):menu.addAction(t,lambda checked=False:self.call(fn))
        rows=self.selected()
        if self.mode==0:
            if len(rows)==1:add('Abrir',lambda:self.open(rows[0]))
            if rows and all(r.sig for r in rows):
                add('Copiar',lambda:self.copy(False))
                add('Cortar',lambda:self.copy(True))
                if len(rows)==1:add('Renombrar',self.rename)
                add('Crear ZIP',self.zip)
                if len(rows)==1 and rows[0].path.suffix.lower()=='.zip':add('Extraer ZIP',self.unzip)
            if self.clip:add('Pegar',self.paste)
            add('Nueva carpeta',self.mkdir)
        if rows and self.mode in (0,1) and all(r.sig for r in rows):
            add('Archivar por año',self.archive)
        if rows and self.mode in (0,1):add("Mover a la papelera",self.discard)
        if self.mode==3 and rows:
            add('Restaurar',lambda:self.restore(False))
            add('Eliminar definitivamente',lambda:self.restore(True))
        if menu.actions():menu.exec(widget.viewport().mapToGlobal(pos))
        menu.deleteLater()

    def label(self,layout,text,style=""):
        w=QLabel(text)
        w.setTextFormat(Qt.TextFormat.PlainText)
        w.setObjectName(style)
        layout.addWidget(w)
        return w

    def line(self,layout):
        row=QHBoxLayout()
        row.setSpacing(7)
        layout.addLayout(row)
        return row

    def button(self,layout,text,fn,style=""):
        w=QPushButton(text)
        w.setObjectName(style)
        w.clicked.connect(lambda _:self.call(fn))
        layout.addWidget(w)
        return w

    def clear(self,layout):
        while layout.count():
            w=layout.takeAt(0).widget()
            if w:
                w.hide()
                w.deleteLater()

    def call(self,fn):
        try:fn()
        except Exception as e:QMessageBox.warning(self,"Ordenix",str(e))

    def task(self,fn,finish,cancellable=False):
        self.stop.clear()
        self.cancel.setVisible(cancellable)
        self.locked=[w for w in self.centralWidget().findChildren(QWidget) if not self.pc.isAncestorOf(w) and isinstance(w,(QPushButton,QTabBar,QLineEdit,QSpinBox,QTableWidget,QListWidget)) and w!=self.cancel and w.isEnabled()]
        for control in self.locked:control.setEnabled(False)
        for action in self.actions_list:action.setEnabled(False)
        self.desc.setText("Procesando archivos…")
        job=Worker(fn)
        self.jobs.append(job)
        def done(value):
            for control in self.locked:
                try:control.setEnabled(True)
                except RuntimeError:pass
            self.locked=[]
            for action in self.actions_list:action.setEnabled(True)
            self.cancel.hide()
            if cancellable and self.stop.is_set():
                self.desc.setText("Análisis cancelado. Pulsa Actualizar para volver a intentarlo.")
                return
            if isinstance(value,Exception):
                self.desc.setText(str(value))
                QMessageBox.warning(self,"Ordenix",str(value))
            else:self.call(lambda:finish(value))
        job.done.connect(done)
        job.finished.connect(lambda:self.jobs.remove(job))
        job.start()

    def closeEvent(self,e):
        if self.pc.extra:
            self.pc.halt_close=True
            self.pc.extra.stop.set()
            self.pc.say("Cerrando cuando termine la consulta en curso…")
            e.ignore()
            return
        if self.pc.worker:
            self.pc.halt_close=True
            self.pc.stop()
            e.ignore()
            return
        self.measuring.set()
        if self.jobs:
            self.stop.set()
            self.info.setText("Esperando a que finalice la operación…")
            e.ignore()
        else:
            if self.speaker and self.speaker.poll() is None:self.speaker.terminate()
            e.accept()

    def save(self):
        DATA.mkdir(exist_ok=True)
        temp=self.config.with_suffix(".tmp")
        temp.write_text(json.dumps(dict(memory=self.memory,goals=self.goals if self.memory else {},baselines=self.baselines,recovered=self.recovered,intro_seen=self.intro_seen,autoscan=self.autoscan,favorites=self.favs,rules=self.rules,dark=self.dark,monitor=self.monitor,model=self.model,auto_update=self.auto_update,nick=self.nick,voice=self.voice,topics=self.themes,eco=self.eco,startpath=self.startpath,days=self.days.value(),activity=self.activity)),encoding="utf8")
        temp.replace(self.config)

    def favorites(self):
        self.clear(self.favbox)
        for f in self.favs:
            self.button(self.favbox,"   "+Path(f).name[:18],lambda f=f:self.go(Path(f))).setToolTip(f)

    def favorite(self):
        f=str(self.folder)
        if f in self.favs:self.favs.remove(f)
        elif len(self.favs)<6:self.favs.append(f)
        else:raise ValueError("Quita un favorito antes de añadir otro.")
        self.save()
        self.favorites()
        self.star.setText("★" if f in self.favs else "☆")

    def edit_rules(self):
        text,ok=QInputDialog.getMultiLineText(self,"Mis reglas","Una regla por línea. La primera coincidencia gana.\nEjemplo  factura*.pdf = Facturas", "\n".join(f"{k} = {v}" for k,v in self.rules))
        if ok:
            rules=[]
            for line in text.splitlines():
                if not line.strip():continue
                k,sep,v=line.partition("=")
                if not sep or not k.strip():raise ValueError("Usa patrón = carpeta")
                rules.append((k.strip(),valid(v.strip())))
            self.rules=rules
            self.save()

    def choose(self):
        p=QFileDialog.getExistingDirectory(self,"Abrir carpeta",str(self.folder))
        if p:self.go(Path(p))

    def add(self,p):
        self.tabs.blockSignals(True)
        i=self.tabs.addTab(p.name or str(p))
        self.tabs.setCurrentIndex(i)
        self.tabs.blockSignals(False)
        self.go(p)

    def close_tab(self,i):
        if self.tabs.count()>1:self.tabs.removeTab(i)

    def change(self):
        if self.tabs.currentIndex()>=0:self.go(Path(self.tabs.tabData(self.tabs.currentIndex())))

    def go(self,p):
        p=p.resolve(strict=True)
        if not p.is_dir() or BIN in p.parts:raise ValueError("Elige una carpeta válida.")
        self.folder=p
        i=self.tabs.currentIndex()
        self.tabs.setTabText(i,p.name or str(p))
        self.tabs.setTabData(i,str(p))
        self.tabs.setTabToolTip(i,str(p))
        self.address.setText(str(p))
        self.star.setText("★" if str(p) in self.favs else "☆")
        if self.landing:
            self.mode=4
            self.computer()
        else:self.view(0)
        self.landing=False

    def view(self,i):
        self.pcbutton.setChecked(False)
        self.pc.hide()
        self.browser.show()
        for a in self.actions_list:a.setEnabled(True)
        self.mode=i
        self.dash.setVisible(i==4)
        self.content.setVisible(i!=4)
        self.search.setVisible(i!=4)
        self.layoutbtn.setVisible(i==0)
        self.panelbtn.setVisible(i==0)
        self.panel.setVisible(i==0 and self.panel_on)
        self.search.clear()
        self.sortcol,self.rev=0,False
        for k,b in enumerate(self.nav):b.setChecked(i==k)
        self.heading.setText(["Mis archivos","Limpieza recomendada","Almacenamiento","Papelera local",self.welcome()][i])
        for w in (self.age,self.days,self.apply):w.setVisible(i==1)
        self.bar.setVisible(i==2)
        self.clear(self.actions)
        if i==0:
            for name,fn in [("Organizar",self.organize),("Copiar",lambda:self.copy(False)),("Cortar",lambda:self.copy(True)),("Pegar",self.paste),("Papelera",self.discard)]:
                self.button(self.actions,name,fn,"primary" if name=="Organizar" else "")
            menu=QMenu(self)
            for name,fn in [("Comparar imágenes similares",self.similar),("Nueva carpeta",self.mkdir),("Renombrar archivo",self.rename),("Renombrar en serie",self.rename_series),("Crear ZIP",self.zip),("Extraer ZIP",self.unzip),("Archivar por año",self.archive),("Deshacer último lote",self.revert)]:
                menu.addAction(name,lambda checked=False,fn=fn:self.call(fn))
            self.button(self.actions,"Más",lambda:None).setMenu(menu)
        if i==1:
            self.button(self.actions,"Mover a papelera",self.discard,"primary")
            self.button(self.actions,"Archivar por año",self.archive)
        if i==3:
            self.button(self.actions,"Restaurar",lambda:self.restore(False),"primary")
            self.button(self.actions,"Eliminar definitivamente",lambda:self.restore(True),"danger")
        self.actions.addStretch()
        self.refresh()

    def refresh(self):
        if not self.pc.isHidden():return
        self.measuring.set()
        self.measuring=threading.Event()
        self.sizes.clear()
        self.marked.clear()
        folder,mode,days=self.folder,self.mode,self.days.value()
        self.rows=[]
        self.render(0)
        def load():
            if mode==2:
                totals,errs=storage(folder,self.stop)
                disk=shutil.disk_usage(folder)
                return [(Item(folder/k,(0,0,v,0),k),"") for k,v in totals.most_common()],errs,disk
            if mode==3:return [(r,"") for r in recycle(folder)],[],None
            items,errs=inspect_folder(folder,days)
            if mode==4:
                try:binrows=recycle(folder)
                except (OSError,ValueError) as exc:
                    errs.append(str(exc))
                    binrows=None
                return [(r,r.note) for r in items],errs,(shutil.disk_usage(folder),binrows)
            if mode==1:
                rows,more=advice(items,days,self.stop)
                return rows,errs+more,None
            return [(r,r.note) for r in items],errs,None
        def finish(result):
            self.rows,errs,disk=result
            if mode==4:
                self.dash.update_data(self.rows,disk[0],disk[1] or [])
                if disk[1] is None:
                    metric,hint=self.dash.stats[2]
                    metric.setText("—")
                    hint.setText("No se pudo leer la papelera")
                self.free=disk[0].free
                self.profile=guia.summary((r for r,t in self.rows),days)
                tip=guia.suggest(self.profile)
                self.reply(tip)
                text=f"Revisé {self.profile['count']} archivos en {folder.name or str(folder)}. Solo se analizó el nivel actual."
                if not self.greeted:
                    self.greeted=True
                    if self.voice:self.say(self.welcome()+". "+text+" "+tip.text)
            elif disk:
                self.bar.setValue(round(100*disk.used/max(1,disk.total)))
                text=f"Unidad · {size(disk.used)} usados de {size(disk.total)}   /   {size(disk.free)} libres. Abajo, contenido de esta carpeta y subcarpetas."
            elif mode==1:
                n=sum(r.sig[2] for r,t in self.rows if t.startswith("Duplicado"))
                text=f"Espacio estimado en duplicados · {size(n)}. Solo se libera al borrar las copias de la papelera."
            elif mode==3:text="Solo esta carpeta. Restaurar conserva el nombre original. El borrado definitivo libera espacio."
            else:text="Marca archivos y carpetas. Los tamaños incluyen subcarpetas. ≥ indica una lectura parcial."
            self.desc.setText(text+(f"   ·   {len(errs)} incidencias" if errs else ""))
            self.desc.setToolTip("\n".join(errs[:10]))
            if self.focus_path and mode==0:
                self.marked={r.path:r for r,t in self.rows if r.path==self.focus_path}
                if not self.marked:text="Elemento oculto o protegido. No se ha marcado."
                self.desc.setText(text)
                self.locate_mark=True
                self.focus_path=None
            if self.pending_query:
                q,self.pending_query=self.pending_query,""
                self.search.setText(q)
            else:self.render(0)
            if mode in (0,3) and "--probar-inicio" not in sys.argv:self.calculate()
        if "--probar-inicio" in sys.argv:
            stage("Leyendo carpeta de prueba")
            finish(load())
            stage("Tabla cargada")
        else:
            self.task(load,finish,mode in (1,2))

    def calculate(self):
        pending=[r.path for r,_ in self.rows if not r.sig]
        if not pending:return
        stop=self.measuring
        def compute():
            for path in pending:
                if stop.is_set():break
                job.part.emit((stop,path,measure(path,stop)))
        job=Worker(compute)
        self.jobs.append(job)
        job.part.connect(self.measured)
        job.finished.connect(lambda:self.jobs.remove(job))
        job.start(QThread.Priority.LowPriority)

    def measured(self,data):
        stop,path,value=data
        if stop.is_set() or stop is not self.measuring:return
        self.sizes[path]=value
        for i,r in enumerate(self.shown):
            if r.path==path:
                txt=self.amount(r)
                if self.tiles_mode and self.mode==0:
                    self.tiles.item(i).setToolTip(path.name+" · "+txt)
                else:
                    cell=self.grid.item(i,2)
                    cell.setText(txt)
                    cell.setToolTip(f"{value.count} archivos · {value.missed} omisiones")
                if path in self.marked or r in self.selected():self.status()
                break

    def amount(self,r):
        if r.sig:return size(r.sig[2])
        value=self.sizes.get(r.path)
        if value is None:return "Calculando…"
        if value.missed and not value.total:return "Incompleto"
        return ("≥ " if value.missed else "")+size(value.total)

    def summary(self,items):
        n=sum(r.sig[2] if r.sig else self.sizes[r.path].total if r.path in self.sizes else 0 for r in items)
        incomplete=any(not r.sig and (r.path not in self.sizes or self.sizes[r.path].missed) for r in items)
        return ("≥ " if incomplete else "")+size(n)

    def checked(self,it):
        if self.updating or self.mode not in (0,1,3):return
        if isinstance(it,QTableWidgetItem) and it.column()!=0:return
        i=self.tiles.row(it) if isinstance(it,QListWidgetItem) else it.row()
        if not 0<=i<len(self.shown):return
        r=self.shown[i]
        if it.checkState()==Qt.CheckState.Checked:self.marked[r.path]=r
        else:self.marked.pop(r.path,None)
        self.grid.clearSelection()
        self.tiles.clearSelection()
        self.status()

    def mark_page(self):
        self.marked.update((r.path,r) for r in self.shown)
        self.render(self.page)

    def unmark(self):
        self.marked.clear()
        self.render(self.page)

    def sort(self,i):
        self.rev=not self.rev if self.sortcol==i else False
        self.sortcol=i
        self.render(0)

    def render(self,page):
        mode=self.mode
        self.updating=True
        self.markbtn.setVisible(mode in (0,1,3))
        self.clearbtn.setVisible(mode in (0,1,3))
        tile=mode==0 and self.tiles_mode
        self.grid.setVisible(not tile)
        self.tiles.setVisible(tile)
        self.tiles.clear()
        self.grid.setRowCount(0)
        if mode==4:
            self.updating=False
            self.shown=[]
            self.prev.hide()
            self.next.hide()
            self.info.setText("Ordenix 1.4.0")
            return
        headers=["Nombre","Clase","Tamaño","Modificado"]
        if mode==1:headers[1]="Motivo y recomendación"
        if mode==2:headers=["Categoría","Proporción","Tamaño","Porcentaje"]
        self.grid.setHorizontalHeaderLabels(headers)
        for col,width in enumerate([0,370 if mode==1 else 145,132,125]):
            if col:self.grid.setColumnWidth(col,width)
        def name(r):return r.note if mode==3 else r.path.name
        query=self.search.text().strip().casefold()
        rows=[(r,t) for r,t in self.rows if (guia.matches(r,query) if mode==0 else query in name(r).casefold() or query in t.casefold())]
        def key(pair):
            r,t=pair
            sig=r.sig or (0,0,0,0)
            if self.sortcol==2:return (sig[2] if r.sig else self.sizes[r.path].total if r.path in self.sizes else -1,)
            return (bool(r.sig),[name(r).casefold(),t if mode==1 else category(r.path),sig[2],sig[3]][self.sortcol])
        if mode!=2:rows.sort(key=key,reverse=self.rev)
        else:rows.sort(key=lambda x:x[0].sig[2],reverse=True)
        self.total=len(rows)
        limit=(24 if self.eco else 48) if tile else (100 if self.eco else MAX_VISIBLE)
        self.page=max(0,min(page,(self.total-1)//limit))
        if getattr(self,"locate_mark",False):
            self.page=next((i//limit for i,(r,t) in enumerate(rows) if r.path in self.marked),0)
            self.locate_mark=False
        part=rows[self.page*limit:(self.page+1)*limit]
        self.shown=[r for r,t in part]
        self.grid.clearContents()
        if tile:
            for r,t in part:
                pix=None if self.eco else thumbnail(r,84)
                icon=QIcon(pix) if pix else QIcon(badge(category(r.path) if r.sig else "Carpeta").pixmap(26,26).scaled(52,52,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
                it=QListWidgetItem(icon,r.path.name)
                it.setCheckState(Qt.CheckState.Checked if r.path in self.marked else Qt.CheckState.Unchecked)
                it.setToolTip(r.path.name+" · "+self.amount(r))
                self.tiles.addItem(it)
            self.prev.setVisible(self.page>0)
            self.next.setVisible((self.page+1)*limit<self.total)
            self.updating=False
            self.status()
            return
        self.grid.setRowCount(len(part))
        total=sum(r.sig[2] for r,t in self.rows if r.sig)
        icons={}
        for i,(r,t) in enumerate(part):
            kind=category(Path(name(r))) if r.sig else "Carpeta"
            when=time.strftime("%d/%m/%Y",time.localtime(r.sig[3]/1e9)) if r.sig else ""
            vals=[name(r),t if mode==1 else kind,self.amount(r),when]
            if mode==2:
                percent=r.sig[2]*100/max(1,total)
                kind=r.note
                vals=[kind,"",size(r.sig[2]),f"{percent:.1f}%"]
            for j,v in enumerate(vals):
                cell=QTableWidgetItem(v)
                cell.setToolTip(v)
                if j==0:
                    if kind not in icons:icons[kind]=badge(kind)
                    cell.setIcon(icons[kind])
                    if mode in (0,1,3):cell.setCheckState(Qt.CheckState.Checked if r.path in self.marked else Qt.CheckState.Unchecked)
                elif j==1 and mode in (1,2):cell.setForeground(QColor("#91c1ff" if self.dark else "#2063bc"))
                else:cell.setForeground(QColor("#b4c7df" if self.dark else "#556984"))
                self.grid.setItem(i,j,cell)
                if mode==2 and j==1:
                    progress=QProgressBar()
                    progress.setRange(0,1000)
                    progress.setValue(round(percent*10))
                    progress.setTextVisible(False)
                    progress.setStyleSheet("QProgressBar{margin:15px 10px}QProgressBar::chunk{background:"+COLORS[i%8]+"}")
                    self.grid.setCellWidget(i,j,progress)
        self.prev.setVisible(self.page>0)
        self.next.setVisible((self.page+1)*limit<self.total)
        self.updating=False
        self.status()

    def selected(self):
        if self.mode==4:return []
        if self.marked:return list(self.marked.values())
        if self.mode==0 and self.tiles_mode:
            return [self.shown[self.tiles.row(it)] for it in self.tiles.selectedItems() if 0<=self.tiles.row(it)<len(self.shown)]
        return [self.shown[i.row()] for i in self.grid.selectionModel().selectedRows() if i.row()<len(self.shown)]

    def status(self):
        if self.updating:return
        self.preview_item()
        items=self.selected()
        self.info.setText(f"Página {self.page+1}   ·   {self.total} elementos   ·   {len(items)} {'marcados' if self.marked else 'seleccionados'}   ·   {self.summary(items)}")

    def files(self):
        items=self.selected()
        if not items or any(not r.sig for r in items):raise ValueError("Selecciona uno o más archivos.")
        return items

    def open(self,r):
        if self.mode>1:return
        if not r.sig:return self.go(r.path)
        if self.confirm("Abre solo archivos de confianza.\n"+r.path.name):
            verify(r,self.folder)
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(r.path))):raise ValueError("No se pudo abrir.")

    def confirm(self,text):
        return QMessageBox.question(self,"Ordenix",text,QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)==QMessageBox.StandardButton.Yes

    def batch(self,rows,fn,history=False,label="Operación"):
        self.measuring.set()
        dirname=self.folder.name
        before=shutil.disk_usage(self.folder).free if label=="Borrado definitivo" else None
        def work():
            success,errors=[],[]
            for r in rows:
                try:success.append(fn(r))
                except Exception as e:errors.append(str(e))
            return success,errors
        def done(result):
            successes,errors=result
            if before is not None and successes:
                try:
                    diff=shutil.disk_usage(self.folder).free-before
                    self.recovered=([(time.strftime("%d/%m %H:%M")+" "+self.folder.drive,diff)]+self.recovered)[:30]
                except OSError:pass
            if history and successes:self.undo=successes
            if label=="Deshacer":
                restored={m.destination for m in successes}
                self.undo=[m for m in self.undo if m.source not in restored]
            if "--probar-inicio" not in sys.argv and self.config==DATA/"settings.json" and not getattr(self,"testing",False):
                self.activity.insert(0,f"{time.strftime('%d/%m %H:%M')}   ·   {label}   ·   {dirname}   ·   {len(successes)} de {len(rows)}")
                self.activity=self.activity[:50]
                self.call(self.save)
            if errors:QMessageBox.warning(self,"Incidencias",f"{len(errors)} operaciones fallidas\n"+"\n".join(errors[:6]))
            self.refresh()
        self.task(work,done)

    def copy(self,cut):
        if self.mode!=0:return
        self.clip=self.files()
        self.cut=cut
        self.desc.setText(f"{len(self.clip)} archivos para {'mover' if cut else 'copiar'}. Abre el destino y pulsa Pegar.")

    def paste(self):
        if self.mode!=0:return
        if not self.clip:raise ValueError("Copia o corta archivos desde Ordenix.")
        rows=self.clip
        folder,cut=self.folder,self.cut
        if cut:self.clip=[]
        self.batch(rows,lambda r:transfer(r,folder,cut),label="Mover" if cut else "Copiar")

    def drop(self,paths,folder):
        items=[Item(p,signature(p),"") for p in paths]
        if items and self.confirm(f"¿Copiar {len(items)} archivos a {folder}?"):
            self.batch(items,lambda r:transfer(r,folder),label="Copiar")

    def review_items(self,items,purge=False):
        if not items:raise ValueError("Marca uno o más archivos o carpetas.")
        if any(not r.sig and (r.path not in self.sizes or self.sizes[r.path].missed) for r in items):
            raise ValueError("Espera a que termine el cálculo. Por seguridad, no se eliminan carpetas con lecturas incompletas.")
        names=[r.note if self.mode==3 else r.path.name for r in items]
        text=f"{len(items)} elementos en {self.folder} · {self.summary(items)} de tamaño lógico.\n"
        if any(not r.sig for r in items):text+="Incluye las carpetas completas con todos sus archivos, también los ocultos.\n"
        text+="\n"+"\n".join(names[:6])+(f"\nY {len(names)-6} más…" if len(names)>6 else "")
        if len(items)>6:
            d=QDialog(self)
            d.setWindowTitle("Revisar todos los elementos")
            d.resize(580,430)
            box=QVBoxLayout(d)
            self.label(box,f"{len(items)} elementos · {self.summary(items)}","subtitle")
            listing=QListWidget()
            for r,name in zip(items,names):
                listing.addItem(("Carpeta completa" if not r.sig else "Archivo")+"   ·   "+self.amount(r)+"   ·   "+name)
            box.addWidget(listing)
            buttons=self.line(box)
            self.button(buttons,"Cancelar",d.reject).setDefault(True)
            self.button(buttons,"Continuar",d.accept)
            if not d.exec():return False
        if purge:
            answer,ok=QInputDialog.getText(self,"Borrado irreversible",text+"\n\nNo podrás recuperarlos. Escribe ELIMINAR para continuar.")
            return ok and answer=="ELIMINAR"
        return self.confirm(text+"\n\n¿Mover a la papelera local? Seguirán ocupando espacio hasta el borrado definitivo.")

    def discard(self):
        if self.mode not in (0,1):return
        items=self.selected()
        folder=self.folder
        guard(folder)
        if self.review_items(items):
            sizes=self.sizes.copy()
            self.batch(items,lambda r:trash(r) if r.sig else trash_tree(r,folder,sizes[r.path]),label="A papelera")

    def restore(self,purge):
        if self.mode!=3:return
        items=self.selected()
        if not items:raise ValueError("Selecciona elementos de la papelera.")
        if purge and not self.review_items(items,True):return
        folder=self.folder
        sizes=self.sizes.copy()
        self.batch(items,lambda r:recover(r,folder,purge) if r.sig else recover_tree(r,folder,purge,sizes.get(r.path)),label="Borrado definitivo" if purge else "Restauración")

    def mkdir(self):
        guard(self.folder)
        name,ok=QInputDialog.getText(self,"Nueva carpeta","Nombre")
        if ok:
            (self.folder/valid(name)).mkdir()
            self.refresh()

    def rename(self):
        r,=self.files()
        name,ok=QInputDialog.getText(self,"Renombrar","Nombre",text=r.path.name)
        if ok:
            verify(r,self.folder)
            move_without_overwrite(r.path,self.folder/valid(name),r.sig)
            self.refresh()

    def zip(self):
        items=self.files()
        name,ok=QInputDialog.getText(self,"Comprimir","Nombre del ZIP",text="Archivos.zip")
        if ok:self.batch([items],lambda rows:compress(rows,self.folder,name if name.lower().endswith(".zip") else name+".zip"),label="Crear ZIP")

    def unzip(self):
        r,=self.files()
        self.batch([r],extract,label="Extraer ZIP")

    def organize(self):
        folder=self.folder
        items=self.selected()
        if not items and self.search.text():
            raise ValueError("Selecciona los archivos filtrados o limpia la búsqueda.")
        rows=items or [r for r,t in self.rows]
        self.task(lambda:smart_plan(folder,rows,self.rules,self.themes),self.preview)

    def archive(self):
        self.preview(archive_plan(self.files(),self.folder))

    def preview(self,plan):
        self.desc.setText("Vista previa de organización")
        if not plan:
            self.desc.setText("No hay archivos para organizar.")
            return
        dlg=QDialog(self)
        dlg.setWindowTitle("Revisar cambios")
        dlg.resize(760,490)
        layout=QVBoxLayout(dlg)
        self.label(layout,f"{len(plan)} movimientos · Se reemplazará el último lote de deshacer.")
        listing=QListWidget()
        for m in plan:
            item=QListWidgetItem(f"{m.source.name}    →    {m.destination.relative_to(self.folder)}")
            item.setCheckState(Qt.CheckState.Checked)
            listing.addItem(item)
        layout.addWidget(listing)
        self.button(layout,"Confirmar movimientos",dlg.accept,"primary")
        self.button(layout,"Cancelar",dlg.reject)
        if dlg.exec():
            chosen=[m for i,m in enumerate(plan) if listing.item(i).checkState()==Qt.CheckState.Checked]
            if chosen:self.batch(chosen,lambda m:move_without_overwrite(m.source,m.destination,m.signature),True,"Organizar o renombrar")
            else:self.desc.setText("No se seleccionaron movimientos.")
        else:self.desc.setText("Organización cancelada.")

    def revert(self):
        if not self.undo:raise ValueError("No hay un lote para deshacer en esta sesión.")
        if self.confirm(f"¿Restaurar {len(self.undo)} movimientos en {self.undo[0].source.parent}?"):
            rows=self.undo
            self.batch(rows,undo_move,label="Deshacer")


if __name__=="__main__":
    stage("Creando QApplication")
    app=QApplication(sys.argv)
    stage("Aplicando estilo")
    app.setStyle("Fusion")
    if "--probar-inicio" in sys.argv:
        import tempfile
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp).resolve()
            (root/"prueba.txt").write_text("Ordenix", encoding="utf-8")
            stage("Construyendo ventana")
            win=Window(root)
            stage("Mostrando ventana")
            win.show()
            def check():
                if win.jobs:
                    QTimer.singleShot(50,check)
                else:
                    app.exit(0 if win.isVisible() and win.grid.rowCount()==1 else 2)
            QTimer.singleShot(100,check)
            QTimer.singleShot(30000,lambda:app.exit(3))
            stage("Iniciando bucle de eventos")
            result=app.exec()
            stage("Ventana verificada, cerrando")
            win.close()
        sys.exit(result)
    initial=None
    if len(sys.argv)==3 and sys.argv[1]=="--folder":
        candidate=Path(sys.argv[2])
        if candidate.is_absolute() and candidate.is_dir() and BIN not in candidate.parts:
            initial=candidate.resolve()
    win=Window(initial,defer=True)
    if not win.intro_seen and not bienvenida.guide(win,True):sys.exit(0)
    win.add(win.initial_dir)
    win.show()
    sys.exit(app.exec())
