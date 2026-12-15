# Sims 4 Mod-Updater
**Published by tessmann.dev**

Ein vollautomatisierter Mod- und Custom-Content-Manager für **Die Sims 4** unter Windows. Das Tool erfasst vorhandene Mod-Ordner, sucht nach aktuellen Versionen auf Patreon, The Sims Resource (TSR), Tumblr und im Web, lädt neue Dateien herunter, entpackt Archive und legt vor jedem Austausch automatisch ein Sicherheits-Backup an.

---

## 1. Wo liegen die Sims-4-Mods?
Standardmäßig speichert Die Sims 4 alle Mods und Custom Content (CC) unter Windows im Benutzerordner:
* **Deutsch:** `C:\Users\<Benutzername>\Dokumente\Electronic Arts\Die Sims 4\Mods`
* **Englisch:** `C:\Users\<Benutzername>\Documents\Electronic Arts\The Sims 4\Mods`

Das Tool erkennt diesen Pfad automatisch. In dem Fenster **„Erfasste Mods“** werden alle Unterordner aus diesem Verzeichnis aufgelistet.

---

## 2. Vorbereitung vor dem ersten Update (Wichtig!)
Damit Plattformen wie **Patreon**, **The Sims Resource (TSR)** oder **Tumblr** keine Login-Sperren oder Download-Limits auslösen:
1. Klicke oben rechts auf **„🔑 Browser-Login (TSR / Patreon / Tumblr)“**.
2. Es öffnet sich ein eigenes Chrome-Fenster mit drei Tabs (TSR, Patreon, Tumblr).
3. Logge dich dort jeweils mit deinem kostenlosen Account ein (Haken bei *Angemeldet bleiben / Remember me* setzen).
4. Schließe das Chrome-Fenster danach wieder. Die Sitzung bleibt im lokalen `browser_profil` gespeichert.
5. Optional kannst du unter **„⚙ Patreon-Cookie“** deine `session_id` aus Chrome hinterlegen.

---

## 3. Funktionen der Oberfläche
* **Neuen Mod hinzufügen:** Trage *Creator*, *Mod-/Set-Name* und den *Anbieter* ein und klicke auf **„+ Hinzufügen“**. Das Tool legt den passenden Ordner im Sims-4-Verzeichnis an und lädt die Dateien beim nächsten Update-Lauf automatisch herunter.
* **Alle Mods updaten & installieren:** Prüft alle erfassten Ordner, lädt Updates in `Downloads_Neu`, erstellt ein vollständiges Backup unter `Backup_Alt_<Datum>` und kopiert die neuen `.package`- und `.ts4script`-Dateien in deinen Sims-4-Ordner.
* **Nur markierte Mods updaten:** Aktualisiert gezielt nur die in der Tabelle ausgewählten Zeilen (Mehrfachauswahl mit `Strg` oder `Umschalt`).
* **Markierte archivieren & Archiv verwalten:** Entfernt nicht mehr benötigte Mods sicher aus dem aktiven Spielordner und verschiebt sie in den lokalen Ordner `Archiv`. Über **„♻ Archiv verwalten / wiederherstellen“** lassen sie sich jederzeit zurückholen.
* **Manuell_Pruefen.html öffnen:** Zeigt eine klickbare Übersicht aller Mods, die aus technischen Gründen (z. B. Paywall, Sammelordner ohne konkreten Titel oder Script-Mods wie MCCC / WickedWhims) manuell geprüft werden sollten.

---

## 4. Wichtige Hinweise für Die Sims 4
* **Spiel vorher schließen:** Starte den Updater nur, wenn Die Sims 4 nicht läuft, da geöffnete `.package`-Dateien von Windows gesperrt werden.
* **Script-Mods aktivieren:** Nach einem großen Spiel-Update deaktiviert Die Sims 4 oft benutzerdefinierte Inhalte. Aktiviere in den Spieloptionen unter *Sonstiges* wieder **„Benutzerdefinierte Inhalte und Mods aktivieren“** sowie **„Script-Mods erlaubt“**.
* **Datenschutz (GitHub):** Deine persönlichen Login-Daten liegen ausschließlich lokal in `config.json` und `browser_profil/` und sind über `.gitignore` vom Upload ausgeschlossen.
