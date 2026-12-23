#define Ver "1.4.0"
[Setup]
AppId=Ordenix.Desktop
AppName=Ordenix
AppVersion={#Ver}
AppPublisher=Ordenix
VersionInfoVersion={#Ver}.0
DefaultDirName={localappdata}\Programs\Ordenix
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
WizardStyle=modern
WizardImageFile=Portada.bmp
WizardSmallImageFile=Marca.bmp
DisableWelcomePage=no
DisableDirPage=yes
DisableReadyPage=yes
DisableFinishedPage=no
ShowLanguageDialog=no
UsePreviousTasks=yes
UninstallDisplayName=Ordenix
VersionInfoDescription=Asistente de instalación de Ordenix
OutputDir=Instalador
OutputBaseFilename=Ordenix-Setup
SetupIconFile=Ordenix.ico
UninstallDisplayIcon={app}\Ordenix.exe
Compression=lzma2
SolidCompression=yes
CloseApplications=yes
RestartApplications=no
ArchitecturesAllowed=x64compatible
[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"
[Messages]
WelcomeLabel1=Instalar Ordenix {#Ver}
WelcomeLabel2=Explora tus archivos, descubre qué ocupa espacio y revisa duplicados con Ori.%n%nEste asistente incluye la aplicación y sus componentes básicos para Windows de 64 bits. No necesitas instalar Python ni crear una cuenta.%n%nSe instalará solo en tu perfil. La voz y los modelos de IA son opcionales.
SelectTasksLabel2=Elige cómo quieres acceder a Ordenix. Siempre estará disponible en el menú Inicio.
FinishedHeadingLabel=Ordenix está listo
FinishedLabel=Ya puedes abrir Ordenix. En la bienvenida podrás elegir el tema y decidir si quieres analizar el disco al iniciar.

[Tasks]
Name: "desktopicon"; Description: "Crear un acceso directo en el escritorio"; Flags: unchecked
Name: "foldermenu"; Description: "Añadir Abrir con Ordenix al menú contextual de carpetas"; Flags: unchecked
[Files]
#ifdef Portable
Source: "Portable\Ordenix\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
#else
Source: "Salida\Ordenix.exe"; DestDir: "{app}"; Flags: ignoreversion
#endif
Source: "GUIA.txt"; DestDir: "{app}"; Flags: ignoreversion
[Icons]
Name: "{userprograms}\Ordenix"; Filename: "{app}\Ordenix.exe"
Name: "{userdesktop}\Ordenix"; Filename: "{app}\Ordenix.exe"; Tasks: desktopicon
[Registry]
Root: HKCU; Subkey: "Software\Classes\Directory\shell\Ordenix"; ValueType: string; ValueName: ""; ValueData: "Abrir con Ordenix"; Flags: uninsdeletekey; Tasks: foldermenu
Root: HKCU; Subkey: "Software\Classes\Directory\shell\Ordenix"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\Ordenix.exe"; Tasks: foldermenu
Root: HKCU; Subkey: "Software\Classes\Directory\shell\Ordenix\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Ordenix.exe"" --folder ""%1"""; Tasks: foldermenu
[Run]
Filename: "{app}\Ordenix.exe"; Description: "Abrir Ordenix"; Flags: nowait postinstall skipifsilent
