"""Inventario local de solo lectura. Tamaños lógicos, sin abrir archivos de usuario."""
from pathlib import Path
import os, sys, time, heapq, stat, re, json, shutil, threading
from dataclasses import dataclass, field
from ordenix import linked, size, BIN
from guia import clean

@dataclass(frozen=True,slots=True)
class Entry:
    name:str
    amount:int
    note:str
    path:Path|None=None
    game:bool=False

@dataclass
class Snapshot:
    root:Path
    folders:list=field(default_factory=list)
    files:list=field(default_factory=list)
    apps:list=field(default_factory=list)
    count:int=0
    missed:int=0
    stopped:bool=False
    complete:bool=False
    total:int=0
    direct:int=0

def drives():
    if sys.platform!="win32":return [Path.home()]
    import ctypes
    api=ctypes.windll.kernel32
    bits=api.GetLogicalDrives()
    main=os.environ.get("SystemDrive","C:").upper()
    roots=[Path(f"{chr(i+65)}:/") for i in range(26) if bits & 1<<i and api.GetDriveTypeW(chr(i+65)+":\\")in (2,3)]
    return sorted(roots,key=lambda p:p.drive.upper()!=main) or [Path(main+"/")]

def scan(root,stop=None,notify=None,light=False,apps=()):
    root=Path(root).resolve(strict=True)
    if not root.is_dir():raise NotADirectoryError(str(root))
    stop=stop or threading.Event()
    snap=Snapshot(root,apps=list(apps))
    largest=[]
    folders=[]
    device=root.stat().st_dev
    last=time.monotonic()
    def report(now):
        nonlocal last
        if not notify:return
        last=now
        from dataclasses import replace
        notify(replace(snap,folders=sorted(folders,key=lambda x:-x.amount)[:150],
            files=[Entry(Path(n).name,v,"Archivo",Path(n)) for v,n in sorted(largest,reverse=True)]))
    def walk(path,depth):
        nonlocal last
        total=0
        if depth>120:
            snap.missed+=1
            return 0
        try:
            with os.scandir(path) as it:
                for ent in it:
                    if stop.is_set():break
                    try:
                        info=ent.stat(follow_symlinks=False)
                        if linked(info) or (info.st_dev and info.st_dev!=device):
                            snap.missed+=1
                            continue
                        if stat.S_ISDIR(info.st_mode):
                            if ent.name.casefold() in {"$recycle.bin","system volume information"}:
                                snap.missed+=1
                                continue
                            before=snap.missed
                            sub=walk(ent.path,depth+1)
                            total+=sub
                            if not depth:
                                folders.append(Entry(ent.name,sub,"Parcial" if snap.missed!=before or stop.is_set() else "Carpeta",Path(ent.path)))
                                if len(folders)>300:
                                    folders[:]=heapq.nlargest(150,folders,key=lambda r:r.amount)
                        elif stat.S_ISREG(info.st_mode):
                            amount=info.st_size
                            total+=amount
                            snap.count+=1
                            snap.total+=amount
                            if depth==0:snap.direct+=amount
                            if amount and BIN not in ent.path and not getattr(info,'st_file_attributes',0)&6:
                                pair=(amount,ent.path)
                                if len(largest)<60:heapq.heappush(largest,pair)
                                elif pair>largest[0]:heapq.heapreplace(largest,pair)
                            if light and snap.count%500==0:stop.wait(.012)
                        if time.monotonic()-last>.8:report(time.monotonic())
                    except (OSError,ValueError):snap.missed+=1
        except OSError:snap.missed+=1
        return total
    walk(str(root),0)
    snap.stopped=stop.is_set()
    snap.complete=not snap.stopped
    snap.folders=sorted(folders,key=lambda x:-x.amount)[:150]
    snap.files=[Entry(Path(n).name,v,"Archivo",Path(n)) for v,n in sorted(largest,reverse=True)]
    return snap

def local_path(raw):
    if not isinstance(raw,str) or not raw.strip():return None
    p=Path(raw.strip().strip('"'))
    if not p.is_absolute() or '..' in p.parts or str(p).startswith(('\\\\','//')):return None
    if os.name=='nt' and (len(p.drive)!=2 or p.drive[1]!=':'):return None
    return p

def installed_entry(key,get):
    name=str(get("DisplayName") or "").strip()
    if not name or get("SystemComponent")==1 or get("ParentKeyName"):return None
    raw=get("EstimatedSize")
    n=raw*1024 if type(raw)==int and 0<raw<2**34 else 0
    loc=local_path(get("InstallLocation"))
    source=str(get("Publisher") or "Windows")[:80]
    game=key.casefold().startswith("steam app ") or any(t in str(loc).lower().replace('\\','/')+'/' for t in ('/steamapps/common/','/epic games/','/gog games/','/xboxgames/'))
    return Entry(name[:180],n,source,loc,game)

def manifest(p):
    if p.stat().st_size>2_000_000:return
    text=p.read_text(encoding="utf8",errors="replace")
    if p.suffix.lower()=='.item':
        data=json.loads(text)
        if not isinstance(data,dict) or data.get("bIsIncompleteInstall"):return
        name=data.get('DisplayName')
        loc=local_path(data.get("InstallLocation"))
        n=data.get('InstallSize',0)
        channel="Epic"
    else:
        fields=dict(re.findall(r'"(name|SizeOnDisk|installdir)"\s+"([^"]*)"',text))
        name=fields.get('name')
        d=fields.get('installdir','')
        if not d or d in {'.','..'} or any(c in d for c in '/\\:'):return
        loc=p.parent/'common'/d
        n=int(fields.get('SizeOnDisk',0))
        channel="Steam"
    if isinstance(name,str) and name and loc and loc.is_dir():
        return Entry(name[:180],n if type(n)==int and n>0 else 0,channel,loc,True)

def installed(stop):
    if os.name!='nt':return []
    import winreg as reg
    entries={}
    def add(r):
        if not r:return
        key=clean(r.name)
        old=entries.get(key)
        if old is None or (r.game,r.amount>0,r.note in ('Steam','Epic'),r.amount)>(old.game,old.amount>0,old.note in ('Steam','Epic'),old.amount):
            entries[key]=r
    for hive in (reg.HKEY_CURRENT_USER,reg.HKEY_LOCAL_MACHINE):
        for bits in (reg.KEY_WOW64_32KEY,reg.KEY_WOW64_64KEY):
            try:
                with reg.OpenKey(hive,r'SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall',0,reg.KEY_READ|bits) as root:
                    for i in range(reg.QueryInfoKey(root)[0]):
                        if stop.is_set():return []
                        try:
                            key=reg.EnumKey(root,i)
                            with reg.OpenKey(root,key,0,reg.KEY_READ|bits) as sub:
                                def get(field):
                                    try:return reg.QueryValueEx(sub,field)[0]
                                    except OSError:return None
                                add(installed_entry(key,get))
                        except OSError:continue
            except OSError:continue
    libs=set()
    try:
        with reg.OpenKey(reg.HKEY_CURRENT_USER,r'Software\Valve\Steam') as k:
            steam=local_path(reg.QueryValueEx(k,"SteamPath")[0])
            if steam:
                libs.add(steam)
                vdf=steam/'steamapps'/'libraryfolders.vdf'
                if vdf.stat().st_size<1000000:
                    for raw in re.findall(r'"path"\s+"([^"]+)"',vdf.read_text(encoding='utf8',errors='ignore')):
                        lib=local_path(raw)
                        if lib and lib.drive.lower() in [p.drive.lower() for p in drives()]:libs.add(lib)
    except OSError:pass
    locations=[(lib/'steamapps','appmanifest_*.acf') for lib in libs]
    locations.append((Path(os.environ.get('ProgramData',r'C:\ProgramData'))/'Epic/EpicGamesLauncher/Data/Manifests','*.item'))
    for directory,pattern in locations:
        try:
            for p in directory.glob(pattern):
                if stop.is_set():return []
                try:add(manifest(p))
                except (OSError,ValueError,TypeError):pass
        except OSError:pass
    return sorted(entries.values(),key=lambda r:-r.amount)

@dataclass(frozen=True)
class Prompt:
    text:str
    button:str=''
    action:str=''
    entry:Entry|None=None

class Ori:
    def __init__(self):
        self.topic='folders'
        self.focus=None
        self.goal=0
        self.previous=None
        self.turn=0
    def respond(self,text,snap,free):
        q=clean(text).strip(" ¿?¡!.,")
        self.turn+=1
        if q in ('si','dale','ok','hazlo','vamos','abrir','ver','muestrame') and self.previous:
            return self.previous
        def say(*args):
            self.previous=Prompt(*args)
            return self.previous
        if any(t in q for t in ("compara","diferencia","entre los dos","entre ambos","suman")):
            items={"apps":snap.apps,"games":[r for r in snap.apps if r.game],"files":snap.files,"folders":snap.folders}
            group="games" if "juego" in q else "apps" if "programa" in q else "folders" if "carpeta" in q else "files" if "archivo" in q else self.topic
            rows=items.get(group,[])
            if len(rows)<2 or not rows[1].amount:return say("Necesito dos tamaños conocidos. Prueba cuando termine el análisis.")
            a,b=rows[:2]
            self.topic=group
            self.focus=a
            return say(f"{a.name} y {b.name} suman {size(a.amount+b.amount)}. La diferencia es {size(abs(a.amount-b.amount))}.","Comparar en la lista",group,a)
        if self.focus and any(t in q for t in ("alcanzaria","me bastaria","seria suficiente","si lo quito","si lo muevo","si la muevo")):
            if not self.goal:return say("Dime primero cuánto espacio quieres tener libre.")
            if not self.focus.amount:return say("Falta el tamaño de ese elemento.")
            left=self.goal-free-self.focus.amount
            note="Alcanzarías tu meta." if left<=0 else "Todavía faltarían "+size(left)+"."
            return say(f"Si recuperases {size(self.focus.amount)} en esta unidad, tendrías {size(free+self.focus.amount)} libres. {note} Es una simulación y no se ha modificado nada.")
        if 'indice' in q or 'buscar rapido' in q:return say("Puedes crear un catálogo local de nombres y luego buscar con Ctrl+K. Vuelve a indexar si cambia la carpeta.","Abrir índice","index")
        if any(t in q for t in ("residuo","sobras","restos")):return say("Comparo las instalaciones con el inventario anterior. Una carpeta restante podría contener partidas o preferencias.","Revisar posibles restos","residue")
        if "usb" in q or "pendrive" in q:return say("Conecta la unidad, pulsa Detectar y elígela en el selector. Puedes analizarla o explorar sus carpetas. Detén el análisis antes de desconectarla.")
        if "mapa" in q:return say("El área de cada bloque representa su tamaño entre las carpetas visibles. Elige un bloque y pulsa Analizar carpeta.","Abrir mapa","map")
        if q in ('no','cancelar' ,'mejor no','olvidalo'):
            self.focus=None
            self.goal=0
            return say("De acuerdo. No cambié nada. ¿Miramos las carpetas o los juegos?")
        if 'gracias' in q:return say("¡De nada! Si liberaste espacio, pulsa Actualizar para comprobar cuánto queda.")
        if q in ('hola','hey','buenas','quien eres','como estas'):
            return say("¡Hola! Soy Ori. Puedo ordenar lo que más pesa o ayudarte a hacer sitio. ¿Cuántos GB necesitas libres?")
        if 'papelera' in q:return say("La papelera de Ordenix pertenece a cada carpeta. La de Windows se revisa por separado. Antes de vaciarla, comprueba si necesitas recuperar algo.","Ver almacenamiento de Windows","windows")
        if 'temporal' in q or 'cache' in q:return say("Windows puede revisar temporales. Comprueba la selección y deja Descargas sin marcar si ahí guardas archivos importantes.","Revisar en Windows","windows")
        if 'duplic' in q or 'repetid' in q:return say("Puedo comparar el contenido en tu carpeta de trabajo. Conservarás el control sobre cada copia.","Buscar duplicados","cleanup")
        if any(k in q for k in ('que haces','como funcionas','ayuda','que sabes','que puedes')):
            return say("Puedo buscar una instalación por nombre, comparar carpetas y calcular cuánto te falta. Pregúntame «¿qué juego pesa más?» y luego «¿y el segundo?».")
        if self.focus and any(k in q for k in ("que es","para que sirve","por que pesa","explica")):
            r=self.focus
            key=clean(r.name)
            reason={"windows":"Contiene el sistema operativo. Para revisar restos de actualizaciones usa Almacenamiento de Windows.",
             "program files":"Contiene programas y sus componentes. Desinstala desde Windows.",
             "program files (x86)":"Contiene principalmente aplicaciones de 32 bits. Usa el desinstalador.",
             "users":"Agrupa los perfiles de usuario. Revisa por separado Descargas, Vídeos y Documentos.",
             "appdata":"Puede contener partidas, preferencias y datos de trabajo. Revisa cada aplicación antes de tocarla.",
             "programdata":"Contiene datos compartidos entre aplicaciones y usuarios.",
             "steamapps":"Incluye instalaciones y datos de Steam. Gestiona los juegos desde Steam.",
             "downloads":"Reúne descargas. Revisa instaladores y copias sin perder los originales."}
            return say(reason.get(key,f"{r.name} figura en {r.path or r.note}. El tamaño por sí solo no indica si lo necesitas."),"Ver elemento",self.topic,r)
        if 'desinstal' in q:
            return say("Abre Aplicaciones instaladas y busca "+(self.focus.name if self.topic in ('games','apps') and self.focus else "el programa")+" por nombre. Guarda tus partidas o proyectos antes de desinstalar.","Abrir desinstalador","appswin")
        if 'como' in q and ('organizo' in q or 'ordeno' in q):
            return say("En Mis archivos, pulsa Organizar. Revisa la propuesta y desmarca lo que quieras conservar donde está.","Ir a mis archivos","browse")
        if any(t in q for t in ("puedo borr","es seguro","lo borro","la borro","elimino","borrala","borralo","eliminal")):
            if self.topic in ('games','apps') and self.focus:
                return say("Si ya no usas "+self.focus.name+", conserva tus datos y usa el desinstalador. No borres su carpeta de instalación.","Aplicaciones instaladas","appswin")
            return say("No puedo determinar si "+(self.focus.name if self.focus else "ese elemento")+" es prescindible por su tamaño. No he borrado nada. Revisa primero las opciones de almacenamiento de Windows.","Revisar opciones","windows")
        m=re.search(r'(\d+(?:[.,]\d+)?)\s*(gb|gib|mb|tb|gigas?)\b',q)
        if m:
            self.goal=int(float(m[1].replace(',','.'))*1024**({'mb':2,'tb':4}.get(m[2],3)))
            if 'liberar' in q or 'recuperar' in q:self.goal+=free
        if m or 'falta' in q or 'alcanza' in q or 'objetivo' in q:
            if not self.goal:return say("Dime una meta, por ejemplo «necesito 30 GB libres».")
            remaining=max(0,self.goal-free)
            if not remaining:return say(f"Ya tienes {size(free)} libres. Alcanzas tu meta de {size(self.goal)}.")
            eligible=[f for f in snap.files if f.path and Path.home() in f.path.parents and not any(k.casefold() in {"appdata","steamapps","windowsapps"} for k in f.path.parts) and f.path.suffix.lower() in {".mp4",".mkv",".mov",".iso",".zip",".rar",".7z",".avi",".webm"}]
            total=0
            for i,r in enumerate(eligible,1):
                total+=r.amount
                if total>=remaining:
                    return say(f"Te faltan {size(remaining)}. Los {i} archivos personales más grandes que encontré entre vídeos e imágenes de disco o comprimidos suman {size(total)}. Revisa si puedes trasladarlos a otra unidad.","Ver archivos grandes","files")
            return say(f"Faltan {size(remaining)} para tener {size(self.goal)} libres. Revisa los archivos grandes antes de decidir si moverlos a otra unidad.","Ver archivos grandes","files")
        if 'libre' in q or 'queda' in q:return say(f"Quedan {size(free)} en {snap.root.anchor or snap.root}. ¿Cuánto necesitas para tu próximo proyecto?")
        if any(t in q for t in ('liberar','limpiar','limpieza','sin espacio','lleno','recuperar espacio')):
            return say("Empezaría revisando temporales y archivos grandes. Dime «necesito 20 GB libres» y calculo la diferencia.","Revisar espacio","clean")
        previous=self.topic
        if any(t in q for t in ('juego','steam','epic','videojuego')):self.topic='games'
        elif any(t in q for t in ('programa','aplicacion','apps','software')):self.topic='apps'
        elif 'carpeta' in q or 'directorio' in q:self.topic='folders'
        elif 'archivo' in q or 'fichero' in q:self.topic='files'
        elif 'donde' in q and self.focus:
            return say(str(self.focus.path or "Windows no informó de la ruta."),"Mostrar en la lista",self.topic,self.focus)
        elif not any(t in q for t in ('grande','pesad','pesa','ocupa','primer','segund','tercer','siguiente','otra','otro','ese','esa','busca')):
            return say("Puedo ayudarte con el disco. Prueba «¿Qué juego pesa más?», «¿Y el segundo?» o «Necesito 15 GB libres».")
        topic=self.topic
        rows={'games':[r for r in snap.apps if r.game],'apps':snap.apps,'folders':snap.folders,'files':snap.files}[topic]
        if previous!=topic:self.focus=None
        if 'busca ' in q:
            term=q.split('busca ',1)[1]
            rows=[r for r in snap.apps+snap.files+snap.folders if term in clean(r.name)]
            if rows:
                self.topic=topic='apps' if rows[0] in snap.apps else 'files' if rows[0] in snap.files else 'folders'
        if not rows:
            self.focus=None
            return say("Todavía no tengo coincidencias. Si el análisis sigue en curso, vuelve a preguntarme al terminar.","Ver lista",topic)
        idx=1 if 'segund' in q else 2 if 'tercer' in q else 0
        if any(t in q for t in ('siguiente','otra','otro')) and self.focus in rows:idx=rows.index(self.focus)+1
        if idx>=len(rows):return say("No tengo más resultados en esta lista.","Revisar lista",topic)
        self.focus=r=rows[idx]
        suffix=" Es una estimación de la instalación." if topic in ('apps','games') else (" El análisis aún es parcial." if not snap.complete else "")
        return say(f"{r.name} · "+(size(r.amount) if r.amount else "sin tamaño informado")+"."+suffix,"Ver en la lista",topic,r)
