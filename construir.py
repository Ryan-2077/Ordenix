"""Compilación local para Windows x64 con registro de todas las etapas."""
from pathlib import Path
import os, subprocess, sys, tempfile, traceback

base = Path(__file__).resolve().parent
report = base / "Compilacion_Ordenix.txt"


def log(text):
    with report.open("a", encoding="utf-8") as stream:
        print(text, file=stream)
    print(str(text).encode(sys.stdout.encoding or "utf8","replace").decode(sys.stdout.encoding or "utf8"), flush=True)


def run(*args, timeout=None):
    log("Ejecutando " + subprocess.list2cmdline(list(map(str,args))))
    with report.open("a",encoding="utf-8") as stream:
        process = subprocess.run(args,cwd=base,stdout=stream,stderr=subprocess.STDOUT,
            env=dict(os.environ,QT_OPENGL="software",PYTHONUTF8="1",PYTHONIOENCODING="utf-8",PYTHONUNBUFFERED="1"),
            timeout=timeout)
    if process.returncode:
        raise RuntimeError(f"Codigo de salida {process.returncode}")


def package(py,work,portable):
    output=base/("Portable" if portable else "Salida")
    target=output/"Ordenix"/"Ordenix.exe" if portable else output/"Ordenix.exe"
    if output.exists() and any(output.iterdir()):
        raise FileExistsError(f"Mueve el contenido anterior de {output} antes de repetir.")
    output.mkdir(exist_ok=True)
    build=work/output.name
    build.mkdir()
    log("3/4 Empaquetando en "+str(output))
    run(py,"-m","PyInstaller","--onedir" if portable else "--onefile",
        "--version-file",str(base/"version.rc"),"--windowed","--noupx","--name","Ordenix","--icon",str(base/"Ordenix.ico"),
        "--distpath",str(output),"--workpath",str(build/"build"),
        "--specpath",str(build),"--paths",str(base),str(base/"app.py"))
    if not target.is_file():
        raise FileNotFoundError(target)
    log("4/4 Verificando "+str(target))
    run(str(target),"--probar-inicio",timeout=100)
    return target


def compile_app(for_setup=False):
    log("Python "+sys.version)
    with tempfile.TemporaryDirectory(prefix="ordenix-",ignore_cleanup_errors=True) as tmp:
        work=Path(tmp)
        log("1/4 Preparando las dependencias. Puede tardar unos minutos.")
        run(sys.executable,"-m","venv",str(work/"venv"))
        py=str(work/"venv"/"Scripts"/"python.exe")
        run(py,"-m","pip","install","--only-binary=:all:","-r",str(base/"requirements.txt"),"pyinstaller>=6.22.3")
        log("2/4 Comprobando archivos e interfaz")
        run(py,"-m","unittest","-v")
        run(py,"-X","faulthandler","app.py","--probar-inicio",timeout=70)
        log("Comprobando la interfaz con tareas en segundo plano")
        run(py,"-X","faulthandler","smoke.py",timeout=90)
        run(py,"-X","faulthandler","test_ui.pyw",timeout=100)
        run(py,"-X","faulthandler","prueba_equipo.py",timeout=90)
        run(py,"-X","faulthandler","prueba_inicio.py",timeout=90)
        run(py,"-X","faulthandler","prueba_lotes.py",timeout=90)
        for portable in ((True,False) if for_setup else (False,True)):
            try:
                return package(py,work,portable)
            except Exception:
                log(traceback.format_exc())
                if not portable:log("Se intentara la version en carpeta.")
    raise RuntimeError("No se ha podido validar ninguna de las dos versiones.")


def prepare_report():
    global report
    try:
        report.write_text("Ordenix 1.4.0 - Compilacion para Windows\n", encoding="utf-8")
    except OSError:
        with tempfile.NamedTemporaryFile(prefix="Ordenix-",suffix=".txt",delete=False) as tmp:
            report=Path(tmp.name)
    print("Registro:", report, flush=True)


def main():
    prepare_report()
    try:
        target=compile_app()
    except Exception:
        detail=traceback.format_exc()
        try:
            log(detail)
        except OSError:
            print(detail, file=sys.stderr)
        raise SystemExit(f"No se pudo completar la compilacion. Registro: {report}")
    log("LISTO. Ejecutable verificado en "+str(target))
    if target.parent.name=="Ordenix":
        log("Conserva toda la carpeta Ordenix junto con sus dependencias.")
    try:
        subprocess.Popen(["explorer.exe", "/select,", str(target)])
    except OSError:
        log("Abre la ruta indicada arriba manualmente.")


if __name__=="__main__":
    main()
