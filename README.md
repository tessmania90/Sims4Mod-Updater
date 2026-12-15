# Sims 4 Mod-Updater
**Published by [tessmann.dev](https://tessmann.dev)**

![Sims 4 Mod-Updater GUI](assets/preview.png)

[🇬🇧 English Version](#english) | [🇩🇪 Deutsche Version](#deutsch)

---

<a name="english"></a>
## 🇬🇧 English Documentation

An automated GUI Mod & Custom Content Manager for **The Sims 4** on Windows. The tool scans existing mod folders, searches for updates across Patreon, The Sims Resource (TSR), Tumblr, and the web, downloads new files, extracts archives, and creates automatic safety backups before replacing anything.

### 1. Download & Installation
1. Download **`Sims4_Mod_Updater_Setup.exe`** from the [**Latest Release**](https://github.com/tessmania90/Sims4Mod-Updater/releases/latest).
2. Run the Windows installer (no separate Python or browser driver setup required).
3. Launch **Sims 4 Mod-Updater** from your Start Menu or Desktop.

### 2. Where are The Sims 4 Mods stored?
By default, The Sims 4 stores all mods and Custom Content (CC) inside your user profile:
* **English:** `C:\Users\<Username>\Documents\Electronic Arts\The Sims 4\Mods`
* **German:** `C:\Users\<Username>\Dokumente\Electronic Arts\Die Sims 4\Mods`

The application detects this directory automatically and lists all subfolders inside the **Erfasste Mods** table.

### 3. Setup Before Your First Update (Recommended)
To prevent login walls or anonymous download limits on **Patreon**, **The Sims Resource (TSR)**, or **Tumblr**:
1. Click **🔑 Browser-Login (TSR / Patreon / Tumblr)** in the top right toolbar.
2. A dedicated Chrome window opens with three tabs (TSR, Patreon, Tumblr).
3. Sign in to your free accounts (check *Remember me*).
4. Close the Chrome window afterwards. Your session stays saved in the local `browser_profil` folder.
5. Optionally, click **⚙ Patreon-Cookie** to store your Patreon `session_id` locally in `config.json`.

### 4. Key Features
* **Add New Mods:** Enter *Creator*, *Mod/Set Name*, and *Platform*, then click **+ Hinzufügen**. The tool creates the properly formatted folder in your Sims 4 `Mods` directory and fetches the files on the next run.
* **Update & Install All Mods:** Scans all listed folders, downloads updates into `Downloads_Neu`, creates a timestamped backup (`Backup_Alt_<Date>`), and extracts `.package` and `.ts4script` files into your game folder.
* **Update Selected Mods Only:** Select specific rows (`Ctrl` or `Shift` + click) to update only those items.
* **Built-In Mod Archive:** Move unused mods out of your active game folder into the local `Archiv` directory and restore them anytime via **♻ Archiv verwalten / wiederherstellen**.
* **Manual Review Report (`Manuell_Pruefen.html`):** Generates a clickable HTML overview for paywalled posts, collection folders without specific titles, or major script mods (such as MCCC or WickedWhims).

### 5. Important Notes for The Sims 4
* **Close the game first:** Run the updater only while The Sims 4 is closed so Windows does not lock active `.package` files.
* **Re-enable Script Mods:** After official game patches, The Sims 4 disables custom content by default. Re-enable **Enable Custom Content and Mods** and **Script Mods Allowed** in *Game Options → Other*.
* **Privacy:** Personal login sessions and cookies remain strictly local in `config.json` and `browser_profil/` (excluded via `.gitignore`).

---

<a name="deutsch"></a>
## 🇩🇪 Deutsche Dokumentation

Ein vollautomatisierter Mod- und Custom-Content-Manager für **Die Sims 4** unter Windows. Das Tool erfasst vorhandene Mod-Ordner, sucht nach aktuellen Versionen auf Patreon, The Sims Resource (TSR), Tumblr und im Web, lädt neue Dateien herunter, entpackt Archive und legt vor jedem Austausch automatisch ein Sicherheits-Backup an.

### 1. Download & Installation
1. Lade die **`Sims4_Mod_Updater_Setup.exe`** aus dem [**aktuellen Release**](https://github.com/tessmania90/Sims4Mod-Updater/releases/latest) herunter.
2. Führe das Windows-Setup aus (keine separate Python-Installation notwendig).
3. Starte den **Sims 4 Mod-Updater** über das Startmenü oder das Desktop-Symbol.

### 2. Wo liegen die Sims-4-Mods?
Standardmäßig speichert Die Sims 4 alle Mods und Custom Content (CC) unter Windows im Benutzerordner:
* **Deutsch:** `C:\Users\<Benutzername>\Dokumente\Electronic Arts\Die Sims 4\Mods`
* **Englisch:** `C:\Users\<Benutzername>\Documents\Electronic Arts\The Sims 4\Mods`

Das Tool erkennt diesen Pfad automatisch und listet alle Unterordner in der Tabelle **Erfasste Mods** auf.

### 3. Vorbereitung vor dem ersten Update (Wichtig!)
Damit Plattformen wie **Patreon**, **The Sims Resource (TSR)** oder **Tumblr** keine Login-Sperren oder Download-Limits auslösen:
1. Klicke oben rechts auf **🔑 Browser-Login (TSR / Patreon / Tumblr)**.
2. Es öffnet sich ein eigenes Chrome-Fenster mit drei Tabs (TSR, Patreon, Tumblr).
3. Logge dich dort jeweils mit deinem kostenlosen Account ein (Haken bei *Angemeldet bleiben / Remember me* setzen).
4. Schließe das Chrome-Fenster danach wieder. Die Sitzung bleibt im lokalen `browser_profil` gespeichert.
5. Optional kannst du unter **⚙ Patreon-Cookie** deine `session_id` aus Chrome lokal in `config.json` hinterlegen.

### 4. Funktionen der Oberfläche
* **Neuen Mod hinzufügen:** Trage *Creator*, *Mod-/Set-Name* und den *Anbieter* ein und klicke auf **+ Hinzufügen**. Das Tool legt den passenden Ordner im Sims-4-Verzeichnis an und lädt die Dateien beim nächsten Update-Lauf automatisch herunter.
* **Alle Mods updaten & installieren:** Prüft alle erfassten Ordner, lädt Updates in `Downloads_Neu`, erstellt ein vollständiges Backup unter `Backup_Alt_<Datum>` und kopiert die neuen `.package`- und `.ts4script`-Dateien in deinen Sims-4-Ordner.
* **Nur markierte Mods updaten:** Aktualisiert gezielt nur die in der Tabelle ausgewählten Zeilen (Mehrfachauswahl mit `Strg` oder `Umschalt`).
* **Markierte archivieren & Archiv verwalten:** Entfernt nicht mehr benötigte Mods sicher aus dem aktiven Spielordner und verschiebt sie in den lokalen Ordner `Archiv`. Über **♻ Archiv verwalten / wiederherstellen** lassen sie sich jederzeit zurückholen.
* **Manuell_Pruefen.html öffnen:** Zeigt eine klickbare Übersicht aller Mods, die aus technischen Gründen (z. B. Paywall, Sammelordner ohne konkreten Titel oder Script-Mods wie MCCC / WickedWhims) manuell geprüft werden sollten.

### 5. Wichtige Hinweise für Die Sims 4
* **Spiel vorher schließen:** Starte den Updater nur, wenn Die Sims 4 nicht läuft, da geöffnete `.package`-Dateien von Windows gesperrt werden.
* **Script-Mods aktivieren:** Nach einem großen Spiel-Update deaktiviert Die Sims 4 oft benutzerdefinierte Inhalte. Aktiviere in den Spieloptionen unter *Sonstiges* wieder **Benutzerdefinierte Inhalte und Mods aktivieren** sowie **Script-Mods erlaubt**.
* **Datenschutz:** Deine persönlichen Login-Daten liegen ausschließlich lokal in `config.json` und `browser_profil/` und sind über `.gitignore` vom Upload ausgeschlossen.
