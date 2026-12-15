import os
import shutil
import zipfile
from datetime import datetime

SIMS_MODS_ORDNER = r"C:\Users\Antonia\Documents\Electronic Arts\Die Sims 4\Mods"
DOWNLOAD_ORDNER = os.path.abspath("Downloads_Neu")
BACKUP_ORDNER = os.path.abspath(f"Backup_Alt_{datetime.now().strftime('%Y-%m-%d_%H-%M')}")

ERLAUBTE_ENDUNGEN = (".package", ".ts4script")


def entpacke_und_sammle(quell_ordner, temp_ordner):
    os.makedirs(temp_ordner, exist_ok=True)
    rar_gefunden = False

    for root, dirs, files in os.walk(quell_ordner):
        dirs[:] = [d for d in dirs if d != "_temp_extract"]
        for file in files:
            voller_pfad = os.path.join(root, file)
            lower = file.lower()

            if lower.endswith(".zip"):
                try:
                    with zipfile.ZipFile(voller_pfad, "r") as zf:
                        zf.extractall(temp_ordner)
                except Exception as e:
                    print(f"   [Warnung] ZIP konnte nicht entpackt werden ({file}): {e}")
            elif lower.endswith(".rar"):
                rar_gefunden = True
            elif lower.endswith(ERLAUBTE_ENDUNGEN):
                shutil.copy2(voller_pfad, os.path.join(temp_ordner, file))

    # Alle entpackten .package / .ts4script Dateien einsammeln
    gesammelte_dateien = []
    for root, _, files in os.walk(temp_ordner):
        for file in files:
            if file.lower().endswith(ERLAUBTE_ENDUNGEN):
                gesammelte_dateien.append(os.path.join(root, file))

    return gesammelte_dateien, rar_gefunden


def main():
    if not os.path.exists(SIMS_MODS_ORDNER):
        print(f"FEHLER: Sims 4 Mods-Ordner nicht gefunden unter: {SIMS_MODS_ORDNER}")
        return

    if not os.path.exists(DOWNLOAD_ORDNER):
        print("FEHLER: Ordner 'Downloads_Neu' existiert nicht.")
        return

    # Map aller existierenden Ordner in Die Sims 4\Mods (bereinigter Name -> echter Pfad)
    existierende_ordner = {}
    for name in os.listdir(SIMS_MODS_ORDNER):
        pfad = os.path.join(SIMS_MODS_ORDNER, name)
        if os.path.isdir(pfad):
            bereinigt = "".join(c if c not in '<>:"/\\|?*' else "_" for c in name)
            existierende_ordner[bereinigt] = (name, pfad)

    aktualisiert = 0
    uebersprungen = 0
    rar_hinweise = []

    print(f"Prüfe Downloads in '{DOWNLOAD_ORDNER}'...\n")

    for dl_name in sorted(os.listdir(DOWNLOAD_ORDNER)):
        dl_pfad = os.path.join(DOWNLOAD_ORDNER, dl_name)
        if not os.path.isdir(dl_pfad):
            continue

        temp_extract = os.path.join(dl_pfad, "_temp_extract")
        neue_dateien, hat_rar = entpacke_und_sammle(dl_pfad, temp_extract)

        if hat_rar:
            rar_hinweise.append(dl_name)

        if not neue_dateien:
            shutil.rmtree(temp_extract, ignore_errors=True)
            uebersprungen += 1
            continue

        if dl_name not in existierende_ordner:
            print(f"[Übersprungen] Kein passender Zielordner im Sims-Ordner für: {dl_name}")
            shutil.rmtree(temp_extract, ignore_errors=True)
            uebersprungen += 1
            continue

        echter_name, ziel_pfad = existierende_ordner[dl_name]
        print(f"[Update] {echter_name} ({len(neue_dateien)} neue Datei(en))")

        # 1. Alten Ordner ins Backup verschieben
        os.makedirs(BACKUP_ORDNER, exist_ok=True)
        backup_ziel = os.path.join(BACKUP_ORDNER, echter_name)
        shutil.move(ziel_pfad, backup_ziel)

        # 2. Zielordner neu anlegen und neue Dateien hineinkopieren
        os.makedirs(ziel_pfad, exist_ok=True)
        for datei in neue_dateien:
            shutil.copy2(datei, os.path.join(ziel_pfad, os.path.basename(datei)))

        shutil.rmtree(temp_extract, ignore_errors=True)
        aktualisiert += 1

    print("\n==========================================")
    print(f"FERTIG! {aktualisiert} Mod-Ordner wurden aktualisiert.")
    print(f"Übersprungen (leer/unverändert): {uebersprungen}")
    if aktualisiert > 0:
        print(f"Sicherheitskopie der alten Versionen liegt in:\n  {BACKUP_ORDNER}")
    if rar_hinweise:
        print("\nHinweis: Folgende Ordner enthalten .rar-Archive und müssen manuell mit WinRAR/7-Zip entpackt werden:")
        for r in rar_hinweise:
            print(f"  - {r}")


if __name__ == "__main__":
    main()

