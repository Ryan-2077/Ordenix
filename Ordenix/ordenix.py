"""Ordenix — organizador local de archivos. Python 3.10+."""
from __future__ import annotations

import os
import stat
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

VERSION = "1.4.0"
GROUPS = {
    "Imágenes": "png jpg jpeg gif webp bmp tif tiff svg ico heic avif raw dng",
    "Documentos": "pdf txt doc docx odt rtf xls xlsx ods csv ppt pptx odp epub md",
    "Vídeos": "mp4 mkv avi mov webm mpeg mpg wmv m4v",
    "Audio": "mp3 wav flac ogg m4a aac opus wma",
    "Comprimidos": "zip rar 7z tar gz bz2 xz",
    "Programas": "exe msi msix apk dmg deb rpm",
    "Código": "py js ts html css json xml yml yaml java cpp c h cs sql ipynb sh bat ps1",
}
EXTENSIONS = {ext: group for group, exts in GROUPS.items() for ext in exts.split()}
MAX_VISIBLE = 500
APP_PATH = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve()
MODULE_PATH = Path(__file__).resolve()
PROJECT_FILES={MODULE_PATH.with_name(n) for n in ("prueba_lotes.py","test_lotes.py","index.html","GUIA.txt","version.rc","Marca.bmp","Portada.bmp","bienvenida.py","generador.py","prueba_inicio.py","LEEME_PRIMERO.txt","Ordenix.iss","Crear_Instalador.bat","instalador.py","mapa.py","extras.py","servicios.py","test_servicios.py","panel.py","equipo.py","prueba_equipo.py","test_equipo.py","rendimiento.py","guia.py","test_guia.py","construir.py","iniciar315.py","Abrir_Ordenix.bat","Crear_Ordenix_EXE.bat","Ordenix.ico","visual.py","app.py","ordenix.py","requirements.txt","Iniciar.bat","test_ui.pyw","smoke.py","README.md","test_v3.py","test_ordenix.py")}


@dataclass(frozen=True, slots=True)
class Move:
    source: Path
    destination: Path
    signature: tuple[int, int, int, int]


def signature(path: Path) -> tuple[int, int, int, int]:
    """Identifica el archivo y detecta modificaciones desde la vista previa."""
    s = path.lstat()
    if linked(s) or getattr(s, "st_file_attributes", 0) & 6 or not stat.S_ISREG(s.st_mode):
        raise ValueError("No es un archivo normal.")
    return s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns


def category(path: Path) -> str:
    return EXTENSIONS.get(path.suffix.lower().lstrip("."), "Otros")


def occupied(path: Path) -> bool:
    return os.path.lexists(path)


def junction(path: Path) -> bool:
    return bool(getattr(os.path, "isjunction", lambda _: False)(path))


def safe_directory(path: Path, create: bool = False) -> None:
    if path.is_symlink() or junction(path) or (occupied(path) and linked(path.lstat())) or path.resolve(strict=False) != path:
        raise ValueError("No se permiten carpetas de destino vinculadas.")
    if not occupied(path) and create:
        path.mkdir()
    if occupied(path) and not path.is_dir():
        raise ValueError("El destino no es una carpeta.")


def available_name(folder: Path, source: Path, reserved: set[Path]) -> Path:
    result = folder / source.name
    n = 2
    while occupied(result) or result in reserved:
        result = folder / f"{source.stem} ({n}){source.suffix}"
        n += 1
    return result


def build_plan(folder: Path, enabled: set[str]) -> tuple[list[Move], list[str], int]:
    folder = folder.resolve(strict=True)
    guard(folder)
    if not folder.is_dir():
        raise ValueError("Selecciona una carpeta válida.")
    plan, errors, reserved = [], [], set()
    ignored = 0
    with os.scandir(folder) as entries:
        for entry in entries:
            path = Path(entry.path)
            try:
                if (entry.name.startswith(".") or not entry.is_file(follow_symlinks=False)
                        or path in PROJECT_FILES | {APP_PATH}):
                    ignored += 1
                    continue
                s = entry.stat(follow_symlinks=False)
                if getattr(s, "st_file_attributes", 0) & 6:  # oculto o sistema en Windows
                    ignored += 1
                    continue
                if reason(path, s.st_mtime_ns, 180) in {"Temporal o incompleto", "Descarga o temporal reciente"}:
                    ignored += 1
                    continue
                group = category(path)
                if group not in enabled:
                    ignored += 1
                    continue
                target = folder / group
                safe_directory(target)
                dest = available_name(target, path, reserved)
                reserved.add(dest)
                plan.append(Move(path, dest, signature(path)))
            except (OSError, ValueError) as exc:
                errors.append(f"{entry.name}: {exc}")
    plan.sort(key=lambda move: (move.destination.parent.name.casefold(), move.source.name.casefold()))
    return plan, errors, ignored


def move_without_overwrite(source: Path, destination: Path, expected: tuple[int, int, int, int]) -> Move:
    """Mueve en el mismo disco, sin reemplazar archivos existentes."""
    safe_directory(source.parent)
    if source == destination:
        raise ValueError("Origen y destino iguales.")
    if signature(source) != expected:
        raise ValueError("El archivo cambió desde la vista previa o el último movimiento.")
    safe_directory(destination.parent, create=True)
    if occupied(destination):
        raise FileExistsError("Ya existe un archivo con el mismo nombre.")
    if os.name == "nt":
        # Windows: rename no reemplaza un destino existente.
        os.rename(source, destination)
    else:
        # En POSIX rename sí puede reemplazar; link falla de forma atómica si existe.
        # No copiamos ni borramos ante un fallo de link (por ejemplo, otro volumen).
        os.link(source, destination, follow_symlinks=False)
        try:
            source.unlink()
        except OSError:
            # Si no se pudo quitar el origen, se conserva el original.
            try:
                if source.exists() and source.samefile(destination):
                    destination.unlink()
            except OSError:
                pass
            raise
    return Move(source, destination, expected)


def undo_move(move: Move) -> Move:
    safe_directory(move.destination.parent)
    return move_without_overwrite(move.destination, move.source, move.signature)


import time
import subprocess


def linked(info):
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & 1024)


def guard(folder):
    if folder == folder.parent or folder == Path.home().resolve():
        raise ValueError("Elige una carpeta de datos específica, como Descargas.")
    if os.name=="nt" and any(part.casefold() in {"windows","program files","program files (x86)","windowsapps","xboxgames","steamapps","programdata","$recycle.bin","system volume information"} for part in folder.parts):
        raise ValueError("Carpeta protegida. Para recuperar espacio usa Mi equipo → Liberar.")
    for key in ("SystemRoot", "ProgramFiles", "ProgramFiles(x86)", "ProgramData"):
        if os.environ.get(key) and folder.is_relative_to(Path(os.environ[key]).resolve()):
            raise ValueError("Esta carpeta de Windows está protegida.")
    if os.name != "nt" and folder.parts[1:2] in [(x,) for x in "bin boot dev etc lib lib64 proc root sbin sys usr var".split()]:
        raise ValueError("Carpeta del sistema protegida.")
    safe_directory(folder)


def age_days(stamp):
    return max(0, int((time.time() - stamp / 1e9) // 86400))


def reason(path, stamp, days):
    age = age_days(stamp)
    if path.suffix.lower() in {".tmp", ".temp", ".part", ".crdownload", ".download"}:
        return "Temporal o incompleto" if age >= 7 else "Descarga o temporal reciente"
    if age >= days:
        return "Antiguo"
    return ""


@dataclass(frozen=True, slots=True)
class Item:
    path: Path
    sig: tuple | None
    note: str
    identity: tuple | None = None


def inspect_folder(folder, days):
    if not 1 <= days <= 36500:
        raise ValueError("Elige entre 1 y 36500 días.")
    safe_directory(folder)
    rows, errors = [], []
    with os.scandir(folder) as entries:
        for entry in entries:
            p = folder / entry.name
            try:
                s = entry.stat(follow_symlinks=False)
                if (entry.name.startswith(".") or linked(s) or p in PROJECT_FILES | {APP_PATH}
                        or getattr(s, "st_file_attributes", 0) & 6):
                    continue
                if stat.S_ISDIR(s.st_mode):
                    rows.append(Item(p, None, "Carpeta", directory_id(p)))
                elif stat.S_ISREG(s.st_mode):
                    sig = signature(p)
                    rows.append(Item(p, sig, reason(p, sig[3], days)))
            except (ValueError, OSError) as exc:
                errors.append(str(exc))
    return rows, errors


def verify(item, folder):
    guard(folder)
    if item.path.parent != folder or not item.sig or item.path in PROJECT_FILES | {APP_PATH}:
        raise ValueError("Selección fuera de la carpeta o protegida.")
    if signature(item.path) != item.sig:
        raise ValueError("Archivo modificado. Vuelve a analizar.")


def remove_file(item, folder, confirmation):
    if confirmation != "ELIMINAR":
        raise ValueError("Confirmación incorrecta.")
    verify(item, folder)
    item.path.unlink()


def archive_plan(items, folder):
    plan, reserved = [], set()
    for item in items:
        verify(item, folder)
        dest = folder / time.strftime("Antiguos %Y", time.localtime(item.sig[3] / 1e9))
        safe_directory(dest)
        name = available_name(dest, item.path, reserved)
        reserved.add(name)
        plan.append(Move(item.path, name, item.sig))
    return plan


def size(n):
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if n < 1024 or unit == "TiB":
            return f"{n:.1f} {unit}"
        n /= 1024


import json, shutil, uuid, hashlib, zipfile, fnmatch, re
from collections import Counter, defaultdict

BIN = ".ordenix-papelera"
BLOCK = 256 * 1024
DATA = Path.home() / ".ordenix"


def valid(name):
    if (not name or name[0] == "." or name[-1] in " ." or
            re.search(r'[<>:"/\\|?*\x00-\x1f]', name) or
            re.fullmatch(r"(?i)(con|nul|aux|prn|com[0-9]|lpt[0-9])", name.split('.')[0])):
        raise ValueError(f"Nombre no admitido · {name!r}")
    return name


def classify(p):
    with p.open("rb") as f:
        head = f.read(4096)
    for magic, kind in [(b"%PDF-", "Documentos"), (b"\x89PNG\r\n\x1a\n","Imágenes"),
                        (b"\xff\xd8\xff","Imágenes"),(b"GIF8","Imágenes"),
                        (b"ID3","Audio"),(b"fLaC","Audio"),(b"MZ","Programas"),
                        (b"PK\x03\x04","Documentos" if p.suffix.lower() in {".docx",".xlsx",".pptx",".odt",".ods",".epub"} else "Comprimidos")]:
        if head.startswith(magic):
            return kind
    if head[4:8] == b"ftyp" and category(p) not in {"Audio","Imágenes"}:
        return "Vídeos"
    if category(p) == "Otros" and head and b"\0" not in head:
        try:
            if head.decode("utf8").strip():
                return "Documentos"
        except UnicodeError:
            pass
    return category(p)


def smart_plan(folder, rows, rules, topics=False):
    from guia import topic
    guard(folder)
    plan, reserved = [], set()
    for r in rows:
        if not r.sig or "emporal" in r.note:
            continue
        verify(r, folder)
        name = next((v for k,v in rules if fnmatch.fnmatchcase(r.path.name.casefold(), k.casefold())), None)
        dest = folder / valid(name or (topic(r.path) if topics else None) or classify(r.path))
        safe_directory(dest)
        path = available_name(dest, r.path, reserved)
        reserved.add(path)
        plan.append(Move(r.path, path, r.sig))
    return plan


def digest(item,stop=None):
    h = hashlib.sha256()
    with item.path.open("rb") as f:
        for chunk in iter(lambda: f.read(BLOCK), b""):
            if stop and stop.is_set():raise InterruptedError("Análisis cancelado")
            h.update(chunk)
    if signature(item.path) != item.sig:
        raise ValueError("El archivo cambió durante el análisis.")
    return h.digest()


def advice(rows, days, stop=None):
    groups = defaultdict(list)
    result, errors, keep = {}, [], set()
    for r in rows:
        if r.sig:
            groups[r.sig[2]].append(r)
    for length, items in groups.items():
        if stop and stop.is_set():break
        seen = {}
        for r in sorted(items, key=lambda x:(x.sig[3],len(x.path.name),x.path.name)):
            if stop and stop.is_set():break
            try:
                if length and len(items)>1:
                    key = digest(r,stop)
                    if key in seen:
                        original = seen[key]
                        if original.sig[:2] != r.sig[:2]:
                            result[r] = "Duplicado · conservar " + original.path.name
                            keep.add(original)
                        continue
                    seen[key] = r
                if r.note == "Temporal o incompleto":
                    result[r] = "Temporal de 7 días o más · revisa si sigue en uso"
                elif age_days(r.sig[3]) >= days:
                    result[r] = f"{age_days(r.sig[3])} días sin modificar · considera archivar"
            except (OSError,ValueError) as e:
                errors.append(str(e))
    return [(r,n) for r,n in result.items() if r not in keep], errors


def transfer(r, folder, cut=False):
    verify(r, r.path.parent)
    guard(folder)
    target = available_name(folder,r.path,set())
    if cut:
        if folder == r.path.parent:
            return
        return move_without_overwrite(r.path,target,r.sig)
    with r.path.open("rb") as src, target.open("xb") as dst:
        shutil.copyfileobj(src,dst,BLOCK)
    return target


def trash(r):
    folder = r.path.parent
    verify(r, folder)
    valid(r.path.name)
    store = folder / BIN
    safe_directory(store, True)
    path = store / uuid.uuid4().hex
    meta = path.with_suffix(".json")
    with meta.open("x",encoding="utf8") as f:
        json.dump([r.path.name,r.sig], f)
    move_without_overwrite(r.path,path,r.sig)


def recycle(folder):
    guard(folder)
    store = folder / BIN
    safe_directory(store)
    rows = []
    for meta in store.glob("*.folder"):
        try:rows.append(tree_entry(meta))
        except (OSError,ValueError,TypeError,IndexError):continue
    for meta in store.glob("*.json"):
        if not re.fullmatch("[0-9a-f]{32}",meta.stem):
            continue
        path = meta.with_suffix("")
        try:
            if signature(meta)[2]>4096:
                continue
            name,sig = json.loads(meta.read_text(encoding="utf8"))
            if signature(path)==tuple(sig):
                rows.append(Item(path,tuple(sig),valid(name)))
        except (ValueError,TypeError,OSError,IndexError):
            continue
    return rows


def recover(r, folder, purge=False):
    guard(folder)
    safe_directory(folder/BIN)
    if r.path.parent != folder/BIN or not re.fullmatch("[0-9a-f]{32}",r.path.name) or signature(r.path)!=r.sig:
        raise ValueError("La entrada de papelera cambió.")
    dest = folder / valid(r.note)
    if purge:
        r.path.unlink()
    else:
        move_without_overwrite(r.path,dest,r.sig)
    r.path.with_suffix(".json").unlink()


def compress(rows,folder,name):
    guard(folder)
    out = folder / valid(name)
    with zipfile.ZipFile(out,"x",zipfile.ZIP_DEFLATED,allowZip64=True) as z:
        for r in rows:
            verify(r,folder)
            z.write(r.path,valid(r.path.name))


def extract(r):
    folder = r.path.parent
    verify(r,folder)
    dest = folder / valid(r.path.stem)
    with zipfile.ZipFile(r.path) as z:
        entries = z.infolist()
        if len(entries)>10000 or sum(i.file_size for i in entries)>min(2**31,shutil.disk_usage(folder).free):
            raise ValueError("El ZIP supera el límite de extracción.")
        targets = []
        for info in entries:
            if "\\" in info.orig_filename or "\x00" in info.orig_filename:
                raise ValueError("Nombre original ZIP no válido.")
            parts = info.filename.rstrip("/").split("/")
            if stat.S_ISLNK(info.external_attr>>16) or info.flag_bits & 1:
                raise ValueError("Enlace o archivo cifrado no admitido.")
            targets.append(dest.joinpath(*(valid(part) for part in parts)))
        dest.mkdir()
        for info,target in zip(entries,targets):
            target.parent.mkdir(parents=True,exist_ok=True)
            safe_directory(target.parent)
            if info.is_dir():
                target.mkdir(exist_ok=True)
            else:
                with z.open(info) as src,target.open("xb") as dst:
                    shutil.copyfileobj(src,dst,BLOCK)


def storage(folder,stop=None):
    totals = Counter()
    errors = []
    def problem(e):
        errors.append(str(e))
    for root,dirs,files in os.walk(folder,onerror=problem):
        if stop and stop.is_set():break
        base = Path(root)
        for d in dirs[:]:
            try:
                if d.startswith(".") or linked((base/d).lstat()):
                    dirs.remove(d)
            except OSError as e:
                dirs.remove(d)
                problem(e)
        for name in files:
            if stop and stop.is_set():break
            if name.startswith("."):
                continue
            try:
                p = base/name
                totals[category(p)] += signature(p)[2]
            except (ValueError,OSError) as e:
                problem(e)
    return totals,errors

# Las carpetas conservan sig=None para que las herramientas de archivos
# (compresión, duplicados y clasificación) nunca las traten como documentos.
@dataclass(frozen=True, slots=True)
class Estimate:
    total: int
    count: int
    missed: int
    stamp: int

def directory_id(p):
    s=p.lstat()
    if linked(s) or not stat.S_ISDIR(s.st_mode):
        raise ValueError("La carpeta cambió o es un enlace.")
    return s.st_dev,s.st_ino,s.st_ctime_ns if not s.st_ino else 0

def measure(path,stop=None):
    total=count=missed=stamp=0
    def visit(p,depth):
        nonlocal total,count,missed,stamp
        if depth>120:
            missed+=1
            return
        try:
            with os.scandir(p) as entries:
                for entry in entries:
                    if stop and stop.is_set():raise InterruptedError("Lectura cancelada")
                    try:
                        info=entry.stat(follow_symlinks=False)
                        if linked(info) or info.st_dev not in (0,device) or getattr(info,'st_file_attributes',0)&4:
                            missed+=1
                            continue
                        stamp ^= hash((entry.path,info.st_ino,info.st_mtime_ns,info.st_size))
                        if stat.S_ISDIR(info.st_mode):
                            visit(entry.path,depth+1)
                        elif stat.S_ISREG(info.st_mode):
                            count+=1
                            total+=info.st_size
                        else:missed+=1
                    except InterruptedError:raise
                    except OSError:missed+=1
        except InterruptedError:raise
        except OSError:missed+=1
    try:
        device=directory_id(path)[0]
        visit(path,0)
    except InterruptedError:raise
    except (ValueError,OSError):missed+=1
    return Estimate(total,count,missed,stamp)

def check_tree(r,folder,estimate):
    guard(folder)
    valid(r.path.name)
    safe_directory(r.path)
    if r.path.parent!=folder or not r.identity or directory_id(r.path)!=r.identity:
        raise ValueError("La carpeta cambió. Actualiza antes de continuar.")
    if not estimate or estimate.missed or estimate!=measure(r.path):
        raise ValueError("Lectura incompleta o contenido modificado en "+r.path.name+". Actualiza la vista.")
    if any(p.is_relative_to(r.path) for p in (APP_PATH, MODULE_PATH, DATA,Path.home().resolve(),Path(sys.executable).resolve())):
        raise ValueError("Esta ubicación está protegida.")
    if r.path.name.casefold() in ('appdata','users','recovery','perflogs') or any(n.casefold() in (BIN,'.ordenix') for n in r.path.parts):
        raise ValueError("Ubicación reservada. Usa las herramientas de Windows.")
    if getattr(r.path.lstat(),"st_file_attributes",0)&6:raise ValueError("Carpeta protegida.")

def trash_tree(r,folder,estimate):
    check_tree(r,folder,estimate)
    store=folder/BIN
    safe_directory(store,True)
    path=store/uuid.uuid4().hex
    meta=path.with_suffix(".folder")
    if occupied(path):raise FileExistsError(str(path))
    with meta.open("x",encoding="utf8") as f:
        json.dump([r.path.name,r.identity],f)
    try:r.path.rename(path)
    except OSError:
        meta.unlink(missing_ok=True)
        raise

def tree_entry(meta):
    if not re.fullmatch("[0-9a-f]{32}",meta.stem) or signature(meta)[2]>4096:
        raise ValueError("Ficha no válida.")
    name,identity=json.loads(meta.read_text(encoding="utf8"))
    path=meta.with_suffix("")
    safe_directory(path)
    if not isinstance(name,str) or directory_id(path)!=tuple(identity):
        raise ValueError("La carpeta de la papelera cambió.")
    return Item(path,None,valid(name),tuple(identity))

def recover_tree(r,folder,purge=False,estimate=None):
    guard(folder)
    store=folder/BIN
    safe_directory(store)
    meta=r.path.with_suffix(".folder")
    if r.path.parent!=store or tree_entry(meta)!=r:raise ValueError("Entrada no válida.")
    if purge:
        if not estimate or estimate.missed or measure(r.path)!=estimate:
            raise ValueError("Contenido modificado o incompleto. Actualiza antes de eliminar.")
        shutil.rmtree(r.path)
    else:
        dest=folder/valid(r.note)
        if occupied(dest):raise FileExistsError(f"Ya existe {r.note}. Renómbrala antes de restaurar.")
        r.path.rename(dest)
    meta.unlink()

def growth(previous,rows):
    return sorted(((r.amount-previous[r.name],r.name) for r in rows if r.name in previous
        and r.amount-previous[r.name]>=256*1024**2 and r.amount>=previous[r.name]*1.2),reverse=True)
