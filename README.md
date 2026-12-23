# Ordenix

Organiza archivos, compara duplicados y explora el espacio del disco con Ori en español.

[Descargar Ordenix 1.4.0 para Windows x64](https://github.com/Ryan-2077/Ordenix/releases/download/v1.4.0/Ordenix-Setup.exe) · [Página de descargas](https://ryan-2077.github.io/Ordenix/) · [Guía](GUIA.txt)

![Selección de archivos y carpetas de ejemplo](docs/panel.png)

## Instalación

Abre Ordenix-Setup.exe y sigue el asistente. Se instala en tu perfil e incluye Python. El instalador no tiene firma digital. Puedes comprobarlo en PowerShell con `Get-FileHash .\Ordenix-Setup.exe`.

SHA-256 esperado

```
9E85F957B556E56E4B0CE720E3D2EF9809615DE007E6D238F49AD47314DA1C63
```

Prueba con copias antes de organizar tus archivos. El borrado definitivo de la papelera local es irreversible. Para actualizar, consulta [Releases](https://github.com/Ryan-2077/Ordenix/releases). La búsqueda integrada con WinGet está desactivada en este instalador.

## Desarrollo

Usa Python 3.15 de 64 bits y PyQt6 en Windows. Consulta [las instrucciones de compilación](COMPILAR.md). La página está en docs. El código corresponde a 1.4.0 con la primera corrección de la prueba de selección. Las pruebas gráficas usan nombres ficticios y guardan sus capturas en la carpeta de trabajo.

## Licencia

Ordenix se distribuye bajo [GNU GPL versión 3](LICENSE), sin garantía. Consulta los [avisos de terceros](AVISOS.md).
