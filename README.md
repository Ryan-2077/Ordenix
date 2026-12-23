<div align="center">
  <img src="Ordenix/media/icono.png" width="64" alt="">
  <h1>Ordenix</h1>
  <p><strong>¿En qué se fueron los últimos 50 GB de tu disco?</strong></p>
  <p>Explora tus carpetas, encuentra duplicados y decide qué conservar con la ayuda de Ori.</p>
  <p><a href="https://github.com/Ryan-2077/Ordenix/releases/download/v1.4.0/Ordenix-Setup.exe"><strong>⬇ Descargar para Windows x64</strong></a> · <a href="https://ryan-2077.github.io/Ordenix/">Sitio web</a> · <a href="Ordenix/GUIA.txt">Guía rápida</a> · <a href="https://github.com/Ryan-2077/Ordenix/releases">Versiones</a></p>
  <p><sub>Versión 1.4.0 · 27,9 MB · En español · Incluye Python</sub></p>
</div>

![Mapa de almacenamiento con las carpetas ordenadas por tamaño y una conversación con Ori](Ordenix/media/mapa.png)

## Por qué hice Ordenix

Quería abrir Descargas, ver cuánto ocupaban los vídeos, las fotos y los proyectos que tenía ahí, y poder ordenarlos sin ir carpeta por carpeta. De ahí salió Ordenix.

Si es tu primera vez, te recomiendo empezar por **Mi equipo**. Cada bloque del mapa representa una carpeta. Cuanto más grande es el bloque, más espacio ocupa. Elige uno y pulsa **Analizar carpeta** para ver qué hay dentro.

## Pregúntale a Ori

Prueba con «¿Qué carpeta pesa más?» y luego «¿Y la segunda?». Ori recuerda de qué estaban hablando. Pulsa **Mostrar carpeta** para localizarla en el mapa.

![Ori responde que Juegos ocupa 54 GiB y Universidad 30 GiB, y destaca Universidad en el mapa](Ordenix/media/ori.gif)

Las consultas básicas funcionan en tu equipo. Si quieres usar un modelo local, puedes configurar Ollama en **Servicios** y empezar tus preguntas con `IA:`.

## Mira cuánto suman antes de moverlos

En **Mis archivos**, marca las casillas de los elementos que te interesan. En este ejemplo, dos vídeos y la carpeta Fotos suman **1,9 GiB**. Al ordenar por tamaño, los tres siguen marcados.

![Selección de dos vídeos y una carpeta, seguida de una ordenación por tamaño](Ordenix/media/lista.gif)

> **Un detalle útil:** las marcas se mantienen al cambiar de página y se reinician al filtrar o actualizar. Si marcas una carpeta, incluyes todo su contenido, también los archivos ocultos.

## Dos formas de ver tus archivos

| Cuadrícula en modo oscuro | Vista previa de una nota |
|:---:|:---:|
| [![Cuadrícula de carpetas y archivos](Ordenix/media/oscuro.png)](Ordenix/media/oscuro.png) | [![Texto de Notas.txt en el panel lateral](Ordenix/media/notas.png)](Ordenix/media/notas.png) |

*Las capturas y los GIFs muestran Ordenix con archivos y tamaños de ejemplo. Pulsa una captura para ampliarla.*

## Tres cosas que puedes probar hoy

- **Encontrar un PDF pesado.** Escribe `ext:pdf >1mb` en el buscador de la carpeta.
- **Ordenar Descargas.** Pulsa **Organizar** y revisa los destinos antes de confirmar. Para empezar, prueba con copias.
- **Recuperar un archivo.** Vuelve a la carpeta de origen y abre **Papelera**. Los archivos siguen ocupando espacio hasta que los eliminas definitivamente. Ese último paso es irreversible.

## Instalación

1. Descarga [Ordenix-Setup.exe](https://github.com/Ryan-2077/Ordenix/releases/download/v1.4.0/Ordenix-Setup.exe) y sigue el asistente. Se instala en tu perfil de Windows.
2. Abre **Ordenix** desde Inicio. Elige el tema y decide si quieres analizar el disco al arrancar.

El instalador de esta versión **no tiene firma digital**. Windows puede mostrar un aviso de editor desconocido. La búsqueda integrada con WinGet está desactivada en esta versión. Consulta las [últimas versiones](https://github.com/Ryan-2077/Ordenix/releases) para actualizar.

<details>
<summary><strong>Cómo comprobar el archivo descargado</strong></summary>

Abre PowerShell en la carpeta de descarga y ejecuta

```powershell
Get-FileHash .\Ordenix-Setup.exe -Algorithm SHA256
```

El valor de `Hash` para la versión 1.4.0 debe coincidir con el siguiente. Si es distinto, descarta el archivo.

```text
9E85F957B556E56E4B0CE720E3D2EF9809615DE007E6D238F49AD47314DA1C63
```

</details>

## ¿Tienes una idea o encontraste un error?

[Cuéntamelo en GitHub](https://github.com/Ryan-2077/Ordenix/issues/new). Si algo falló, dime qué intentabas hacer, qué pasó y qué versión de Windows usas. Si adjuntas una captura, oculta los nombres de archivos y las rutas privadas.

El código y las herramientas de compilación están en la carpeta [Ordenix](Ordenix/). Para trabajar con el código necesitas Python 3.15 de 64 bits y PyQt6 en Windows. En [COMPILAR.md](Ordenix/COMPILAR.md) encontrarás los pasos para ejecutar las pruebas y crear el instalador.

---

[Ryan-2077](https://github.com/Ryan-2077) · [GNU GPL v3](LICENSE) · [Avisos de terceros](Ordenix/AVISOS.md)
