# Ordenix 1.4.0 para Windows x64

Explorador de archivos con Ori, un asistente local en español. Preparado para CPython 3.15 estándar de 64 bits y PyQt6. Esta entrega incluye código fuente y herramientas de compilación.

## Primer inicio

Extrae todo en una carpeta nueva. Conserva la copia de Ordenix 1.2 que funciona en tu equipo. Abre **Abrir_Ordenix.bat**. La primera vez necesita Internet para instalar las dependencias en .venv315qt6. Después trabaja con archivos locales. No requiere permisos de administrador. Utiliza Preferencias para elegir tu apodo, una carpeta inicial, el umbral de antigüedad, la clasificación temática, el modo ligero y la lectura en voz alta. El tema, favoritos y reglas se comparten con la versión anterior en .ordenix/settings.json del perfil.

**Crear_Ordenix_EXE.bat** genera y prueba el ejecutable en Windows. Espera el mensaje LISTO. El resultado individual es Salida/Ordenix.exe. Si el proceso genera la alternativa Portable/Ordenix/Ordenix.exe conserva toda su carpeta. No tiene firma digital. Compilacion_Ordenix.txt registra los pasos. Si el registro está bloqueado, consulta la ruta temporal indicada en pantalla. Las pruebas de interfaz abren ventanas que se cierran solas.

## Crear un instalador en Windows
 
La opción más sencilla es abrir generador.py o el paquete autónomo del generador con py -3.15 Ordenix_Creador_1.4.0.pyz. El generador prepara una compilación nueva en una carpeta temporal. Consulta LEEME_PRIMERO.txt para comprobar el instalador antes de distribuir. Para usar los scripts por separado sigue estos pasos.

Extrae el ZIP en una carpeta nueva y prueba Abrir_Ordenix.bat. Para construir el instalador por usuario necesitas Inno Setup 6.3 o posterior de la serie 6 con español instalado (https://jrsoftware.org/isdl.php), además de Python 3.15 x64. Ejecuta Crear_Instalador.bat. Si no encuentra un ejecutable verificado en esta carpeta construye uno con PyInstaller y ejecuta las pruebas. Si ya has compilado aquí, reutiliza esa compilación. No mezcles archivos con ediciones anteriores.

El resultado esperado es Instalador/Ordenix-Setup.exe. El asistente instala en el perfil local y agrega un acceso al menú Inicio y un desinstalador. Durante la instalación puedes elegir un acceso de escritorio y un menú contextual de carpetas. En Windows 11 puede aparecer dentro de Mostrar más opciones. El menú abre directamente la carpeta elegida. Desinstalar elimina la aplicación y sus accesos, pero conserva las preferencias, los índices del perfil y la papelera de cada carpeta. La compilación carece de firma digital.

## Funciones

- **Mapa.** Selecciona un rectángulo y pulsa Analizar carpeta. El área representa la proporción entre las doce carpetas de mayor tamaño mostradas. Cambia a Lista para ver más resultados. Usa ↑ para volver al nivel anterior.
- **USB.** Detectar USB vuelve a consultar las unidades fijas y extraíbles y reinicia la lectura. Durante un análisis, pulsa Detener y espera a que termine antes de cambiar o retirar la unidad. No se formatean ni expulsan discos desde Ordenix.
- **Ctrl+K.** Indexa una carpeta elegida. El catálogo SQLite se guarda en el perfil y contiene rutas, nombres y tamaños sin cifrar. Primero busca por prefijo, luego por coincidencia parcial, hasta 100 resultados. No indexa el contenido ni se actualiza solo. Al reindexar, el catálogo nuevo reemplaza el anterior. Puedes borrarlo sin borrar documentos.
- **Liberar → Posibles restos de programas.** Usa dos inventarios locales de momentos distintos y rutas declaradas. Revisa la lista tras desinstalar y pulsar Actualizar. No es una prueba de que la carpeta sea innecesaria. Puede contener partidas o proyectos. El inventario de nombres y rutas permanece en .ordenix/inventario.json.
- **Servicios.** El monitor opcional actualiza el espacio libre cada 15 segundos mientras está abierta la aplicación. No vuelve a recorrer el disco ni instala servicios de Windows. Ori puede avisar al alcanzar la meta. El canal WinGet está inactivo porque falta publicar un paquete oficial. Las actualizaciones actuales son manuales.
- **Ori.** Prueba «Compara los dos juegos», «Necesito 40 GB libres», selecciona una carpeta y pregunta «¿Me alcanzaría si la muevo?». La simulación supone que todo ese tamaño se libera en la unidad seleccionada. No modifica archivos. Reiniciar limpia el contexto del chat.
- **IA opcional.** Instala Ollama por separado y usa un modelo local descargado en tu PC. En Servicios introduce el nombre exacto que sale en ollama list. Escribe «IA: explica cómo organizar apuntes» en Mi equipo. Solo se envía esa pregunta con el espacio libre, el tema y la meta al servicio de bucle local 127.0.0.1:11434. No envía un listado del disco ni ejecuta las respuestas. La configuración y privacidad del modelo externo dependen de Ollama. Puede usar varios GB de RAM. La integración pide descargar el modelo de memoria al terminar cada respuesta. Sin modelo el diálogo por reglas continúa disponible.

## Mi equipo

Ordenix comienza en Mi equipo con el espacio libre y usado de la unidad del sistema. En el selector puedes cambiar entre discos locales fijos y unidades extraíbles con letra asignada. El inventario de instalaciones se refiere a todo el equipo. El escaneo recursivo del disco elegido usa un hilo de baja prioridad y se puede detener. En modo ligero hace pausas adicionales. El consumo de disco puede ser apreciable en unidades grandes. Para evitar un segundo análisis a la vez, detén el primero antes de iniciar una búsqueda de duplicados.

- Carpetas muestra hasta 150 subcarpetas directas por tamaño lógico acumulado. Selecciona una y pulsa Analizar carpeta para profundizar. La flecha vuelve al nivel anterior. Explorar abre la carpeta en Mis archivos. Mientras se analiza, la clasificación es parcial.
- Grandes mantiene hasta 60 archivos. Localizar abre su carpeta con el nombre como filtro. Si se trata de un archivo del sistema, déjalo en su sitio. El tamaño lógico puede diferir del espacio físico. Puede haber enlaces físicos contados varias veces, rutas inaccesibles, enlaces omitidos y archivos comprimidos o de nube. La cifra de espacio libre procede de la unidad.
- Apps lee los registros de desinstalación de usuario y equipo. Juegos combina entradas de Steam, Epic y rutas reconocidas. Se leen manifiestos locales en ubicaciones conocidas. La lista no cubre necesariamente la Microsoft Store, todas las bibliotecas ni instalaciones portátiles. Los tamaños son aproximados. Sin dato significa que no hay un valor fiable disponible. Al confirmar, se copia el nombre y se abre Aplicaciones instaladas de Windows. Pega con Ctrl+V y comprueba la coincidencia. Para algunos juegos necesitarás su lanzador.
- Liberar da acceso a almacenamiento de Windows, programas, juegos, archivos grandes, duplicados y papelera de la carpeta de trabajo. No se ejecutan comandos de desinstalación obtenidos del registro. Ninguna sugerencia borra datos sola. Revisa las partidas y copias de seguridad antes de desinstalar. Pulsa Actualizar para comprobar el espacio después de los cambios.

## Ori

En Mi equipo, pregunta «¿Qué juego pesa más?», «¿Y el segundo?» y «¿Dónde está?». Seleccionar una fila también da contexto. «Necesito 20 GB libres» fija un objetivo total. «Quiero liberar 20 GB» fija una meta adicional respecto al espacio libre en ese instante. Las metas se interpretan en unidades binarias. «¿Cuánto me falta?» actualiza la diferencia. Ori también entiende «busca nombre» dentro de las listas detectadas. Usa reglas locales y recuerda el tema, la selección y la meta durante la sesión. No envía el historial a un servidor ni lo guarda en disco.

En Ori en carpeta puedes preguntar por PDF, nombres, duplicados y archivos antiguos de la carpeta de trabajo. Se usa Descargas o tu carpeta preferida. Limpieza compara por bloques los archivos con el mismo tamaño. La voz opcional se activa en Preferencias y usa el sintetizador de Windows a través de PowerShell, sin micrófono.

## Flujo de trabajo

- En Mis archivos combina palabras y filtros. Prueba «ext:pdf >1mb», «tipo:imagenes >90d» o «informe <10mb». El filtro de días usa la fecha de modificación. El nivel actual se pagina en 500 filas o 48 miniaturas. El modo ligero reduce a 100 filas o 24 iconos sin miniaturas. El índice de nombres de la carpeta sigue en memoria.
- Organizar presenta destinos antes de mover. Marca solo los que quieras aplicar. Sin selección ni filtro incluye los archivos válidos de la carpeta actual. En Mis reglas escribe una línea por destino, por ejemplo factura*.pdf = Contabilidad. Se prioriza la primera regla coincidente. Las categorías temáticas usan palabras en el nombre de documentos y los primeros 4 KiB de TXT, CSV y MD. Después se usan algunas firmas y extensiones. Revisa la propuesta, especialmente con programas y proyectos donde cambiar rutas puede impedir su funcionamiento.
- Más incluye renombrado en serie con prefijo y numeración, archivo por año y deshacer el último lote de movimientos de esta sesión. Actividad conserva resúmenes de hasta 50 lotes, con fecha, carpeta, acción y cantidad. Puedes borrar la lista. No es una copia de seguridad ni permite deshacer después de cerrar.
- Usa Ctrl+C, Ctrl+X y Ctrl+V entre pestañas de Ordenix. Arrastrar en la lista copia archivos. Los movimientos requieren el mismo volumen. La vista previa muestra imágenes, extractos UTF-8 o DOCX y la primera página de PDF de menos de 25 MiB si está disponible QtPdf. Utiliza archivos de confianza.
- En Más → Comparar imágenes similares se revisan hasta 500 imágenes decodificables de hasta 12 megapíxeles. La comparación estima semejanza de color y contraste. No descarta ni borra nada. Puede agrupar fotos diferentes u omitir imágenes parecidas.
- Limpieza propone revisar temporales de al menos siete días, duplicados y archivos antiguos. Verifica siempre la copia que conservas. La papelera se guarda dentro de cada carpeta en .ordenix-papelera. Vuelve a la carpeta original para restaurar. Su contenido ocupa espacio hasta eliminarlo definitivamente. El borrado permanente exige escribir ELIMINAR y no puede deshacerse. Los cambios en carpetas sincronizadas pueden propagarse.
- ZIP admite hasta 10 000 entradas y 2 GiB descomprimidos. No admite entradas cifradas, ocultas ni vinculadas. Evita operaciones simultáneas sobre los mismos archivos. Un fallo puede dejar resultados parciales. Empieza con copias de prueba.

## Verificación

Medir_RAM.bat muestra la memoria residente del proceso en tres momentos con 1.000 archivos vacíos temporales. No mide el pico ni incluye procesos separados de voz. La memoria real varía con el equipo y los archivos. Pruebas desde el entorno Python instalado con python -m unittest -v, python smoke.py y python test_ui.pyw y python prueba_equipo.py. La voz, el escritorio Windows, el renderizado PDF con Qt6 y la distribución final requieren comprobación en el equipo de destino.

## Ordenix 1.4.0

- En Mis archivos, el cálculo de tamaño lógico de las carpetas se hace en segundo plano. Incluye los archivos ocultos ordinarios. Los enlaces, rutas inaccesibles, elementos especiales, archivos de sistema y profundidades mayores de 120 niveles pueden producir una lectura incompleta. Ordenix marca los resultados parciales y bloquea el borrado de esas carpetas. Un enlace físico, un archivo comprimido o disperso y uno en la nube pueden tener un tamaño lógico diferente del espacio recuperable. Pulsa Actualizar si algo cambia. Cambiar de ubicación cancela el cálculo.
- Marca casillas de archivos y carpetas, incluso en varias páginas. Las casillas tienen prioridad sobre las filas resaltadas. Limpiar quita las marcas. Filtrar, actualizar o cambiar de carpeta reinicia la selección. Las acciones de archivo como ZIP y copiar siguen requiriendo archivos. Desde el mapa selecciona una carpeta y pulsa Marcar en archivos para revisar su ubicación.
- Papelera mueve carpetas completas dentro del mismo directorio. Restaurar no sustituye una carpeta existente. La eliminación permanente requiere escribir ELIMINAR. Comprueba el contenido antes de confirmar, incluidos archivos ocultos y papeleras anidadas. No trabajes sobre carpetas compartidas o sincronizadas en modificación. La revisión de metadatos no ofrece protección contra modificaciones simultáneas. Un bloqueo de Windows puede dejar una operación parcialmente terminada.
- Actividad muestra los seis últimos cambios de espacio libre al borrar definitivamente. El registro local conserva hasta 30 mediciones. Se guardan en settings.json las diez últimas ubicaciones analizadas y hasta 150 nombres y tamaños por ubicación para comparar crecimientos de al menos 20 % y 256 MiB. Las carpetas con lectura parcial no se comparan. Borrar historial elimina también las mediciones y comparaciones guardadas. Pregunta a Ori «¿Qué creció?».
- Servicios permite recordar metas por unidad, sin almacenar las conversaciones. Reiniciar en Ori borra la meta actual. Juegos → Modo Gaming simula una selección de juegos de todo el equipo. Los tamaños declarados pueden ser incompletos. Verifica la unidad antes de desinstalar.

## Publicación opcional del autor

El generador puede firmar Ordenix.exe y Ordenix-Setup.exe mediante SignTool en PATH si defines ORDENIX_CERT con la huella de 40 caracteres del certificado de firma instalado en el almacén personal de Windows. ORDENIX_TSA admite la URL HTTPS del servicio de sellado de tiempo RFC 3161 de tu proveedor. Sin certificado se generan binarios sin firma. No distribuyas claves privadas.

Solo cuando hayas publicado y verificado el paquete oficial en WinGet, define ORDENIX_WINGET con su identificador al ejecutar el generador gráfico. En ese paquete el usuario podrá activar la actualización al abrir desde Servicios. La instalación es interactiva. Sin identificador sigue desactivada.

