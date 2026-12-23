from pathlib import Path
import re,subprocess,os,shutil,sys
import construir

def compiler():
    path=os.environ.get("ORDENIX_ISCC") or shutil.which("ISCC.exe")
    if path:return Path(path)
    for key in ["ProgramFiles(x86)","ProgramFiles","LOCALAPPDATA"]:
        if os.environ.get(key):
            root=Path(os.environ[key])
            for base in [root,root/"Programs"]:
                candidate=base/"Inno Setup 6"/"ISCC.exe"
                if candidate.is_file():return candidate
    raise SystemExit("Instala Inno Setup 6.3 o superior desde https://jrsoftware.org/isdl.php y vuelve a ejecutar Crear_Instalador.bat.")

def sign(path):
    thumb=os.environ.get("ORDENIX_CERT","").strip().replace(" ","")
    if not thumb:return
    if not re.fullmatch("[0-9a-fA-F]{40}",thumb):raise ValueError("Huella de certificado incorrecta.")
    exe=shutil.which("signtool.exe")
    if not exe:raise FileNotFoundError("Falta SignTool de Windows SDK en PATH.")
    options=["/sha1",thumb,"/fd","SHA256"]
    server=os.environ.get("ORDENIX_TSA","")
    if server:
        if not server.startswith("https://"):raise ValueError("El sello de tiempo requiere una dirección HTTPS.")
        options.extend(["/tr",server,"/td","SHA256"])
    construir.run(exe,"sign",*options,str(path))
    construir.run(exe,"verify","/pa",str(path))

def main():
    tool=compiler()
    construir.prepare_report()
    root=construir.base
    try:
        targets=[root/"Salida"/"Ordenix.exe",root/"Portable"/"Ordenix"/"Ordenix.exe"]
        target=None
        for option in targets:
            if option.is_file():
                try:construir.run(str(option),"--probar-inicio",timeout=100)
                except (OSError,RuntimeError,subprocess.TimeoutExpired):continue
                target=option
                break
        if not target:target=construir.compile_app(for_setup=True)
        sign(target)
        args=["/DPortable=1"] if target.parent.name=="Ordenix" else []
        construir.run(str(tool),*args,str(root/"Ordenix.iss"))
        result=root/"Instalador"/"Ordenix-Setup.exe"
        if not result.is_file():raise FileNotFoundError(result)
        sign(result)
        construir.log("Instalador generado en "+str(result))
        if not os.environ.get("ORDENIX_ISCC"):os.startfile(str(result.parent))
    except Exception as e:
        construir.log(str(e))
        raise SystemExit("Revisa "+str(construir.report))

if __name__=="__main__":main()
