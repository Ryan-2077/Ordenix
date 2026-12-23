from PyQt6.QtWidgets import *
from PyQt6.QtCore import Qt,QSize,QRectF,QPointF
from PyQt6.QtGui import *
from ordenix import size,category,signature
from collections import Counter
import os,zipfile,platform
from xml.etree import ElementTree

COLORS=['#3975f6','#17b8a6','#936bef','#f6ac4e','#e46787','#54b6e5','#82bd6a','#8192b1']
EXTRA="""
QListWidget,QTextEdit,QFrame#card,QFrame#preview {background:#ffffff;border:1px solid #dee5f0;border-radius:12px}
QListWidget::item {padding:4px;border-radius:8px}
QListWidget::item:selected {background:#deebff;color:#1648ac}
QLabel#metric {font-size:21px;font-weight:700}
QLabel#subtitle {font-size:15px;font-weight:600}
QLabel#accent {color:#295eda;font-weight:600}
QToolTip {background:#ffffff;color:#25334b;padding:5px}
QFrame#preview QTextEdit {border:none}
QLineEdit:focus {border:1px solid #3974ea}
QScrollArea {border:none;background:transparent}
QScrollBar:vertical {width:10px;background:transparent}
QScrollBar::handle:vertical {background:#95aac8;border-radius:4px;min-height:18px}
"""
def theme(base,dark):
    css=base+EXTRA
    if dark:
        for a,b in {'#25334b':'#e6edf9','#172b49':'#f3f7ff','#5b708a':'#adbfdb','#506580':'#bccce4','#f7f9fc':'#101928','#ffffff':'#1c293e','#dee5f0':'#30425e','#dae2ee':'#354866','#edf2fa':'#263752','#eef2f7':'#2a3a54','#e8eef7':'#22304b','#dce8ff':'#374e77','#174fc4':'#cfe4ff','#e9effc':'#314365','#ae2939':'#ff8f9c','background:white':'background:#1c293e','#e3ebf8':'#324666'}.items():
            css=css.replace(a,b)
        css+="QLabel#accent {color:#82b9ff} QTabBar {color:#e6edf9} QMenu {color:#edf5ff} QMenu::item:selected {background:#385074} QInputDialog,QMessageBox {background:#101928}"
    return css

def symbol(index):
    px=QPixmap(64,64)
    px.fill(Qt.GlobalColor.transparent)
    p=QPainter(px)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(QPen(QColor("#cee3ff"),4,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap,Qt.PenJoinStyle.RoundJoin))
    def poly(points):
        p.drawPolyline(QPolygon([QPointF(x,y).toPoint() for x,y in points]))
    if index==5:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#3975f6"))
        p.drawRoundedRect(0,0,64,64,17,17)
        p.setBrush(QColor("#99f4e8"))
        p.drawRoundedRect(11,14,21,18,5,5)
        p.drawRoundedRect(11,21,42,29,6,6)
        p.setBrush(QColor("#2148be"))
        p.drawEllipse(25,27,16,16)
        p.setBrush(QColor("white"))
        p.drawEllipse(30,32,6,6)
    elif index==4:
        poly([(5,29),(32,6),(59,29),(53,29),(53,56),(39,56),(39,37),(25,37),(25,56),(11,56),(11,29),(5,29)])
    elif index==0:
        poly([(6,52),(6,11),(25,11),(32,19),(57,19),(57,52),(6,52),(6,25),(57,25)])
    elif index==1:
        poly([(26,8),(32,26),(50,32),(32,38),(26,56),(20,38),(3,32),(20,26),(26,8)])
        p.drawLine(49,6,49,20)
        p.drawLine(42,13,56,13)
    elif index==2:
        p.drawPie(7,7,50,50,90*16,270*16)
        p.drawPie(12,2,50,50,0,90*16)
    else:
        poly([(13,17),(17,56),(47,56),(51,17)])
        p.drawLine(7,16,57,16)
        p.drawLine(24,7,40,7)
        for x in (26,38):p.drawLine(x,26,x,46)
    p.end()
    return px

def thumbnail(r,width):
    if not r.sig or r.path.suffix.lower() not in {'.png','.jpg','.jpeg','.bmp','.webp','.gif'}:return None
    try:
        if signature(r.path)!=r.sig:return None
        rd=QImageReader(str(r.path))
        sz=rd.size()
        if not sz.isValid() or sz.width()*sz.height()>12000000:return None
        rd.setAutoTransform(True)
        rd.setScaledSize(sz.scaled(width,width,Qt.AspectRatioMode.KeepAspectRatio))
        img=rd.read()
        if not img.isNull():return QPixmap.fromImage(img)
    except OSError:pass
    return None

def excerpt(r):
    p=r.path
    if not r.sig or signature(p)!=r.sig:return ""
    if p.suffix.lower()=='.docx' and r.sig[2]<16000000:
        with zipfile.ZipFile(p) as z:
            if z.getinfo("word/document.xml").file_size>1500000:return ""
            data=z.read("word/document.xml")
            if b'<!DOCTYPE' in data:return ""
            root=ElementTree.fromstring(data)
            return '\n'.join(''.join(t.text or '' for t in par.iter() if t.tag.endswith('}t')) for par in root.iter() if par.tag.endswith('}p'))[:6000]
    if p.suffix.lower() in {'.txt','.md','.csv','.log','.json','.py','.html','.css','.js','.xml','.sql','.ini','.yaml','.yml','.ts'}:
        with p.open('rb') as f:return f.read(6000).decode('utf-8-sig','replace')
    return ""

class Ring(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumSize(155,155)
        self.parts=[]
        self.dark=False
    def paintEvent(self,e):
        p=QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        s=min(self.width(),self.height())-32
        rect=QRectF((self.width()-s)/2,(self.height()-s)/2,s,s)
        total=sum(self.parts)
        start=90*16
        p.setPen(QPen(QColor('#425678' if self.dark else '#e7eef9'),17))
        p.drawEllipse(rect)
        for i,n in enumerate(self.parts):
            span=round(n/max(1,total)*5760)
            p.setPen(QPen(QColor(COLORS[i%8]),17,Qt.PenStyle.SolidLine,Qt.PenCapStyle.FlatCap))
            p.drawArc(rect,start,-max(0,span-36))
            start-=span
        p.setPen(QColor('#ecf4ff' if self.dark else '#152947'))
        f=p.font()
        f.setBold(True)
        f.setPixelSize(16)
        p.setFont(f)
        p.drawText(rect,Qt.AlignmentFlag.AlignCenter,size(total))
        p.end()

class Dashboard(QWidget):
    def __init__(self,w):
        super().__init__()
        self.w=w
        layout=QVBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        layout.setSpacing(14)
        def card(row):
            c=QFrame()
            c.setObjectName('card')
            row.addWidget(c,1)
            v=QVBoxLayout(c)
            v.setContentsMargins(18,15,18,15)
            return v
        row=w.line(layout)
        self.stats=[]
        for title in ('Espacio libre','Archivos en la carpeta','Papelera local'):
            v=card(row)
            w.label(v,title,'hint')
            self.stats.append((w.label(v,'','metric'),w.label(v,'','hint')))
        split=w.line(layout)
        layout.setStretch(1,1)
        c=card(split)
        w.label(c,'Distribución de archivos','subtitle')
        line=w.line(c)
        c.setStretch(1,1)
        self.ring=Ring()
        line.addWidget(self.ring,1)
        self.legend=QVBoxLayout()
        line.addLayout(self.legend)
        self.quick=card(split)
        header=w.line(self.quick)
        self.dot=w.label(header,"✦  Ori","subtitle")
        header.addStretch()
        w.label(header,"Asistente local","hint")
        tips=w.line(self.quick)
        for title,question in [("Espacio","¿Cuánto espacio queda?"),("Más grande","¿Qué archivo pesa más?"),("Ayuda","Ayuda")]:
            def ask(q=question):
                self.ask.setText(q)
                w.chat()
            b=w.button(tips,title,ask)
            b.setStyleSheet("padding:4px 6px;font-size:12px")
        self.question=w.label(self.quick,"","hint")
        self.question.setWordWrap(True)
        self.question.setMaximumHeight(40)
        self.message=QTextEdit()
        self.message.setReadOnly(True)
        self.message.setMinimumHeight(65)
        self.message.setStyleSheet("border:0;background:transparent;font-size:14px")
        self.quick.addWidget(self.message,1)
        self.act=w.button(self.quick,"Ver sugerencia",w.follow_reply,"primary")
        self.act.hide()
        entry=w.line(self.quick)
        self.ask=QLineEdit()
        self.ask.setMaxLength(120)
        self.ask.setPlaceholderText("¿Qué archivo pesa más?")
        entry.addWidget(self.ask,1)
        self.ask.returnPressed.connect(lambda:w.call(w.chat))
        w.button(entry,"Enviar",w.chat)
        self.machine=w.label(layout,"","hint")
        self.machine.setWordWrap(True)
    def update_data(self,rows,disk,trash):
        files=[r for r,t in rows if r.sig]
        totals=Counter()
        for r in files:totals[category(r.path)]+=r.sig[2]
        values=[(size(disk.free),f'{100*disk.used/max(1,disk.total):.0f}% utilizado de {size(disk.total)}'),(str(len(files)),f'{len(rows)-len(files)} subcarpetas directas'),(str(len(trash)), ('Elementos recuperables (incluye carpetas)' if any(not r.sig for r in trash) else size(sum(r.sig[2] for r in trash))+' recuperables'))]
        for (a,b),(value,info) in zip(self.stats,values):
            a.setText(value)
            b.setText(info)
        self.machine.setText(f'{platform.system()} {platform.release()}   ·   {os.cpu_count() or "?"} procesadores lógicos   ·   Análisis local sin enviar archivos')
        self.w.clear(self.legend)
        parts=totals.most_common()
        if len(parts)>5:parts=parts[:4]+[('Resto',sum(v for k,v in parts[4:]))]
        self.ring.parts=[v for k,v in parts]
        self.ring.update()
        for i,(k,v) in enumerate(parts):
            label=QLabel(f'<span style="color:{COLORS[i]}">●</span>  {k}  {v/max(1,sum(totals.values())):.0%}')
            self.legend.addWidget(label)

def pdf_preview(path):
    from PyQt6.QtPdf import QPdfDocument
    doc=QPdfDocument(None)
    try:
        doc.load(str(path))
        if doc.pageCount()<1:return None
        page=doc.pagePointSize(0).toSize()
        if page.isEmpty():return None
        return QPixmap.fromImage(doc.render(0,page.scaled(217,270,Qt.AspectRatioMode.KeepAspectRatio)))
    finally:
        doc.close()

def fingerprint(item):
    """Pequeña muestra de color y contraste. Ninguna imagen se guarda."""
    if not item.sig or item.path.suffix.lower() not in {'.jpg','.jpeg','.png','.webp','.bmp'}:return None
    if signature(item.path)!=item.sig:return None
    reader=QImageReader(str(item.path))
    sz=reader.size()
    if sz.isEmpty() or sz.width()*sz.height()>12000000:return None
    reader.setAutoTransform(True)
    reader.setScaledSize(QSize(9,8))
    img=reader.read()
    if img.isNull():return None
    img=img.scaled(9,8)
    bits=0
    colors=bytearray()
    for y in range(8):
        for x in range(8):
            c=img.pixelColor(x,y)
            colors.extend((c.red(),c.green(),c.blue()))
            bits=(bits<<1)|int(c.lightness()>img.pixelColor(x+1,y).lightness())
    return bits,colors


def similar_images(rows,stop):
    groups=[]
    found=[]
    count=0
    for r in rows:
        if stop.is_set() or count>=500:break
        try:fp=fingerprint(r)
        except (ValueError,OSError):continue
        if fp is None:continue
        count+=1
        bits,colors=fp
        for other,old,sample in groups:
            if (bits^old).bit_count()<=6 and sum(abs(x-y) for x,y in zip(colors,sample))<len(colors)*14:
                found.append((other,r))
                break
        else:groups.append((r,bits,colors))
    return found,count
