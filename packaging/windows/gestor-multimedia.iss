; Instalador de Windows (Inno Setup 6). Lo construye el workflow Release:
;
;   pyinstaller --noconfirm packaging/gestor-multimedia.spec
;   iscc /DVersion=1.2.3 packaging\windows\gestor-multimedia.iss
;
; Se instala para el usuario actual, sin permisos de administrador. La app se actualiza descargando
; este mismo instalador y ejecutándolo con /SILENT.

#ifndef Version
  #define Version "0.0.0"
#endif
#define Dist "..\..\dist\Gestor multimedia"
#define AppExe "Gestor multimedia.exe"

[Setup]
AppId={{6C2B9E41-7A3D-4F58-9B1E-0D4C8A2F7E63}
AppName=Gestor multimedia
AppVersion={#Version}
AppPublisher=Jordi-N
AppPublisherURL=https://github.com/Jordi-N/Compresor-de-video
AppSupportURL=https://github.com/Jordi-N/Compresor-de-video/issues
VersionInfoVersion={#Version}
LicenseFile=..\..\LICENSE
DefaultDirName={autopf}\Gestor multimedia
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\..\dist
OutputBaseFilename=gestor-multimedia-{#Version}-windows-x64-setup
SetupIconFile=..\..\assets\icon.ico
UninstallDisplayIcon={app}\{#AppExe}
; Cierra la app si está abierta al actualizar; si no, copiar archivos en uso falla.
CloseApplications=yes
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
; nombre de los accesos directos según el idioma del instalador
es.AppTitle=Gestor multimedia
en.AppTitle=Media Manager

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "{#Dist}\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
Source: "..\..\README.md"; DestDir: "{app}"
Source: "..\..\README-es_ES.md"; DestDir: "{app}"

[InstallDelete]
; versiones anteriores: que no queden módulos viejos mezclados con los nuevos
Type: filesandordirs; Name: "{app}\_internal"
; si se reinstala en otro idioma, que no quede el acceso directo con el nombre anterior
Type: files; Name: "{autoprograms}\Media Manager.lnk"; Languages: es
Type: files; Name: "{autodesktop}\Media Manager.lnk"; Languages: es
Type: files; Name: "{autoprograms}\Gestor multimedia.lnk"; Languages: en
Type: files; Name: "{autodesktop}\Gestor multimedia.lnk"; Languages: en

[Icons]
Name: "{autoprograms}\{cm:AppTitle}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{cm:AppTitle}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{cm:AppTitle}}"; Flags: nowait postinstall skipifsilent
; Actualización desde la app (/SILENT): vuelve a abrirla al terminar.
Filename: "{app}\{#AppExe}"; Flags: nowait; Check: WizardSilent
