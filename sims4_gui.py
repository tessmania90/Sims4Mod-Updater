import contextlib
import csv
import io
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox, simpledialog, ttk

import apply_updates
import export_mods
import update_mods


def ermittle_daten_ordner():
    """Nutzt im installierten Zustand (Program Files) ein beschreibbares AppData-Verzeichnis."""
    if getattr(sys, "frozen", False):
        basis = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "Sims4ModUpdater")
        os.makedirs(basis, exist_ok=True)
        return basis
    return os.path.abspath(".")


def ermittle_programm_ordner():
    if getattr(sys, "frozen", False):
        return getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    return os.path.abspath(".")


def ermittle_sims4_mods_ordner():
    home = os.path.expanduser("~")
    kandidaten = [
        os.path.join(home, "Documents", "Electronic Arts", "Die Sims 4", "Mods"),
        os.path.join(home, "Dokumente", "Electronic Arts", "Die Sims 4", "Mods"),
        os.path.join(home, "Documents", "Electronic Arts", "The Sims 4", "Mods"),
        os.path.join(home, "OneDrive", "Documents", "Electronic Arts", "Die Sims 4", "Mods"),
        os.path.join(home, "OneDrive", "Dokumente", "Electronic Arts", "Die Sims 4", "Mods"),
    ]
    for pfad in kandidaten:
        if os.path.exists(pfad):
            return pfad
    os.makedirs(kandidaten[0], exist_ok=True)
    return kandidaten[0]


DATEN_ORDNER = ermittle_daten_ordner()
os.chdir(DATEN_ORDNER)

SIMS_MODS_ORDNER = ermittle_sims4_mods_ordner()
CSV_DATEI = os.path.join(DATEN_ORDNER, "mods_export.csv")
REPORT_DATEI = os.path.join(DATEN_ORDNER, "Manuell_Pruefen.html")
ARCHIV_ORDNER = os.path.join(DATEN_ORDNER, "Archiv")
PROFIL_ORDNER = os.path.join(DATEN_ORDNER, "browser_profil")
CONFIG_DATEI = os.path.join(DATEN_ORDNER, "config.json")
README_DATEI = os.path.join(ermittle_programm_ordner(), "README.md")

os.makedirs(ARCHIV_ORDNER, exist_ok=True)


def lade_config():
    if os.path.exists(CONFIG_DATEI):
        try:
            with open(CONFIG_DATEI, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"patreon_session_id": ""}


def speichere_config(cfg):
    with open(CONFIG_DATEI, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)


class LogStream(io.TextIOBase):
    """Leitet print()-Ausgaben der Module live in das GUI-Logfenster um."""

    def __init__(self, callback, abbruch_flag):
        self.callback = callback
        self.abbruch_flag = abbruch_flag
        self._puffer = ""

    def write(self, text):
        if self.abbruch_flag():
            raise KeyboardInterrupt("Vorgang vom Benutzer abgebrochen.")
        self._puffer += text
        while "\n" in self._puffer:
            zeile, self._puffer = self._puffer.split("\n", 1)
            self.callback(zeile)
        return len(text)

    def flush(self):
        if self._puffer:
            self.callback(self._puffer)
            self._puffer = ""


class Sims4UpdaterGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Sims 4 Mod-Updater — tessmann.dev")
        self.root.geometry("1200x810")
        self.root.minsize(1000, 680)

        self.alle_eintraege = []
        self.laeuft_gerade = False
        self.abbruch_angefordert = False
        self.config = lade_config()

        self._baue_ui()
        self.lade_mods_aus_verzeichnis()

    def _baue_ui(self):
        # --- Oberer Bereich: Neuen Mod hinzufügen & Browser-Login ---
        add_frame = ttk.LabelFrame(self.root, text="Neuen Mod / CC zum Verzeichnis hinzufügen", padding=10)
        add_frame.pack(fill="x", padx=12, pady=(10, 6))

        ttk.Label(add_frame, text="Creator:").grid(row=0, column=0, padx=(0, 5), sticky="w")
        self.creator_var = tk.StringVar()
        ttk.Entry(add_frame, textvariable=self.creator_var, width=18).grid(row=0, column=1, padx=(0, 8))

        ttk.Label(add_frame, text="Mod- / Set-Name:").grid(row=0, column=2, padx=(0, 5), sticky="w")
        self.modname_var = tk.StringVar()
        ttk.Entry(add_frame, textvariable=self.modname_var, width=25).grid(row=0, column=3, padx=(0, 8))

        ttk.Label(add_frame, text="Anbieter:").grid(row=0, column=4, padx=(0, 5), sticky="w")
        self.anbieter_var = tk.StringVar(value="Patreon")
        anbieter_cb = ttk.Combobox(
            add_frame,
            textvariable=self.anbieter_var,
            values=["Patreon", "TSR", "Tumblr", "CurseForge", "Unbekannt"],
            state="readonly",
            width=12,
        )
        anbieter_cb.grid(row=0, column=5, padx=(0, 8))

        ttk.Button(add_frame, text="+ Hinzufügen", command=self.mod_hinzufuegen).grid(row=0, column=6, padx=(0, 14))
        ttk.Button(
            add_frame,
            text="🔑 Browser-Login (TSR / Patreon / Tumblr)",
            command=self.oeffne_login_browser,
        ).grid(row=0, column=7, padx=(0, 6))
        ttk.Button(add_frame, text="⚙ Patreon-Cookie", command=self.cookie_dialog).grid(row=0, column=8, padx=(0, 6))
        ttk.Button(add_frame, text="❓ Hilfe & Readme", command=self.oeffne_hilfe_fenster).grid(row=0, column=9)

        # --- Mittlerer Bereich: Filter, Archiv-Buttons & Mod-Liste ---
        list_frame = ttk.LabelFrame(self.root, text=f"Erfasste Mods ({SIMS_MODS_ORDNER})", padding=10)
        list_frame.pack(fill="both", expand=True, padx=12, pady=6)

        filter_bar = ttk.Frame(list_frame)
        filter_bar.pack(fill="x", pady=(0, 6))

        ttk.Label(filter_bar, text="Filter:").pack(side="left", padx=(0, 6))
        self.filter_var = tk.StringVar()
        self.filter_var.trace_add("write", lambda *_: self.tabelle_aktualisieren())
        ttk.Entry(filter_bar, textvariable=self.filter_var, width=32).pack(side="left", padx=(0, 12))

        self.anzahl_label = ttk.Label(filter_bar, text="0 Mods")
        self.anzahl_label.pack(side="left")

        ttk.Button(filter_bar, text="Liste neu einlesen", command=self.lade_mods_aus_verzeichnis).pack(side="right")
        ttk.Button(filter_bar, text="♻ Archiv verwalten / wiederherstellen", command=self.oeffne_archiv_fenster).pack(
            side="right", padx=(0, 8)
        )
        ttk.Button(filter_bar, text="🗑 Markierte archivieren", command=self.markierte_archivieren).pack(
            side="right", padx=(0, 8)
        )

        columns = ("ordner", "plattform", "suchbegriff")
        self.tree = ttk.Treeview(list_frame, columns=columns, show="headings", selectmode="extended")
        self.tree.heading("ordner", text="Ordnername im Sims-4-Verzeichnis")
        self.tree.heading("plattform", text="Anbieter")
        self.tree.heading("suchbegriff", text="Erkannter Suchbegriff")

        self.tree.column("ordner", width=520)
        self.tree.column("plattform", width=110, anchor="center")
        self.tree.column("suchbegriff", width=460)

        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # --- Aktionsleiste ---
        btn_frame = ttk.Frame(self.root, padding=(12, 4))
        btn_frame.pack(fill="x")

        self.btn_alle = ttk.Button(
            btn_frame,
            text="▶ Alle Mods updaten & installieren",
            command=lambda: self.starte_update_pipeline(nur_auswahl=False),
        )
        self.btn_alle.pack(side="left", padx=(0, 8))

        self.btn_auswahl = ttk.Button(
            btn_frame,
            text="▶ Nur markierte Mods updaten",
            command=lambda: self.starte_update_pipeline(nur_auswahl=True),
        )
        self.btn_auswahl.pack(side="left", padx=(0, 8))

        self.btn_stop = tk.Button(
            btn_frame,
            text="⏹ Stop",
            bg="#b91c1c",
            fg="white",
            activebackground="#991b1b",
            activeforeground="white",
            relief="raised",
            padx=12,
            pady=2,
            state="disabled",
            command=self.stoppe_vorgang,
        )
        self.btn_stop.pack(side="left", padx=(0, 8))

        ttk.Button(btn_frame, text="Manuell_Pruefen.html öffnen", command=self.oeffne_report).pack(side="right")
        ttk.Button(btn_frame, text="Log exportieren (.txt)", command=self.exportiere_log).pack(side="right", padx=(0, 8))

        # --- Unterer Bereich: Live-Log ---
        log_frame = ttk.LabelFrame(self.root, text="Live-Log (inkl. Fehlerdetails)", padding=8)
        log_frame.pack(fill="both", expand=False, padx=12, pady=(4, 4))

        self.log_text = tk.Text(
            log_frame,
            height=12,
            bg="#1e1e1e",
            fg="#d4d4d4",
            font=("Consolas", 9),
            state="disabled",
            wrap="word",
        )
        self.log_text.tag_configure("error", foreground="#f87171")
        self.log_text.tag_configure("ok", foreground="#4ade80")
        self.log_text.tag_configure("info", foreground="#60a5fa")

        log_scroll = ttk.Scrollbar(log_frame, orient="vertical", command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=log_scroll.set)

        self.log_text.pack(side="left", fill="both", expand=True)
        log_scroll.pack(side="right", fill="y")

        # --- Fußzeile ---
        footer = ttk.Frame(self.root, padding=(12, 2, 12, 8))
        footer.pack(fill="x")
        ttk.Label(
            footer,
            text="Published by tessmann.dev",
            foreground="#6b7280",
            font=("Segoe UI", 9, "bold"),
        ).pack(side="right")

    def log(self, nachricht):
        def _append():
            self.log_text.configure(state="normal")
            tag = None
            if "[FEHLER" in nachricht or "ABGEBROCHEN" in nachricht:
                tag = "error"
            elif "Heruntergeladen:" in nachricht or "[Update]" in nachricht or "FERTIG!" in nachricht:
                tag = "ok"
            elif "[Archiv]" in nachricht or "[Wiederhergestellt]" in nachricht or "[Browser-Login]" in nachricht:
                tag = "info"
            if tag:
                self.log_text.insert("end", nachricht + "\n", tag)
            else:
                self.log_text.insert("end", nachricht + "\n")
            self.log_text.see("end")
            self.log_text.configure(state="disabled")

        self.root.after(0, _append)

    def oeffne_hilfe_fenster(self):
        win = tk.Toplevel(self.root)
        win.title("Hilfe & Readme — Sims 4 Mod-Updater")
        win.geometry("780x580")
        win.transient(self.root)

        frame = ttk.Frame(win, padding=12)
        frame.pack(fill="both", expand=True)

        txt = tk.Text(frame, wrap="word", font=("Segoe UI", 10), padx=12, pady=12, bg="#ffffff", fg="#1f2937")
        sb = ttk.Scrollbar(frame, orient="vertical", command=txt.yview)
        txt.configure(yscrollcommand=sb.set)
        txt.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        if os.path.exists(README_DATEI):
            with open(README_DATEI, "r", encoding="utf-8") as f:
                inhalt = f.read()
        else:
            inhalt = (
                "Sims 4 Mod-Updater (Published by tessmann.dev)\n\n"
                f"Erkannter Sims-4-Mods-Ordner:\n{SIMS_MODS_ORDNER}\n\n"
                "Bitte logge dich vor dem ersten Update über 'Browser-Login (TSR / Patreon / Tumblr)' ein."
            )

        txt.insert("1.0", inhalt)
        txt.configure(state="disabled")

        btn_bar = ttk.Frame(win, padding=(12, 0, 12, 12))
        btn_bar.pack(fill="x")
        ttk.Button(btn_bar, text="Sims-4-Mods-Ordner im Explorer öffnen", command=lambda: os.startfile(SIMS_MODS_ORDNER)).pack(side="left")
        ttk.Button(btn_bar, text="Schließen", command=win.destroy).pack(side="right")

    def cookie_dialog(self):
        aktuell = self.config.get("patreon_session_id", "")
        neuer_wert = simpledialog.askstring(
            "Patreon session_id hinterlegen",
            "Füge hier deinen Patreon 'session_id'-Cookie ein (wird lokal in config.json gespeichert):",
            initialvalue=aktuell,
            parent=self.root,
        )
        if neuer_wert is not None:
            self.config["patreon_session_id"] = neuer_wert.strip()
            speichere_config(self.config)
            update_mods.PATREON_SESSION_ID = neuer_wert.strip()
            self.log("[Config] Patreon session_id wurde lokal in config.json gespeichert.")

    def oeffne_login_browser(self):
        if self.laeuft_gerade:
            messagebox.showinfo("Läuft gerade", "Bitte warte, bis der aktuelle Durchlauf beendet oder gestoppt ist.")
            return

        chrome_pfade = [
            os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
            os.path.expandvars(r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"),
            os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe"),
        ]
        chrome_exe = next((p for p in chrome_pfade if os.path.exists(p)), None)
        if not chrome_exe:
            messagebox.showerror("Chrome nicht gefunden", "Google Chrome konnte nicht unter Standardpfaden gefunden werden.")
            return

        os.makedirs(PROFIL_ORDNER, exist_ok=True)
        subprocess.Popen([
            chrome_exe,
            f"--user-data-dir={PROFIL_ORDNER}",
            "https://www.thesimsresource.com/account/login",
            "https://www.patreon.com/login",
            "https://www.tumblr.com/login",
        ])
        self.log("[Browser-Login] Chrome mit Updater-Profil geöffnet (TSR, Patreon & Tumblr). Bitte überall einloggen und Browser danach schließen.")

    def markierte_archivieren(self):
        if self.laeuft_gerade:
            messagebox.showinfo("Läuft gerade", "Bitte stoppe zuerst den laufenden Vorgang.")
            return

        auswahl = self.tree.selection()
        if not auswahl:
            messagebox.showinfo("Keine Auswahl", "Bitte markiere zuerst einen oder mehrere Mods in der Liste.")
            return

        ordner_liste = [self.tree.item(item_id)["values"][0] for item_id in auswahl]
        if not messagebox.askyesno(
            "Mods archivieren",
            f"Sollen {len(ordner_liste)} Mod-Ordner aus dem Sims-4-Verzeichnis entfernt und ins Archiv verschoben werden?\n\n"
            f"Ziel: {ARCHIV_ORDNER}",
        ):
            return

        zeitstempel = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        verschoben = 0
        for ordner in ordner_liste:
            quelle = os.path.join(SIMS_MODS_ORDNER, ordner)
            if os.path.exists(quelle):
                ziel = os.path.join(ARCHIV_ORDNER, f"{zeitstempel}__{ordner}")
                try:
                    shutil.move(quelle, ziel)
                    self.log(f"[Archiv] Verschoben nach Archiv: {ordner}")
                    verschoben += 1
                except Exception as e:
                    self.log(f"[FEHLER] Konnte '{ordner}' nicht verschieben: {e}")

        if verschoben > 0:
            self.lade_mods_aus_verzeichnis()

    def oeffne_archiv_fenster(self):
        win = tk.Toplevel(self.root)
        win.title("Archivierte Mods verwalten")
        win.geometry("820x460")
        win.transient(self.root)

        ttk.Label(win, text=f"Archiv-Verzeichnis: {ARCHIV_ORDNER}", padding=(10, 8)).pack(anchor="w")

        frame = ttk.Frame(win, padding=(10, 0, 10, 10))
        frame.pack(fill="both", expand=True)

        cols = ("datum", "modname", "ordner_intern")
        arch_tree = ttk.Treeview(frame, columns=cols, show="headings", selectmode="extended")
        arch_tree.heading("datum", text="Archiviert am")
        arch_tree.heading("modname", text="Mod-Ordner")
        arch_tree.column("datum", width=160, anchor="center")
        arch_tree.column("modname", width=600)
        arch_tree.column("ordner_intern", width=0, stretch=False)

        sb = ttk.Scrollbar(frame, orient="vertical", command=arch_tree.yview)
        arch_tree.configure(yscrollcommand=sb.set)
        arch_tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        def lade_archiv_liste():
            for i in arch_tree.get_children():
                arch_tree.delete(i)
            if not os.path.exists(ARCHIV_ORDNER):
                return
            for name in sorted(os.listdir(ARCHIV_ORDNER), reverse=True):
                pfad = os.path.join(ARCHIV_ORDNER, name)
                if not os.path.isdir(pfad):
                    continue
                if "__" in name:
                    datum_teil, mod_teil = name.split("__", 1)
                else:
                    datum_teil, mod_teil = "-", name
                arch_tree.insert("", "end", values=(datum_teil, mod_teil, name))

        def wiederherstellen():
            sel = arch_tree.selection()
            if not sel:
                return
            for item_id in sel:
                _, mod_teil, intern_name = arch_tree.item(item_id)["values"]
                quelle = os.path.join(ARCHIV_ORDNER, intern_name)
                ziel = os.path.join(SIMS_MODS_ORDNER, mod_teil)
                if os.path.exists(ziel):
                    messagebox.showwarning(
                        "Bereits vorhanden",
                        f"Im Sims-4-Mods-Ordner existiert bereits ein Ordner namens:\n{mod_teil}",
                        parent=win,
                    )
                    continue
                try:
                    shutil.move(quelle, ziel)
                    self.log(f"[Wiederhergestellt] {mod_teil}")
                except Exception as e:
                    messagebox.showerror("Fehler", f"Wiederherstellung fehlgeschlagen:\n{e}", parent=win)
            lade_archiv_liste()
            self.lade_mods_aus_verzeichnis()

        def endgueltig_loeschen():
            sel = arch_tree.selection()
            if not sel:
                return
            if not messagebox.askyesno(
                "Endgültig löschen",
                f"Sollen {len(sel)} archivierte Mod-Ordner dauerhaft von der Festplatte gelöscht werden?",
                parent=win,
            ):
                return
            for item_id in sel:
                _, _, intern_name = arch_tree.item(item_id)["values"]
                shutil.rmtree(os.path.join(ARCHIV_ORDNER, intern_name), ignore_errors=True)
            lade_archiv_liste()

        btn_bar = ttk.Frame(win, padding=(10, 0, 10, 10))
        btn_bar.pack(fill="x")
        ttk.Button(btn_bar, text="♻ Markierte in Sims 4 wiederherstellen", command=wiederherstellen).pack(side="left", padx=(0, 8))
        ttk.Button(btn_bar, text="Endgültig löschen", command=endgueltig_loeschen).pack(side="left")
        ttk.Button(btn_bar, text="Schließen", command=win.destroy).pack(side="right")

        lade_archiv_liste()

    def exportiere_log(self):
        inhalt = self.log_text.get("1.0", "end").strip()
        if not inhalt:
            messagebox.showinfo("Log leer", "Es sind noch keine Log-Einträge zum Exportieren vorhanden.")
            return

        standard_name = f"Sims4_Updater_Log_{datetime.now().strftime('%Y-%m-%d_%H-%M')}.txt"
        datei_pfad = filedialog.asksaveasfilename(
            title="Live-Log exportieren",
            initialdir=DATEN_ORDNER,
            initialfile=standard_name,
            defaultextension=".txt",
            filetypes=[("Textdatei (*.txt)", "*.txt"), ("Alle Dateien", "*.*")],
        )
        if datei_pfad:
            with open(datei_pfad, "w", encoding="utf-8") as f:
                f.write(inhalt + "\n")
            messagebox.showinfo("Export erfolgreich", f"Log wurde gespeichert unter:\n{datei_pfad}")

    def stoppe_vorgang(self):
        if not self.laeuft_gerade:
            return
        self.abbruch_angefordert = True
        self.btn_stop.configure(state="disabled")
        self.log("\n[STOP] Abbruch durch Benutzer angefordert – stoppe nach aktuellem Schritt...")

    def lade_mods_aus_verzeichnis(self):
        with contextlib.redirect_stdout(io.StringIO()):
            export_mods.main()

        self.alle_eintraege = []
        if os.path.exists(CSV_DATEI):
            with open(CSV_DATEI, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f, delimiter=";")
                for row in reader:
                    self.alle_eintraege.append(row)

        self.tabelle_aktualisieren()

    def tabelle_aktualisieren(self):
        suchfilter = self.filter_var.get().strip().lower()
        for item in self.tree.get_children():
            self.tree.delete(item)

        gefiltert = [
            e
            for e in self.alle_eintraege
            if not suchfilter
            or suchfilter in e["OrdnerName"].lower()
            or suchfilter in e["Plattform"].lower()
            or suchfilter in e["Suchbegriff"].lower()
        ]

        for e in gefiltert:
            self.tree.insert("", "end", values=(e["OrdnerName"], e["Plattform"], e["Suchbegriff"]))

        self.anzahl_label.config(text=f"{len(gefiltert)} von {len(self.alle_eintraege)} Mods")

    def mod_hinzufuegen(self):
        creator = self.creator_var.get().strip()
        modname = self.modname_var.get().strip()
        anbieter = self.anbieter_var.get().strip()

        if not creator or not modname:
            messagebox.showwarning("Fehlende Eingabe", "Bitte Creator und Mod-Name ausfüllen.")
            return

        if anbieter in ("Patreon", "TSR", "Tumblr", "CurseForge"):
            ordner_name = f"{creator} - {anbieter} - {modname}"
        else:
            ordner_name = f"{creator} - {modname}"

        ordner_name = re.sub(r'[<>:"/\\|?*]', "_", ordner_name)
        ziel_pfad = os.path.join(SIMS_MODS_ORDNER, ordner_name)

        try:
            os.makedirs(ziel_pfad, exist_ok=True)
            self.creator_var.set("")
            self.modname_var.set("")
            self.log(f"[Neu angelegt] {ordner_name}")
            self.lade_mods_aus_verzeichnis()
        except Exception as e:
            messagebox.showerror("Fehler", f"Ordner konnte nicht erstellt werden:\n{e}")

    def oeffne_report(self):
        if os.path.exists(REPORT_DATEI):
            os.startfile(REPORT_DATEI)
        else:
            messagebox.showinfo("Hinweis", "Es wurde noch kein Bericht (Manuell_Pruefen.html) erstellt.")

    def starte_update_pipeline(self, nur_auswahl=False):
        if self.laeuft_gerade:
            return

        ausgewaehlte_ordner = set()
        if nur_auswahl:
            auswahl = self.tree.selection()
            if not auswahl:
                messagebox.showinfo("Keine Auswahl", "Bitte markiere zuerst einen oder mehrere Mods in der Liste.")
                return
            for item_id in auswahl:
                ausgewaehlte_ordner.add(self.tree.item(item_id)["values"][0])

        self.laeuft_gerade = True
        self.abbruch_angefordert = False
        self.btn_alle.configure(state="disabled")
        self.btn_auswahl.configure(state="disabled")
        self.btn_stop.configure(state="normal")

        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")

        thread = threading.Thread(
            target=self._pipeline_worker, args=(nur_auswahl, ausgewaehlte_ordner), daemon=True
        )
        thread.start()

    def _pipeline_worker(self, nur_auswahl, ausgewaehlte_ordner):
        stream = LogStream(self.log, lambda: self.abbruch_angefordert)
        try:
            with contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
                print("=== [1/3] BESTANDSAUFNAHME & VORBEREITUNG ===")
                export_mods.main()

                if nur_auswahl:
                    gefiltert = [e for e in self.alle_eintraege if e["OrdnerName"] in ausgewaehlte_ordner]
                    with open(CSV_DATEI, "w", newline="", encoding="utf-8") as f:
                        writer = csv.DictWriter(f, fieldnames=["OrdnerName", "Plattform", "Suchbegriff"], delimiter=";")
                        writer.writeheader()
                        writer.writerows(gefiltert)
                    print(f"Filter aktiv: Es werden nur {len(gefiltert)} markierte Mod(s) geprüft.")

                print("\n=== [2/3] DOWNLOAD-SUCHLAUF STARTET ===")
                update_mods.PATREON_SESSION_ID = lade_config().get("patreon_session_id", "").strip()
                update_mods.main()

                print("\n=== [3/3] UPDATES ENTPACKEN & INSTALLIEREN ===")
                apply_updates.main()

                print("\n==========================================")
                print("FERTIG! Alle Schritte wurden abgeschlossen.")
            stream.flush()
            self.root.after(0, self.lade_mods_aus_verzeichnis)
        except KeyboardInterrupt:
            stream.flush()
            self.log("\n=== VORGANG VOM BENUTZER ABGEBROCHEN ===")
        except Exception as e:
            stream.flush()
            self.log(f"\n[FEHLER] {e}")
        finally:
            def _reset_buttons():
                self.laeuft_gerade = False
                self.btn_alle.configure(state="normal")
                self.btn_auswahl.configure(state="normal")
                self.btn_stop.configure(state="disabled")

            self.root.after(0, _reset_buttons)


if __name__ == "__main__":
    root = tk.Tk()
    app = Sims4UpdaterGUI(root)
    root.mainloop()
