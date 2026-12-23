"""Bienvenida y guía integrada de Ordenix."""
from PyQt6.QtWidgets import *
from PyQt6.QtCore import Qt
from visual import symbol

def guide(w,first=False):
    d=QDialog(w)
    d.setWindowTitle("Bienvenida a Ordenix" if first else "Guía de Ordenix")
    d.setMinimumWidth(510)
    d.resize(590,520)
    layout=QVBoxLayout(d)
    layout.setContentsMargins(24,22,24,22)
    layout.setSpacing(14)
    hero=QFrame()
    hero.setObjectName("intro")
    hero.setStyleSheet("QFrame#intro{background:#172e56;border-radius:16px} QFrame#intro QLabel{color:#ffffff}")
    row=QHBoxLayout(hero)
    row.setContentsMargins(20,20,20,20)
    mark=w.label(row,"")
    mark.setPixmap(symbol(5).scaled(56,56,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
    column=QVBoxLayout()
    row.addLayout(column,1)
    w.label(column,"Te damos la bienvenida" if first else "Ordenix 1.4.0","heading")
    w.label(column,"Encuentra qué ocupa espacio y decide qué conservar.")
    layout.addWidget(hero)
    tabs=QTabWidget()
    tabs.setStyleSheet("QTabWidget::pane{border:0} QTabBar::tab{min-width:80px;padding:9px 14px}")
    layout.addWidget(tabs,1)
    preferences=QWidget()
    settings=QVBoxLayout(preferences)
    w.label(settings,"¿Cómo quieres que te llame Ori?","subtitle")
    nick=QLineEdit(w.nick)
    nick.setMaxLength(24)
    settings.addWidget(nick)
    eco=QCheckBox("Modo ligero · menos miniaturas y filas por página")
    eco.setChecked(w.eco)
    settings.addWidget(eco)
    dark=QCheckBox("Usar tema oscuro")
    dark.setChecked(w.dark)
    settings.addWidget(dark)
    auto=QCheckBox("Analizar la unidad principal al abrir Ordenix")
    auto.setChecked(w.autoscan)
    settings.addWidget(auto)
    w.label(settings,"El análisis inicial consulta nombres y tamaños. No mueve ni borra archivos.","hint").setWordWrap(True)
    settings.addStretch()
    tabs.addTab(preferences,"Inicio")
    for title,items in [
        ("Guía rápida",[
            ("Mi equipo","Elige una unidad y pulsa Analizar. Cada bloque del mapa es una carpeta. Selecciónala para abrirla o ver qué contiene."),
            ("Liberar","Revisa temporales, juegos y aplicaciones. Los cambios se confirman por separado. Usa Ctrl + K para indexar una carpeta."),
            ("Habla con Ori","Prueba «Necesito 20 GB libres» y después «¿Qué carpeta pesa más?». La voz y Ollama son opcionales.")]),
        ("Privacidad",[
            ("Datos locales","Preferencias, actividad, inventario e índice se guardan en .ordenix dentro de tu perfil. Desinstalar conserva esos datos."),
            ("Tus archivos","Ordenix crea una papelera en cada carpeta donde la uses. El borrado definitivo se confirma por escrito y no se puede deshacer."),
            ("Servicios opcionales","El chat básico usa reglas locales. Solo las consultas con IA: se pasan a Ollama si lo configuras. El modelo y su consumo dependen de tu equipo.")])]:
        page=QWidget()
        box=QVBoxLayout(page)
        for name,detail in items:
            w.label(box,name,"subtitle")
            w.label(box,detail,"hint").setWordWrap(True)
        box.addStretch()
        tabs.addTab(page,title)
    footer=w.line(layout)
    w.label(footer,"Ordenix 1.4.0   ·   Windows x64","hint")
    footer.addStretch()
    w.button(footer,"Empezar" if first else "Guardar y cerrar",d.accept,"primary")
    if not d.exec():return False
    w.nick=nick.text().strip()
    w.eco=eco.isChecked()
    w.dark=dark.isChecked()
    w.autoscan=auto.isChecked()
    w.intro_seen=True
    w.apply_theme()
    w.call(w.save)
    return True
