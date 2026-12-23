"""Asistente local determinista. El diálogo solo propone acciones de lectura."""
from dataclasses import dataclass
import re, time, unicodedata, os, subprocess, sys
from pathlib import Path
import ordenix as core


def clean(text):
    return ''.join(c for c in unicodedata.normalize("NFD", text.casefold()) if unicodedata.category(c)!='Mn')


def greeting(name,hour=None):
    h=time.localtime().tm_hour if hour is None else hour
    return ("Buenos días" if 5<=h<12 else "Buenas tardes" if 12<=h<19 else "Buenas noches") + (", "+name if name else "")


@dataclass(frozen=True,slots=True)
class Reply:
    text:str
    label:str=""
    view:int=0
    query:str=""


def summary(items,days):
    groups={}
    count=old=tmp=total=0
    largest=None
    for r in items:
        if not r.sig:continue
        count+=1
        n=r.sig[2]
        total+=n
        if n:groups[n]=groups.get(n,0)+1
        if largest is None or largest.sig[2]<n:largest=r
        if r.note=="Temporal o incompleto":tmp+=1
        elif core.age_days(r.sig[3])>=days:old+=1
    return dict(count=count,old=old,tmp=tmp,total=total,largest=largest,
                candidates=sum(v for v in groups.values() if v>1))


def suggest(s):
    if not s["count"]:return Reply("Aquí no veo archivos sueltos. Abre una subcarpeta para revisarla.","Explorar")
    if s["tmp"]:return Reply(f"Encontré {s['tmp']} temporales de al menos 7 días. Comprueba si todavía los necesitas.","Revisar limpieza",1)
    if s["candidates"]:return Reply(f"{s['candidates']} archivos coinciden en tamaño. Puedo comparar su contenido para buscar copias.","Comprobar duplicados",1)
    if s["old"]:return Reply(f"Hay {s['old']} archivos antiguos. Puedes revisarlos y archivarlos por año.","Ver antiguos",1)
    return Reply(f"Tus archivos ocupan {core.size(s['total'])}. No detecté temporales antiguos ni coincidencias de tamaño.","Explorar archivos")


def answer(text,items,profile,free,days):
    q=clean(text.strip()).strip('¿?¡! .')
    words=set(re.findall(r'\w+',q))
    s=profile
    if words & {'borra','elimina','borralos','borrar','eliminar','limpia','limpiar','basura','recomiendas','liberar','limpieza'}:
        tip=suggest(s)
        return Reply("No borré nada. "+tip.text,tip.label,tip.view)
    if 'duplic' in q or 'repetid' in q or 'copias' in words:
        return Reply(f"Hay {s['candidates']} archivos que comparten tamaño. Para confirmar duplicados, compararé su contenido.","Comparar ahora",1)
    if 'papelera' in q or 'recuper' in q or 'restaur' in q:
        return Reply("En la papelera de esta carpeta, selecciona los archivos y pulsa Restaurar. El nombre original debe estar libre.","Abrir papelera",3)
    if 'antigu' in q or 'viejo' in q or 'archivar' in q:
        return Reply(f"Hay {s['old']} archivos sin modificar desde hace {days} días o más, sin contar temporales antiguos. En Limpieza puedes archivarlos por año.","Revisar",1)
    if 'grande' in q or 'pesado' in q or 'pesa mas' in q or 'mas pesa' in q or 'mas ocupa' in q:
        r=s["largest"]
        return Reply(f"El mayor es {r.path.name} ({core.size(r.sig[2])}).","Mostrar archivo",0,r.path.name) if r else Reply("No veo archivos en esta carpeta.")
    if 'espacio' in q or 'disco' in q or 'almacen' in q or 'libre' in q:
        return Reply(f"Quedan {core.size(free)} en la unidad. Los archivos sueltos suman {core.size(s['total'])}.","Ver distribución",2)
    if 'organiz' in q or 'ordenar' in q or 'clasifica' in q:
        return Reply("En Mis archivos pulsa Organizar. Podrás revisar los destinos y quitar los cambios que no quieras antes de confirmar.","Ver archivos")
    if 'renombr' in q:return Reply("Selecciona varios archivos y abre Más → Renombrar en serie. Se conserva la extensión.","Explorar")
    if 'cuantos' in q and 'archivos' in q:return Reply(f"Hay {s['count']} archivos visibles en esta carpeta, sin contar subcarpetas.","Ver archivos")
    for word,filt in [('pdf','.pdf'),('fotos','tipo:imagenes'),('imagenes','tipo:imagenes'),('videos','tipo:videos'),('musica','tipo:audio'),('documentos','tipo:documentos')]:
        if word in words:
            count=sum(matches(r,filt) for r in items)
            return Reply(f"Encontré {count} coincidencias en esta carpeta.","Ver coincidencias",0,filt)
    if q.startswith(('busca ','buscar ','encuentra ','muestra ')):
        value=q.split(' ',1)[1]
        return Reply(f"Veo {sum(matches(r,value) for r in items)} coincidencias.","Ver resultados",0,value)
    if 'gracias' in words:return Reply("¡Con gusto! Si quieres, puedo mostrarte cuánto espacio queda.")
    if 'hola' in words or 'quien' in words:return Reply("¡Hola! Soy Ori, tu asistente local. Puedo ayudarte a buscar archivos y decidir qué revisar.")
    return Reply("Prueba «busca informe», «¿qué archivo pesa más?», «¿cuánto espacio queda?» o «¿cómo organizo mis archivos?».")


def matches(r,q):
    if not q:return True
    name=clean(r.path.name)
    if name==clean(q):return True
    for term in clean(q).split():
        if term.startswith("tipo:"):
            if term[5:]!=clean(core.category(r.path) if r.sig else "carpeta"):return False
        elif term.startswith("ext:"):
            if r.path.suffix.lower().lstrip('.')!=term[4:].lstrip('.'):return False
        elif m:=re.fullmatch(r'([<>])(\d+)(kb|mb|gb|d)',term):
            if not r.sig:return False
            op,n,u=m.groups()
            v=core.age_days(r.sig[3]) if u=='d' else r.sig[2]/1024**{'kb':1,'mb':2,'gb':3}[u]
            if not (v>int(n) if op=='>' else v<int(n)):return False
        elif term not in name:return False
    return True


def rename_plan(folder,rows,prefix):
    core.valid(prefix)
    plan=[]
    for i,r in enumerate(sorted(rows,key=lambda x:x.path.name.casefold()),1):
        core.verify(r,folder)
        target=folder/core.valid(f"{prefix} {i:03d}{r.path.suffix}")
        if target==r.path:continue
        if core.occupied(target):raise ValueError(f"Ya existe {target.name}. Cambia el prefijo.")
        plan.append(core.Move(r.path,target,r.sig))
    return plan


def topic(path):
    if path.suffix.lower() not in {'.pdf','.doc','.docx','.txt','.md','.csv','.xls','.xlsx','.pptx','.odt'}:return None
    text=clean(path.stem)
    if path.suffix.lower() in {'.txt','.md','.csv'}:
        with path.open('rb') as f:text+=' '+clean(f.read(4096).decode('utf8','ignore'))
    words=set(re.findall('[a-z]+',text))
    for name,keys in [('Facturas y recibos',{'factura','recibo','invoice','comprobante','facturas'}),
                      ('Estudios',{'tarea','universidad','examen','apuntes','semestre','asignatura','tesis'}),
                      ('Trabajo',{'contrato','curriculum','cotizacion','nomina'})]:
        if words & keys:return name
    return None


def speak(text):
    if sys.platform!='win32':raise RuntimeError("La voz requiere Windows.")
    # Solo el guion fijo se interpreta. El texto se pasa como dato y SAPI ignora XML.
    command="$ErrorActionPreference='Stop'; $v=New-Object -ComObject SAPI.SpVoice; [void]$v.Speak($env:ORDENIX_SAY,16)"
    exe=Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
    return subprocess.Popen([str(exe),"-NoProfile","-NonInteractive","-Command",command],
        env=dict(os.environ,ORDENIX_SAY=text[:450]),creationflags=subprocess.CREATE_NO_WINDOW,
        stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,stdin=subprocess.DEVNULL)
