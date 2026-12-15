[Setup]
AppName=Sims 4 Mod-Updater
AppVersion=1.0.0
AppPublisher=tessmann.dev
AppPublisherURL=https://tessmann.dev
DefaultDirName={autopf}\Sims 4 Mod-Updater
DefaultGroupName=Sims 4 Mod-Updater
OutputDir=C:\Sims4Updater\Release
OutputBaseFilename=Sims4_Mod_Updater_Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest

[Languages]
Name: "german"; MessagesFile: "compiler:Languages\German.isl"

[Tasks]
Name: "desktopicon"; Description: "Desktop-Verknüpfung erstellen"; GroupDescription: "Zusätzliche Symbole:"

[Files]
Source: "C:\Sims4Updater\dist\Sims4_Mod_Updater\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Sims 4 Mod-Updater"; Filename: "{app}\Sims4_Mod_Updater.exe"
Name: "{group}\Deinstallieren"; Filename: "{uninstallexe}"
Name: "{autodesktop}\Sims 4 Mod-Updater"; Filename: "{app}\Sims4_Mod_Updater.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Sims4_Mod_Updater.exe"; Description: "Sims 4 Mod-Updater jetzt starten"; Flags: nowait postinstall skipifsilent
