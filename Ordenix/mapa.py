from PyQt6.QtWidgets import QWidget,QToolTip
from PyQt6.QtCore import Qt,QRectF,pyqtSignal
from PyQt6.QtGui import QPainter,QColor
from ordenix import size

COLORS=['#245aca','#087f80','#6946c6','#a24168','#126293','#84512c','#335993','#416a50','#76548a','#475b77','#477185','#584c93']

def divide(pairs,x,y,w,h):
    if not pairs:return []
    if len(pairs)==1:return [(pairs[0],x,y,w,h)]
    total=sum(r.amount for r in pairs)
    a=0
    for i,r in enumerate(pairs[:-1],1):
        a+=r.amount
        if a>=total/2:break
    f=a/total
    if w>=h:
        return divide(pairs[:i],x,y,w*f,h)+divide(pairs[i:],x+w*f,y,w*(1-f),h)
    return divide(pairs[:i],x,y,w,h*f)+divide(pairs[i:],x,y+h*f,w,h*(1-f))


class Map(QWidget):
    chosen=pyqtSignal(object)
    def __init__(self):
        super().__init__()
        self.rows=[]
        self.cells=[]
        self.hover=None
        self.setMinimumHeight(160)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
    def set_rows(self,rows):
        self.rows=[r for r in rows if r.amount>0][:12]
        self.hover=None
        self.update()
    def paintEvent(self,e):
        p=QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.cells=[]
        if not self.rows:
            p.setPen(QColor("#7289a9"))
            p.drawText(self.rect(),Qt.AlignmentFlag.AlignCenter,"Sin carpetas con tamaño disponible")
        total=sum(r.amount for r in self.rows)
        for i,(r,x,y,w,h) in enumerate(divide(self.rows,0,0,self.width(),self.height())):
            box=QRectF(x+2,y+2,w-4,h-4)
            if min(box.width(),box.height())<2:continue
            self.cells.append((r,box))
            p.setPen(Qt.PenStyle.NoPen)
            color=QColor(COLORS[i])
            p.setBrush(color.lighter(118) if r==self.hover else color)
            p.drawRoundedRect(box,9,9)
            if w<47 or h<30:continue
            p.save()
            p.setClipRect(box)
            p.setPen(QColor("white"))
            f=p.font()
            f.setBold(True)
            f.setPixelSize(17 if w>170 and h>80 else 13)
            p.setFont(f)
            name=p.fontMetrics().elidedText(r.name,Qt.TextElideMode.ElideRight,int(w-22))
            p.drawText(int(x+11),int(y+23),name)
            if h>54:
                f.setBold(False)
                f.setPixelSize(12)
                p.setFont(f)
                p.drawText(int(x+11),int(y+43),size(r.amount))
            if h>88 and w>108:p.drawText(int(x+11),int(y+h-14),f"{r.amount/total:.1%}")
            p.restore()
        p.end()
    def at(self,e):
        pos=e.position() if hasattr(e,"position") else e.localPos()
        return next((r for r,b in self.cells if b.contains(pos)),None)
    def mouseMoveEvent(self,e):
        self.hover=self.at(e)
        if self.hover:QToolTip.showText(self.mapToGlobal(e.position().toPoint() if hasattr(e,"position") else e.pos()),self.hover.name+" · "+size(self.hover.amount),self)
        self.update()
    def leaveEvent(self,e):
        self.hover=None
        self.update()
    def mousePressEvent(self,e):
        r=self.at(e)
        if r:self.chosen.emit(r)
