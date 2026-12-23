"""Servicios opcionales de Ordenix. El índice guarda rutas y metadatos localmente."""
from pathlib import Path
import os, sys, time, sqlite3, tempfile, json, re, http.client, subprocess
from guia import clean
from ordenix import DATA,BIN,linked,VERSION
from equipo import Entry
import stat

INDEX=DATA/'catalogo.sqlite'
# Solo se configura al publicar el paquete oficial en la fuente comunitaria de WinGet.
PACKAGE_ID=""


def build_index(root,stop,db=INDEX,progress=None):
    root=Path(root).resolve(strict=True)
    if not root.is_dir() or root==DATA or DATA in root.parents:raise ValueError("Elige una carpeta de datos.")
    db.parent.mkdir(exist_ok=True,parents=True)
    fd,tmp=tempfile.mkstemp(dir=db.parent,suffix=".part")
    os.close(fd)
    conn=sqlite3.connect(tmp)
    count=missed=0
    try:
        conn.executescript("""
          PRAGMA cache_size=-1024;
          PRAGMA temp_store=FILE;
          CREATE TABLE files(k TEXT, path TEXT, bytes INTEGER);
          CREATE TABLE info(folder TEXT, created REAL, total INTEGER);
        """)
        def walk(folder,depth):
            nonlocal count,missed
            if depth>96:
                missed+=1
                return
            try:
                with os.scandir(folder) as entries:
                    for e in entries:
                        if stop.is_set():return
                        if e.name.startswith('.') or e.name.casefold() in ('system volume information','$recycle.bin'):continue
                        try:
                            s=e.stat(follow_symlinks=False)
                            if linked(s) or getattr(s,"st_file_attributes",0)&6:continue
                            if stat.S_ISDIR(s.st_mode):walk(e.path,depth+1)
                            elif stat.S_ISREG(s.st_mode):
                                conn.execute("INSERT INTO files VALUES(?,?,?)",(clean(e.name),e.path,s.st_size))
                                count+=1
                                if count%3000==0 and progress:progress(count)
                        except (OSError,UnicodeError):missed+=1
            except OSError:missed+=1
        walk(root,0)
        if stop.is_set():return None
        conn.execute("INSERT INTO info VALUES(?,?,?)",(str(root),time.time(),count))
        conn.set_progress_handler(lambda:int(stop.is_set()),1000)
        conn.execute("CREATE INDEX by_name ON files(k COLLATE NOCASE)")
        conn.commit()
        conn.close()
        if not stop.is_set():
            os.replace(tmp,db)
            return count,missed
    except sqlite3.OperationalError:
        if not stop.is_set():raise
    finally:
        conn.close()
        Path(tmp).unlink(missing_ok=True)


def search_index(q="",db=INDEX):
    if not db.exists():return None,[]
    con=sqlite3.connect(db)
    try:
        con.execute("PRAGMA query_only=ON")
        con.execute("PRAGMA cache_size=-1024")
        info=con.execute("SELECT * FROM info").fetchone()
        term=clean(q.strip())
        if not term:return info,[]
        term=term.replace("!","!!").replace("%","!%").replace("_","!_")
        sql="SELECT path,bytes FROM files WHERE k LIKE ? ESCAPE '!' ORDER BY k COLLATE NOCASE LIMIT 100"
        rows=con.execute(sql,(term+"%",)).fetchall()
        if len(rows)<100:
            more=con.execute("SELECT path,bytes FROM files WHERE k LIKE ? ESCAPE '!' AND k NOT LIKE ? ESCAPE '!' LIMIT ?",("%"+term+"%",term+"%",100-len(rows))).fetchall()
            rows.extend(more)
        return info,rows
    finally:con.close()


def records(apps):
    values={}
    for r in apps:
        if r.path and len(r.path.parts)>=3 and r.path.name:
            values[clean(r.name)]={"name":r.name,"path":str(r.path)}
    return values


def leftovers(previous,apps,locations):
    """Solo directorios coincidentes con una aplicación antes detectada."""
    active={clean(r.name) for r in apps}
    live=[r.path for r in apps if r.path]
    result={}
    if not active:return []
    for key,rec in previous.items():
        if key in active:continue
        p=Path(rec["path"])
        for loc in [p]+[base/p.name for base in locations]:
            if not loc.is_absolute() or len(loc.parts)<3 or str(loc).startswith(('\\\\','//')):continue
            if any(loc==r or loc in r.parents or r in loc.parents for r in live):continue
            try:
                if loc.is_dir() and not linked(loc.lstat()) and loc.resolve()==loc:
                    result[loc]=rec['name']
            except OSError:pass
    return list(result.items())


def refresh_inventory(apps,file=DATA/"inventario.json"):
    if not apps:return []
    before={}
    if file.exists():before=json.loads(file.read_text(encoding="utf8"))
    places=[Path(os.environ[k]) for k in ("LOCALAPPDATA","APPDATA","PROGRAMDATA") if os.environ.get(k)]
    found=leftovers(before,apps,places)
    merged={k:v for k,v in before.items() if v["name"] in {n for _,n in found}}
    merged.update(records(apps))
    file.parent.mkdir(parents=True,exist_ok=True)
    temp=file.with_suffix(".tmp")
    temp.write_text(json.dumps(merged,ensure_ascii=False),encoding="utf8")
    temp.replace(file)
    return found


def ask_model(model,question,context):
    if not re.fullmatch(r"[A-Za-z0-9_./:-]{1,100}",model) or "cloud" in model.lower():
        raise ValueError("Elige un modelo local instalado.")
    client=http.client.HTTPConnection("127.0.0.1",11434,timeout=55)
    try:
        payload={"model":model,"stream":False,"keep_alive":0,"options":{"num_predict":180,"num_ctx":2048},
                 "messages":[{"role":"system","content":"Eres Ori de Ordenix. Responde en español en menos de 75 palabras. Solo explicas. No puedes ver ni modificar archivos. No des comandos ni recomiendes borrar carpetas del sistema. No inventes tamaños. "+context},
                             {"role":"user","content":question}]}
        client.request("POST","/api/chat",json.dumps(payload).encode(),{"Content-Type":"application/json"})
        response=client.getresponse()
        if response.status!=200:raise ValueError("Comprueba que Ollama está iniciado y el modelo está instalado.")
        text=json.loads(response.read(64000))["message"]["content"].strip()
        if not text:raise ValueError("El modelo no devolvió texto.")
        return text[:1600]
    finally:client.close()


def upgrade():
    if sys.platform!="win32" or not PACKAGE_ID:raise ValueError("Canal oficial de WinGet aún sin publicar.")
    exe=Path(os.environ["LOCALAPPDATA"])/"Microsoft/WindowsApps/winget.exe"
    run=subprocess.run([str(exe),"upgrade","--id",PACKAGE_ID,"--exact","--source","winget","--interactive"],
                       timeout=600,creationflags=subprocess.CREATE_NEW_CONSOLE)
    return "WinGet finalizó." if run.returncode==0 else "WinGet no completó la actualización."
