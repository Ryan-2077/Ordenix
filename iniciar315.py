import sys
import sysconfig
import subprocess
from pathlib import Path


def main():
    if (sys.implementation.name != "cpython" or sys.version_info[:2] != (3, 15)
            or sysconfig.get_platform() != "win-amd64" or sysconfig.get_config_var("Py_GIL_DISABLED")):
        raise SystemExit("Usa CPython 3.15 estandar para Windows x64, sin la variante 3.15t.")
    root = Path(__file__).resolve().parent
    print("Python", sys.version, flush=True)
    if sys.argv[1:]==["setup"]:
        from instalador import main as setup
        setup()
        return
    if sys.argv[1:] == ["exe"]:
        from construir import main as build
        build()
        return
    folder = root / ".venv315qt6"
    py = folder / "Scripts" / "python.exe"
    if not py.exists():
        subprocess.run([sys.executable, "-m", "venv", str(folder)], check=True)
    def run(*args):
        return subprocess.run([str(py), *args], cwd=root).returncode
    check = ("from PyQt6 import QtWidgets, QtCore, sip; import sys; "
             "assert sys.version_info[:2] == (3,15) and QtCore.PYQT_VERSION_STR.startswith('6.')")
    if subprocess.run([str(py), "-c", check], stderr=subprocess.DEVNULL).returncode:
        print("Instalando la interfaz de Ordenix...", flush=True)
        if run("-m", "pip", "install", "--only-binary=:all:", "-r", "requirements.txt"):
            raise SystemExit("Fallo la instalacion. Revisa el mensaje de pip.")
        if run("-c", check):
            raise SystemExit("No se pudo cargar PyQt6.")
    raise SystemExit(run("-X","faulthandler","rendimiento.py" if sys.argv[1:]==["medir"] else "app.py"))


if __name__ == "__main__":
    main()
