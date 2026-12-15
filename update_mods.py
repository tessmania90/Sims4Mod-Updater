import json
import json
import os
import re
import urllib.parse
from difflib import SequenceMatcher
import pandas as pd
from playwright.sync_api import sync_playwright

CSV_DATEI = "mods_export.csv"
DOWNLOAD_ORDNER = os.path.abspath("Downloads_Neu")
PROFIL_ORDNER = os.path.abspath("browser_profil")
REPORT_DATEI = "Manuell_Pruefen.html"
def lade_patreon_session_id():
    if os.path.exists("config.json"):
        try:
            with open("config.json", "r", encoding="utf-8") as f:
                return json.load(f).get("patreon_session_id", "").strip()
        except Exception:
            pass
    return os.environ.get("PATREON_SESSION_ID", "").strip()


PATREON_SESSION_ID = lade_patreon_session_id()

os.makedirs(DOWNLOAD_ORDNER, exist_ok=True)
os.makedirs(PROFIL_ORDNER, exist_ok=True)

CREATOR_SLUGS = {
    "cca coldcloud": "ccacoldcloud",
    "sass and freckles": "sassandfreckles",
    "sundayxgaming": "sundayxgaming",
    "xtc fleau": "xtcfleau",
    "xtc_fleau": "xtcfleau",
    "walnut hill": "walnuthill",
    "morningstar equestrian": "MorningstarEquestrian",
    "buckaroo ranch": "buckarooranch",
    "emelie": "emeliepng",
}


def merke_fehler(manuelle_liste, ordner, url, grund):
    """Schreibt den Fehler sowohl in die HTML-Liste als auch sofort sichtbar ins Live-Log."""
    print(f"   -> [FEHLER / ÜBERSPRUNGEN] {grund}")
    manuelle_liste.append((ordner, url, grund))


def finde_chrome_pfad():
    moegliche_pfade = [
        os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe"),
    ]
    for pfad in moegliche_pfade:
        if os.path.exists(pfad):
            return pfad
    return None


def bereinige_redirect_url(url):
    if "href.li/?" in url:
        url = url.split("href.li/?", 1)[1]
    if "t.umblr.com/redirect" in url and "z=" in url:
        url = urllib.parse.unquote(url.split("z=")[1].split("&")[0])
    return url


def bereinige_suchbegriff(row):
    text = str(row["Suchbegriff"])
    text = re.sub(
        r"\b(Patreon|Tumblr|thesimsresource\.com|TSR|Post|DL|Download)\b",
        "",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(r"\d{1,2}\.\s*[A-Za-zäöüÄÖÜ]+\s*\d{2,4}", "", text)
    text = re.sub(r"\d{2}\.\d{2}\.\d{2,4}", "", text)
    text = text.replace("-", " ").replace("_", " ").replace("+", " ")
    return " ".join(text.split())


def ist_passender_treffer(roher_suchbegriff, bereinigter_begriff, treffer_text):
    t_lower = treffer_text.lower()
    t_woerter = re.findall(r"[a-z0-9]{3,}", t_lower)
    creator = roher_suchbegriff.split("-")[0].strip().lower() if "-" in roher_suchbegriff else ""
    titel = roher_suchbegriff.split("-", 1)[1].strip().lower() if "-" in roher_suchbegriff else bereinigter_begriff.lower()
    titel = re.sub(r"\b(patreon|tumblr|tsr|post|dl|download|\d{2}\.\d{2}\.\d{2,4})\b", "", titel).strip()

    creator_teile = [w for w in re.findall(r"[a-z0-9]{4,}", creator) if w not in ("sims", "equestrian", "studio")]
    if creator_teile:
        creator_match = any(
            teil in t_lower.replace(" ", "") or any(SequenceMatcher(None, teil, tw).ratio() >= 0.82 for tw in t_woerter)
            for teil in creator_teile
        )
        if not creator_match:
            return False

    woerter = [w for w in re.findall(r"[a-z0-9]{3,}", titel) if w not in ("set", "pack", "sims", "horse", "the", "and", "with", "for")]
    if not woerter:
        return True

    treffer_punkte = 0
    for w in woerter:
        if w in t_lower or any(SequenceMatcher(None, w, tw).ratio() >= 0.80 for tw in t_woerter):
            treffer_punkte += 1

    return (treffer_punkte / len(woerter)) >= 0.50


def suche_auf_creator_seite(page, roher_suchbegriff, bereinigter_begriff):
    creator_raw = roher_suchbegriff.split("-")[0].strip().lower() if "-" in roher_suchbegriff else ""
    slug = None
    for key, val in CREATOR_SLUGS.items():
        if key in creator_raw or key in bereinigter_begriff.lower():
            slug = val
            break
    if not slug:
        return None

    titel = roher_suchbegriff.split("-", 1)[1].strip() if "-" in roher_suchbegriff else bereinigter_begriff
    titel = re.sub(r"\b(Patreon|Post|DL|Download|\d{2}\.\d{2}\.\d{2,4})\b", "", titel, flags=re.I).strip()
    if not titel or "versch." in titel.lower():
        return None

    ddg_slug = f'site:patreon.com/{slug}/posts {titel}'
    try:
        page.goto(f"https://html.duckduckgo.com/html/?q={urllib.parse.quote(ddg_slug)}", timeout=20000)
        page.wait_for_timeout(1800)
        for erg in page.locator("a.result__a").all()[:5]:
            raw_h = erg.get_attribute("href") or ""
            if "uddg=" in raw_h:
                raw_h = urllib.parse.unquote(raw_h.split("uddg=")[1].split("&")[0])
            if "patreon.com/" in raw_h and "/posts/" in raw_h:
                if ist_passender_treffer(roher_suchbegriff, bereinigter_begriff, erg.inner_text() or ""):
                    return raw_h
    except Exception:
        pass
    return None


def lade_datei_herunter(page, locator, ziel_unterordner):
    """Klickt auf Download und fängt auch eine zweite Zwischenseite ('Get Download') ab."""
    os.makedirs(ziel_unterordner, exist_ok=True)
    try:
        with page.expect_download(timeout=15000) as download_info:
            locator.click(force=True)
        download = download_info.value
        ziel_pfad = os.path.join(ziel_unterordner, download.suggested_filename)
        download.save_as(ziel_pfad)
        print(f"   -> Heruntergeladen: {download.suggested_filename}")
        return True
    except Exception:
        page.wait_for_timeout(2000)
        stufe2_btn = page.locator(
            "a:has-text('Get Download'), button:has-text('Get Download'), "
            "a:has-text('Get Your Download'), button:has-text('Get Your Download'), "
            "a:has-text('Download File'), a:has-text('Click here to download'), "
            "a[href*='simfileshare.net/download/'], a[download]"
        ).first
        if stufe2_btn.count() > 0:
            print("   -> Zwischenseite erkannt, klicke 'Get Download'...")
            with page.expect_download(timeout=25000) as download_info2:
                stufe2_btn.click(force=True)
            download = download_info2.value
            ziel_pfad = os.path.join(ziel_unterordner, download.suggested_filename)
            download.save_as(ziel_pfad)
            print(f"   -> Heruntergeladen: {download.suggested_filename}")
            return True
        raise


def verarbeite_ziel_url(page, url, ordner, ziel_ordner, manuelle_liste):
    url = bereinige_redirect_url(url)

    if "patreon.com/" in url and "/posts/" in url:
        page.goto(url, timeout=25000)
        page.wait_for_timeout(2500)
        attachments = page.locator("a[download], button[data-tag='post-attachment-link'], a[href*='file?h=']").all()
        if attachments:
            for att in attachments:
                lade_datei_herunter(page, att, ziel_ordner)
            return True
        sfs_links = page.locator("a[href*='simfileshare.net/download/'], a[href*='href.li/?']").all()
        for sfs_l in sfs_links:
            sfs_href = bereinige_redirect_url(sfs_l.get_attribute("href") or "")
            if "simfileshare.net/download/" in sfs_href:
                return verarbeite_ziel_url(page, sfs_href, ordner, ziel_ordner, manuelle_liste)
        merke_fehler(manuelle_liste, ordner, url, "Patreon-Post gefunden, aber keine freien Anhänge (Paywall/extern)")
        return False

    if "simfileshare.net/download/" in url:
        page.goto(url, timeout=25000)
        page.wait_for_timeout(2000)
        sfs_btn = page.locator(
            "a:has-text('Get Download'), button:has-text('Get Download'), "
            "a[href*='/download/'][class*='btn'], a:has-text('Download')"
        ).first
        if sfs_btn.count() > 0:
            try:
                lade_datei_herunter(page, sfs_btn, ziel_ordner)
                return True
            except Exception as e:
                merke_fehler(manuelle_liste, ordner, url, f"SimFileShare Download-Fehler: {str(e)[:45]}")
                return False
        merke_fehler(manuelle_liste, ordner, url, "SimFileShare-Seite geöffnet, aber Download-Button fehlt")
        return False

    page.goto(url, timeout=25000)
    page.wait_for_timeout(2500)
    consent = page.locator("button:has-text('Accept'), button:has-text('Akzeptieren'), button:has-text('Continue')").first
    if consent.count() > 0:
        try:
            consent.click(timeout=1500)
            page.wait_for_timeout(1000)
        except Exception:
            pass

    sub_links = page.locator("article a[href], main a[href]").all()
    for sl in sub_links:
        raw_sub = sl.get_attribute("href") or ""
        sub_href = bereinige_redirect_url(raw_sub)
        link_txt = (sl.inner_text() or "").lower()

        is_dl_host = ("patreon.com/" in sub_href and "/posts/" in sub_href) or "simfileshare.net/download/" in sub_href
        is_dl_button = any(w in link_txt for w in ("download", "get download", "patreon", "sfs", "simfileshare"))

        if is_dl_host or (is_dl_button and sub_href.startswith("http") and "tumblr.com" not in sub_href):
            print(f"   -> Folge ausgehendem Download-Link ({link_txt[:20].strip() or 'Link'}): {sub_href[:55]}...")
            return verarbeite_ziel_url(page, sub_href, ordner, ziel_ordner, manuelle_liste)

    direct_dl = page.locator("a:has-text('Download'):visible, button:has-text('Download'):visible, a:has-text('Get Download'):visible").first
    if direct_dl.count() > 0:
        try:
            print("   -> Klicke direkten Download-Button auf Tumblr-Seite...")
            lade_datei_herunter(page, direct_dl, ziel_ordner)
            return True
        except Exception:
            pass

    merke_fehler(manuelle_liste, ordner, url, "Blog-/Tumblr-Post geöffnet, aber kein direkter Download-Link erkannt")
    return False


def suche_im_web_und_lade(page, roher_suchbegriff, suchbegriff, ordner, ziel_ordner, manuelle_liste, site_filter=""):
    clean_q = re.sub(r"\b(Patreon|Tumblr|TSR|Post|DL|Download|\d{2}\.\d{2}\.\d{2,4})\b", "", suchbegriff, flags=re.I)
    clean_q = " ".join(clean_q.split())
    prefix = f"{site_filter} " if site_filter else ""
    suchmaschinen = [
        ("DuckDuckGo", f"https://html.duckduckgo.com/html/?q={urllib.parse.quote(prefix + 'Sims 4 ' + clean_q)}", "a.result__a"),
        ("Google", f"https://www.google.com/search?q={urllib.parse.quote(prefix + 'Sims 4 ' + clean_q)}", "div#search a:has(h3)"),
    ]

    for sm_name, sm_url, sel in suchmaschinen:
        try:
            page.goto(sm_url, timeout=20000)
            page.wait_for_timeout(2200)
            if sm_name == "Google":
                consent = page.locator("button:has-text('Alle ablehnen'), button:has-text('Reject all'), button:has-text('Alle akzeptieren')").first
                if consent.count() > 0:
                    try:
                        consent.click(timeout=1500)
                        page.wait_for_timeout(1000)
                    except Exception:
                        pass

            treffer = page.locator(sel).all()[:7]
            for tr in treffer:
                raw_href = tr.get_attribute("href") or ""
                if "uddg=" in raw_href:
                    raw_href = urllib.parse.unquote(raw_href.split("uddg=")[1].split("&")[0])
                if not raw_href.startswith("http") or "google." in raw_href or "duckduckgo." in raw_href:
                    continue

                kontext_text = tr.inner_text() or ""
                try:
                    kontext_text += " " + (tr.locator("xpath=ancestor::div[2]").inner_text() or "")
                except Exception:
                    pass

                if ist_passender_treffer(roher_suchbegriff, clean_q, kontext_text):
                    if "tumblr.com/" in raw_href and "/post/" not in raw_href and not re.search(r"tumblr\.com/[^/]+/\d+", raw_href):
                        continue
                    print(f"   -> {sm_name}-Treffer gefunden: {raw_href[:65]}...")
                    if verarbeite_ziel_url(page, raw_href, ordner, ziel_ordner, manuelle_liste):
                        return True
                    return False
        except Exception:
            continue

    google_link = f"https://www.google.com/search?q={urllib.parse.quote(prefix + 'Sims 4 ' + clean_q)}"
    merke_fehler(manuelle_liste, ordner, google_link, "Kein passender Treffer in Patreon / Websuche gefunden")
    return False


def check_script_mods(page, manuelle_liste):
    print("\n--- Prüfe kritische Script-Mods ---")
    try:
        page.goto("https://deaderpool-mccc.com/downloads.html", timeout=20000)
        page.wait_for_timeout(2000)
        links = page.locator("a[href*='.zip']").all()
        for link in links:
            href = link.get_attribute("href") or ""
            if "McCmdCenter_AllModules" in href:
                print(f"[MCCC] Aktuelle Version gefunden: {href}")
                manuelle_liste.append((
                    "MC Command Center (Script-Mod)",
                    "https://deaderpool-mccc.com/downloads.html",
                    f"Neueste Datei: {href.split('/')[-1]}",
                ))
                break
    except Exception as e:
        merke_fehler(manuelle_liste, "MC Command Center", "https://deaderpool-mccc.com/downloads.html", f"Abruf-Fehler: {e}")


def main():
    print("Starte Sims 4 Mod-Updater...")
    df = pd.read_csv(CSV_DATEI, sep=";")
    manuelle_liste = []

    chrome_exe = finde_chrome_pfad()
    if chrome_exe:
        print(f"Nutze lokalen Google Chrome: {chrome_exe}")
    else:
        print("Warnung: Lokale chrome.exe nicht gefunden, weiche auf Standard-Browser aus.")

    with sync_playwright() as p:
        launch_args = {
            "user_data_dir": PROFIL_ORDNER,
            "headless": False,
            "accept_downloads": True,
            "viewport": {"width": 1280, "height": 900},
            "ignore_default_args": ["--enable-automation"],
            "args": ["--disable-blink-features=AutomationControlled"],
        }
        if chrome_exe:
            launch_args["executable_path"] = chrome_exe

        context = p.chromium.launch_persistent_context(**launch_args)
        page = context.new_page()

        print("=== SCHRITT 1: PATREON SESSION PRÜFEN ===")
        if PATREON_SESSION_ID:
            context.add_cookies([{
                "name": "session_id",
                "value": PATREON_SESSION_ID,
                "domain": ".patreon.com",
                "path": "/",
                "secure": True,
                "httpOnly": True,
                "sameSite": "Lax",
            }])
        else:
            print("Hinweis: Keine Patreon session_id in config.json hinterlegt (nutze gespeichertes Browser-Profil).")
        page.goto("https://www.patreon.com/home", timeout=25000)
        page.wait_for_timeout(3000)

        check_script_mods(page, manuelle_liste)

        print(f"\n=== SCHRITT 2: VERARBEITE {len(df)} ORDNER ===")
        for idx, row in df.iterrows():
            ordner = row["OrdnerName"]
            plattform = str(row["Plattform"])
            suchbegriff = bereinige_suchbegriff(row)
            ziel_ordner = os.path.join(
                DOWNLOAD_ORDNER, re.sub(r'[<>:"/\\|?*]', "_", ordner)
            )

            print(f"[{idx+1}/{len(df)}] {suchbegriff} ({plattform})")

            if plattform == "Patreon":
                query = urllib.parse.quote(suchbegriff)
                search_url = f"https://www.patreon.com/search?q={query}"
                try:
                    post_url = suche_auf_creator_seite(page, str(row["Suchbegriff"]), suchbegriff)
                    if post_url:
                        print("   -> Direkt auf Creator-Seite gefunden!")
                    else:
                        page.goto(search_url, timeout=25000)
                        page.wait_for_timeout(3000)
                        posts_tab = page.locator("button:has-text('Posts'), a:has-text('Posts')").first
                        if posts_tab.count() > 0:
                            posts_tab.click()
                            page.wait_for_timeout(3500)

                        kandidaten = page.locator("a[href*='/posts/']").all()[:8]
                        for kand in kandidaten:
                            kand_text = (kand.inner_text() or "") + " " + (kand.locator("xpath=..").inner_text() or "")
                            if ist_passender_treffer(str(row["Suchbegriff"]), suchbegriff, kand_text):
                                post_url = kand.get_attribute("href")
                                break

                    if not post_url:
                        print("   -> Nicht direkt auf Patreon gefunden, starte Web-Fallback...")
                        suche_im_web_und_lade(page, str(row["Suchbegriff"]), suchbegriff, ordner, ziel_ordner, manuelle_liste)
                        continue

                    if post_url.startswith("/"):
                        post_url = "https://www.patreon.com" + post_url

                    page.goto(post_url, timeout=20000)
                    page.wait_for_timeout(2500)

                    roher_s = str(row["Suchbegriff"])
                    cr_check = roher_s.split("-")[0].strip().lower() if "-" in roher_s else ""
                    cr_teile = [w for w in re.findall(r"[a-z0-9]{4,}", cr_check) if w not in ("sims", "equestrian", "studio")]
                    seiten_kopf = (page.title() + " " + (page.locator("header, h1, h2").first.inner_text() or "")).lower().replace(" ", "")
                    if cr_teile and not any(t in seiten_kopf for t in cr_teile):
                        merke_fehler(manuelle_liste, ordner, post_url, f"Falscher Creator im Post (erwartet: {cr_check})")
                        continue

                    attachments = page.locator(
                        "a[download], button[data-tag='post-attachment-link'], a[href*='file?h=']"
                    ).all()
                    if not attachments:
                        sfs_links = page.locator("a[href*='simfileshare.net/download/'], a[href*='href.li/?']").all()
                        gefunden_sfs = False
                        for sfs_l in sfs_links:
                            sfs_href = bereinige_redirect_url(sfs_l.get_attribute("href") or "")
                            if "simfileshare.net/download/" in sfs_href:
                                gefunden_sfs = True
                                print(f"   -> Externer SimFileShare-Link im Post: {sfs_href[:55]}...")
                                verarbeite_ziel_url(page, sfs_href, ordner, ziel_ordner, manuelle_liste)
                        if not gefunden_sfs:
                            merke_fehler(manuelle_liste, ordner, post_url, "Keine freien Anhänge im Patreon-Post (Paywall oder externer Ordner)")
                    else:
                        for att in attachments:
                            try:
                                lade_datei_herunter(page, att, ziel_ordner)
                            except Exception as dl_e:
                                merke_fehler(manuelle_liste, ordner, post_url, f"Anhang-Download fehlgeschlagen: {str(dl_e)[:40]}")
                                break
                except Exception as e:
                    merke_fehler(manuelle_liste, ordner, search_url, f"Patreon Timeout/Fehler: {str(e)[:55]}")

            elif plattform == "TSR":
                roher_name = str(row["Suchbegriff"])
                tsr_titel = roher_name.split("-", 1)[1] if "-" in roher_name else suchbegriff
                tsr_titel = re.sub(r"\b(thesimsresource\.com|TSR|Set)\b", "", tsr_titel, flags=re.IGNORECASE)
                tsr_titel = " ".join(tsr_titel.replace("-", " ").replace("_", " ").split())
                query = urllib.parse.quote(tsr_titel)
                search_url = f"https://www.thesimsresource.com/downloads/browse/category/sims4/search/{query}/"
                try:
                    creator_tsr = roher_name.split("-")[0].strip() if "-" in roher_name else ""
                    ddg_tsr = f'site:thesimsresource.com/downloads/details "{creator_tsr}" {tsr_titel}'
                    page.goto(f"https://html.duckduckgo.com/html/?q={urllib.parse.quote(ddg_tsr)}", timeout=20000)
                    page.wait_for_timeout(2000)
                    tsr_links = page.locator("a.result__a").all()[:5]
                    item_url = None
                    for tl in tsr_links:
                        raw_h = tl.get_attribute("href") or ""
                        if "uddg=" in raw_h:
                            raw_h = urllib.parse.unquote(raw_h.split("uddg=")[1].split("&")[0])
                        if "thesimsresource.com/downloads/details" in raw_h:
                            item_url = raw_h
                            break

                    if not item_url:
                        merke_fehler(manuelle_liste, ordner, search_url, "Kein passender TSR-Detail-Link gefunden")
                        continue

                    print(f"   -> TSR Detailseite gefunden: {item_url[:60]}...")
                    id_match = re.search(r"/id/(\d+)", item_url)
                    if not id_match:
                        page.goto(item_url, timeout=25000)
                        page.wait_for_timeout(2000)
                        id_match = re.search(r"/id/(\d+)", page.url)

                    if id_match:
                        item_id = id_match.group(1)
                        os.makedirs(ziel_ordner, exist_ok=True)
                        try:
                            page.goto(item_url, timeout=25000)
                            page.wait_for_timeout(2000)
                            cookie_btn = page.locator("#onetrust-accept-btn-handler, button:has-text('Accept'), button:has-text('Agree')").first
                            if cookie_btn.count() > 0:
                                try:
                                    cookie_btn.click(timeout=1500)
                                except Exception:
                                    pass

                            print(f"   -> [TSR Step 1/3] Klicke 'Download' für Item {item_id}...")
                            # Exakt den Button/Link mit Text 'Download' finden (nicht '199,868 Downloads')
                            step1_btn = page.locator("xpath=(//a[normalize-space()='Download'] | //button[normalize-space()='Download'])[1]")
                            if step1_btn.count() > 0:
                                step1_btn.scroll_into_view_if_needed()
                                step1_btn.evaluate("el => el.click()")
                                page.wait_for_timeout(2500)

                            # Falls der Klick die URL noch nicht auf die Ticket-Seite gewechselt hat -> Fallback über href/Direct-Link
                            if "/downloads/download/" not in page.url:
                                dl_a = page.locator("a[href*='/downloads/download/itemId/']").first
                                if dl_a.count() > 0:
                                    href_val = dl_a.get_attribute("href")
                                    ziel_t = href_val if href_val.startswith("http") else "https://www.thesimsresource.com" + href_val
                                    page.goto(ziel_t, referer=item_url, timeout=25000)
                                else:
                                    page.goto(f"https://www.thesimsresource.com/downloads/download/itemId/{item_id}", referer=item_url, timeout=25000)

                            print("   -> [TSR Step 2/3] Warte auf 'Get Your Download'-Button...")
                            get_dl_btn = page.locator("a:has-text('Get Your Download'):visible, button:has-text('Get Your Download'):visible").first
                            get_dl_btn.wait_for(state="visible", timeout=35000)

                            print("   -> [TSR Step 3/3] Klicke 'Get Your Download' & lade Datei...")
                            with page.expect_download(timeout=35000) as download_info:
                                get_dl_btn.click(force=True)
                            download = download_info.value
                            ziel_pfad = os.path.join(ziel_ordner, download.suggested_filename)
                            download.save_as(ziel_pfad)
                            print(f"   -> Heruntergeladen: {download.suggested_filename}")
                        except Exception as dl_err:
                            merke_fehler(manuelle_liste, ordner, item_url, f"TSR 4-Step Fehler: {str(dl_err)[:50]}")
                    else:
                        merke_fehler(manuelle_liste, ordner, item_url, "TSR Item-ID nicht in URL gefunden")
                except Exception as e:
                    merke_fehler(manuelle_liste, ordner, search_url, f"TSR Fehler: {str(e)[:55]}")

            elif plattform == "Tumblr":
                suche_im_web_und_lade(
                    page,
                    str(row["Suchbegriff"]),
                    suchbegriff,
                    ordner,
                    ziel_ordner,
                    manuelle_liste,
                    site_filter="(site:tumblr.com OR site:patreon.com OR site:simfileshare.net)",
                )

            else:
                suche_im_web_und_lade(page, str(row["Suchbegriff"]), suchbegriff, ordner, ziel_ordner, manuelle_liste)

        context.close()

    html = [
        "<html><head><meta charset='UTF-8'><style>",
        "body{font-family:sans-serif;margin:20px;}",
        "table{border-collapse:collapse;width:100%;}",
        "td,th{border:1px solid #ccc;padding:8px;text-align:left;}",
        "tr:nth-child(even){background:#f9f9f9;}",
        "</style></head><body>",
        f"<h2>Sims 4 Mod-Updater - Manuelle Prüfung ({len(manuelle_liste)} Einträge)</h2>",
        "<table><tr><th>Ordner / Mod</th><th>Hinweis</th><th>Direktlink</th></tr>",
    ]
    for name, url, grund in manuelle_liste:
        html.append(f"<tr><td>{name}</td><td>{grund}</td><td><a href='{url}' target='_blank'>Öffnen</a></td></tr>")
    html.append("</table></body></html>")

    with open(REPORT_DATEI, "w", encoding="utf-8") as f:
        f.write("\n".join(html))

    print(f"\nFERTIG! Neue Dateien liegen in '{DOWNLOAD_ORDNER}'.")
    print(f"Alle nicht-automatisierbaren Einträge stehen in '{REPORT_DATEI}'.")


if __name__ == "__main__":
    main()



