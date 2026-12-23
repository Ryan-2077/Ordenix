"""Utilidad de publicación para el creador. Su salida es el instalador de usuario."""
import re,sys,os,shutil,subprocess,threading,tempfile,queue,zipfile,sysconfig,webbrowser
from pathlib import Path

def locate():
    found=shutil.which("ISCC.exe")
    if found:return Path(found)
    for k in ("ProgramFiles(x86)","ProgramFiles","LOCALAPPDATA"):
        if os.environ.get(k):
            for parent in [Path(os.environ[k]),Path(os.environ[k])/"Programs"]:
                p=parent/"Inno Setup 6"/"ISCC.exe"
                if p.is_file():return p
    return None

def source(dst):
    launch=Path(sys.argv[0]).resolve()
    if zipfile.is_zipfile(launch):
        with zipfile.ZipFile(launch) as z:
            for name in z.namelist():
                if Path(name).name==name and name!="__main__.py" and ":" not in name:
                    (dst/name).write_bytes(z.read(name))
    else:
        for path in launch.parent.iterdir():
            if path.is_file() and path.suffix.lower() in {'.py','.pyw','.ico','.bmp','.iss','.txt','.md','.bat','.rc','.html'}:
                shutil.copyfile(path,dst/path.name)

def main():
    import tkinter as tk
    from tkinter import filedialog,messagebox,ttk
    win=tk.Tk()
    win.title("Ordenix   /   Crear instalador")
    win.configure(bg="#f2f6fd")
    win.geometry("628x465")
    win.minsize(610,450)
    bar=tk.Frame(win,bg="#182e54",padx=26,pady=20)
    bar.pack(fill="x")
    tk.Label(bar,text="ORDENIX    /    1.4.0",bg="#182e54",fg="#78eed3",font=("Segoe UI",10,"bold")).pack(anchor="w")
    tk.Label(bar,text="Crear el instalador para Windows",bg="#182e54",fg="white",font=("Segoe UI",18,"bold")).pack(anchor="w")
    center=tk.Frame(win,bg="#f2f6fd",padx=26,pady=18)
    center.pack(fill="both",expand=True)
    def text(value):
        w=tk.Label(center,text=value,anchor="w",justify="left",font=("Segoe UI",11),wraplength=552,bg="#f2f6fd",fg="#203851")
        w.pack(fill="x",pady=(0,11))
        return w
    text("Elige dónde guardar Ordenix-Setup.exe. Es el único archivo que tendrás que compartir. Tus usuarios no necesitan Python.")
    status=text("Se descargarán las dependencias, se probará la aplicación y se creará el instalador en español.")
    progress=ttk.Progressbar(center,mode="determinate",maximum=100)
    progress.pack(fill="x",pady=(3,12))
    detail=text("Listo para empezar. Necesitas conexión a Internet.")
    q=queue.Queue()
    busy=False
    def build(target,tool):
        try:
            with tempfile.TemporaryDirectory(prefix="ordenix-autor-",ignore_cleanup_errors=True) as name:
                folder=Path(name)
                source(folder)
                package=os.environ.get("ORDENIX_WINGET","").strip()
                if package:
                    if not re.fullmatch(r"[A-Za-z0-9_-]+(?:[.][A-Za-z0-9_-]+)+",package):
                        raise ValueError("Identificador de WinGet no válido.")
                    config=folder/"servicios.py"
                    config.write_text(config.read_text(encoding="utf8").replace('PACKAGE_ID=""','PACKAGE_ID='+repr(package)),encoding="utf8")
                env=dict(os.environ,PYTHONUTF8="1",PYTHONIOENCODING="utf-8",ORDENIX_ISCC=str(tool))
                py=Path(sys.executable).with_name("python.exe")
                if not py.is_file():py=Path(sys.executable)
                process=subprocess.Popen([str(py),"-u",str(folder/"iniciar315.py"),"setup"],cwd=folder,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding="utf8",errors="replace",creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                output=[]
                for line in process.stdout:
                    output.append(line)
                    for key,pc,title in [("1/4",12,"Instalando componentes"),("2/4",35,"Probando Ordenix"),("3/4",55,"Empaquetando la aplicación"),("4/4",76,"Verificando el ejecutable"),("Ordenix.iss",87,"Generando el asistente")]:
                        if key in line:q.put(("progress",pc,title))
                code=process.wait()
                built=folder/"Instalador"/"Ordenix-Setup.exe"
                if code or not built.is_file():
                    logfile=target.parent/"Informe_Ordenix.txt"
                    report=folder/"Compilacion_Ordenix.txt"
                    logfile.write_text(''.join(output)+(report.read_text(encoding="utf8",errors="replace") if report.exists() else ""),encoding="utf8")
                    raise RuntimeError("No se pudo generar el asistente. Revisa "+str(logfile))
                with tempfile.NamedTemporaryFile(dir=target.parent,delete=False) as temp:
                    tmp=Path(temp.name)
                    with built.open("rb") as src:shutil.copyfileobj(src,temp)
                try:os.replace(tmp,target)
                finally:tmp.unlink(missing_ok=True)
                q.put(("ok",100,str(target)))
        except Exception as exc:q.put(("error",0,str(exc)))
    def start():
        nonlocal busy
        if sys.platform!='win32' or sysconfig.get_platform()!='win-amd64' or sys.version_info[:2]!=(3,15) or sysconfig.get_config_var("Py_GIL_DISABLED"):
            messagebox.showerror("Entorno","Abre este generador con Python 3.15 estándar de Windows x64.")
            return
        tool=locate()
        if not tool:
            if messagebox.askyesno("Preparación del equipo","Para crear el instalador se necesita Inno Setup 6. ¿Abrir su instalación interactiva? Incluye español y después vuelve a pulsar Crear."):
                winget=Path(os.environ.get("LOCALAPPDATA",""))/"Microsoft/WindowsApps/winget.exe"
                try:
                    if not winget.is_file():raise FileNotFoundError()
                    subprocess.Popen([str(winget),"install","--id","JRSoftware.InnoSetup","-e","-s","winget","-i"],creationflags=subprocess.CREATE_NEW_CONSOLE)
                except OSError:webbrowser.open("https://jrsoftware.org/isdl.php")
                detail.configure(text="Cuando termine Inno Setup 6, vuelve a pulsar Crear instalador.")
            return
        path=filedialog.asksaveasfilename(title="Guardar el instalador de Ordenix",initialfile="Ordenix-Setup.exe",defaultextension=".exe",filetypes=[("Aplicación de Windows","*.exe")])
        if not path:return
        busy=True
        button.configure(state="disabled")
        status.configure(text="Se abrirán brevemente ventanas de prueba. El proceso puede tardar varios minutos.")
        detail.configure(text="Preparando un entorno temporal…")
        progress['value']=4
        threading.Thread(target=build,args=(Path(path),tool),daemon=True).start()
    def poll():
        nonlocal busy
        while not q.empty():
            kind,n,value=q.get()
            progress['value']=n
            detail.configure(text=value)
            if kind!="progress":
                busy=False
                button.configure(state="normal")
                if kind=="ok":
                    status.configure(text="Instalador generado. Pruébalo en tu equipo antes de compartirlo.")
                    messagebox.showinfo("Ordenix","Tu instalador está en\n"+value)
                    os.startfile(str(Path(value).parent))
                else:messagebox.showerror("Ordenix",value)
        win.after(150,poll)
    button=tk.Button(center,text="Crear instalador",bg="#265bd5",fg="white",font=("Segoe UI",12,"bold"),relief="flat",pady=9,command=start)
    button.pack(fill="x",side="bottom")
    win.update_idletasks()
    win.geometry(f"{max(628,win.winfo_reqwidth())}x{max(465,win.winfo_reqheight()+32)}")
    win.protocol("WM_DELETE_WINDOW",lambda:messagebox.showinfo("Ordenix","Espera a que termine la generación.") if busy else win.destroy())
    poll()
    win.mainloop()

if __name__=="__main__":main()
