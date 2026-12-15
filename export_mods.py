import csv
import os
import re
import shutil

SIMS_MODS_ORDNER = r"C:\Users\Antonia\Documents\Electronic Arts\Die Sims 4\Mods"
CSV_DATEI = os.path.abspath("mods_export.csv")
DOWNLOAD_ORDNER = os.path.abspath("Downloads_Neu")


def erkenne_plattform(ordner_name):
    lower = ordner_name.lower()
    if "patreon" in lower:
        return "Patreon"
    if "tsr" in lower or "thesimsresource" in lower:
        return "TSR"
    if "tumblr" in lower:
        return "Tumblr"
    if "curseforge" in lower:
        return "CurseForge"
    return "Unbekannt"


def baue_suchbegriff(ordner_name):
    # Entfernt typische Download-Datumsangaben am Ende (z.B. "_Download 10.07.24" oder "- Post 29.07.23")
    text = re.sub(r"[_-]?\s*(Download|DL|Post|Update|Stand)\s*\d{1,2}[.\-/]\d{1,2}[.\-/]\d{2,4}.*$", "", ordner_name, flags=re.IGNORECASE)
    text = re.sub(r"\s*\(\d{2}\.\d{2}\.\d{2,4}\)\s*$", "", text)
    return text.strip(" _-")


def main():
    if not os.path.exists(SIMS_MODS_ORDNER):
        print(f"FEHLER: Sims 4 Mods-Ordner nicht gefunden: {SIMS_MODS_ORDNER}")
        return

    # Alten Download-Ordner vor dem neuen Lauf leeren
    if os.path.exists(DOWNLOAD_ORDNER):
        shutil.rmtree(DOWNLOAD_ORDNER, ignore_errors=True)
    os.makedirs(DOWNLOAD_ORDNER, exist_ok=True)

    eintraege = []
    for name in sorted(os.listdir(SIMS_MODS_ORDNER)):
        voller_pfad = os.path.join(SIMS_MODS_ORDNER, name)
        if not os.path.isdir(voller_pfad):
            continue
        # System- oder leere Hilfsordner überspringen
        if name.startswith(".") or name.lower() in ("backup", "_backup"):
            continue

        plattform = erkenne_plattform(name)
        suchbegriff = baue_suchbegriff(name)
        eintraege.append({
            "OrdnerName": name,
            "Plattform": plattform,
            "Suchbegriff": suchbegriff,
        })

    with open(CSV_DATEI, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["OrdnerName", "Plattform", "Suchbegriff"], delimiter=";")
        writer.writeheader()
        writer.writerows(eintraege)

    print(f"Bestandsaufnahme abgeschlossen: {len(eintraege)} aktuelle Mod-Ordner erfasst.")


if __name__ == "__main__":
    main()
