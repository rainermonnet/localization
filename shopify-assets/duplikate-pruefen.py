"""
duplikate-pruefen.py — doppelte Produkte im Zwergenladen finden
================================================================

STAND 2026-12-10b (läuft mit alter und neuer API-Version)

Liest ALLE Produkte (aktiv, Entwurf, archiviert) und sucht Gruppen, die
wahrscheinlich dasselbe Produkt sind:

  1. gleiche EAN/Barcode bei verschiedenen Produkten
  2. gleiche Artikelnummer (SKU) bei verschiedenen Produkten
  3. gleicher Titel (Groß/Klein, Satzzeichen und Herstellername ignoriert)
  4. sehr ähnlicher Titel beim selben Hersteller (z. B. „Fisch rot" und
     „Ostheimer Fisch rot – Holzfigur")

Nur Lesezugriff — es wird nichts in Shopify geändert.

AUSFÜHREN
---------
    cd "/Users/rainermonnet/Streamlit App/zwergenladen-import-app"
    curl -fsSL -o duplikate-pruefen.py "https://raw.githubusercontent.com/rainermonnet/localization/claude/shopify-opti-assets-miijc7/shopify-assets/duplikate-pruefen.py"
    python3 duplikate-pruefen.py

Ergebnis: duplikate.csv (öffnet in Excel/Numbers). Jede Gruppe hat eine
Nummer; die Spalte „Vorschlag" sagt, welches Produkt man behalten würde
(aktiv und mit Bestand zuerst) und welche nur Kandidaten zum Prüfen sind.
"""

import csv
import re
import sys
import time
import unicodedata
from collections import defaultdict
from difflib import SequenceMatcher

try:
    import shopify_http
except ImportError:
    sys.exit("shopify_http.py nicht gefunden.\n"
             "Das Skript muss im App-Ordner liegen:\n"
             '  cd "/Users/rainermonnet/Streamlit App/zwergenladen-import-app"')

ADMIN = "https://admin.shopify.com/store/zwergenladen-fr/products/"
SHOP = "https://zwergenladen.info/products/"
AUSGABE = "duplikate.csv"
SEITE = 50
PAUSE = 0.3
AEHNLICH = 0.95          # Schwelle für „fast gleicher Titel" (Tippfehler)

# Je nach API-Version von shopify_http heißt das Feld „barcode" (bis 2026-07)
# oder „barcodes" (neuere Versionen). Das Skript probiert beide.
QUERY_ALT = """
query($cursor: String) {
  products(first: %d, after: $cursor, sortKey: ID) {
    pageInfo { hasNextPage endCursor }
    nodes {
      id title handle status vendor createdAt totalInventory
      variants(first: 30) { nodes { sku price barcode } }
    }
  }
}
""" % SEITE
QUERY_NEU = QUERY_ALT.replace("price barcode }", "price barcodes(first: 3) { nodes { value } } }")
QUERY = [QUERY_ALT]

# Wörter, die beim Titelvergleich nicht zählen (Herstellernamen, Füllwörter)
STOPP = {"und", "mit", "aus", "fur", "fuer", "fr", "der", "die", "das", "von", "in",
         "fuers", "furs", "kinder", "holz", "holzspielzeug", "spielzeug", "the", "and"}


def ohne_akzente(s):
    s = s.replace("ß", "ss")
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def hersteller_schluessel(v):
    return re.sub(r"[^a-z0-9]", "", ohne_akzente((v or "").lower())).replace("grimm", "grimm")


def titel_norm(titel, hersteller):
    t = ohne_akzente((titel or "").lower())
    t = re.sub(r"[^a-z0-9 ]+", " ", t)
    woerter = [w for w in t.split() if w not in STOPP]
    hk = hersteller_schluessel(hersteller)
    woerter = [w for w in woerter if not (hk and (w == hk or w.rstrip("s") == hk.rstrip("s")))]
    return " ".join(woerter)


def seite_holen(cursor):
    for versuch in range(6):
        antwort = shopify_http.execute(QUERY[0], {"cursor": cursor})
        fehler = str(antwort.get("_error", ""))
        if not fehler:
            return antwort["products"]
        if "barcode" in fehler and QUERY[0] is QUERY_ALT:
            QUERY[0] = QUERY_NEU          # neuere API-Version: auf „barcodes" umschalten
            continue
        if "THROTTLED" in fehler.upper() and versuch < 5:
            time.sleep(2 ** versuch)
            continue
        sys.exit("\nShopify-Fehler:\n%s" % fehler)


def holen():
    cursor, alle = None, []
    while True:
        seite = seite_holen(cursor)
        alle.extend(seite["nodes"])
        print("  … %d Produkte gelesen" % len(alle), end="\r")
        if not seite["pageInfo"]["hasNextPage"]:
            break
        cursor = seite["pageInfo"]["endCursor"]
        time.sleep(PAUSE)
    print()
    return alle


def barcodes_von(variante):
    if "barcodes" in variante:
        werte = [b["value"] for b in variante["barcodes"]["nodes"]]
    else:
        werte = [variante.get("barcode")]
    return [w.strip() for w in werte if w and w.strip()]


class Gruppen:
    """Union-Find: Produkte, die über irgendeinen Grund verbunden sind, landen in einer Gruppe."""

    def __init__(self):
        self.eltern, self.gruende = {}, defaultdict(set)

    def finde(self, a):
        self.eltern.setdefault(a, a)
        while self.eltern[a] != a:
            self.eltern[a] = self.eltern[self.eltern[a]]
            a = self.eltern[a]
        return a

    def verbinde(self, ids, grund):
        ids = list(dict.fromkeys(ids))
        if len(ids) < 2:
            return
        for i in ids:
            self.gruende[i].add(grund)
        w = self.finde(ids[0])
        for i in ids[1:]:
            self.eltern[self.finde(i)] = w


def analysieren(produkte):
    g = Gruppen()
    nach_ean, nach_sku, nach_titel = defaultdict(list), defaultdict(list), defaultdict(list)
    nach_hersteller = defaultdict(list)

    for p in produkte:
        pid = p["id"]
        p["_norm"] = titel_norm(p["title"], p["vendor"])
        p["_eans"] = sorted({e for v in p["variants"]["nodes"] for e in barcodes_von(v)})
        p["_skus"] = sorted({(v["sku"] or "").strip() for v in p["variants"]["nodes"] if (v["sku"] or "").strip()})
        for e in p["_eans"]:
            nach_ean[e].append(pid)
        for s in p["_skus"]:
            nach_sku[s.lower()].append(pid)
        if p["_norm"]:
            nach_titel[p["_norm"]].append(pid)
        nach_hersteller[hersteller_schluessel(p["vendor"])].append(p)

    for e, ids in nach_ean.items():
        g.verbinde(ids, "gleiche EAN " + e)
    for s, ids in nach_sku.items():
        g.verbinde(ids, "gleiche SKU " + s)
    for t, ids in nach_titel.items():
        g.verbinde(ids, "gleicher Titel")

    # ähnliche Titel innerhalb eines Herstellers.
    # Unterscheiden sich zwei Titel auf BEIDEN Seiten um Wörter (z. B. „Wachsmalstift gold"
    # und „Wachsmalstift silber"), sind das meist Farben/Größen einer Serie, keine Duplikate.
    # Gezählt wird nur: gleiche Wörter in anderer Reihenfolge, ein Titel steckt ganz im
    # anderen (z. B. „Fisch rot" in „Fisch rot Holzfigur") oder fast gleiche Schreibweise.
    for liste in nach_hersteller.values():
        for i in range(len(liste)):
            a = liste[i]["_norm"]
            ta = set(a.split())
            if len(a) < 4:
                continue
            for j in range(i + 1, len(liste)):
                b = liste[j]["_norm"]
                if len(b) < 4 or a == b:
                    continue
                tb = set(b.split())
                klein, gross = (ta, tb) if len(ta) <= len(tb) else (tb, ta)
                grund = None
                if ta == tb:
                    grund = "gleiche Wörter im Titel"
                elif klein < gross and len(klein) >= 2 and len(klein) / len(gross) >= 0.4:
                    grund = "Titel enthalten"
                else:
                    sm = SequenceMatcher(None, a, b)
                    if sm.real_quick_ratio() >= AEHNLICH and sm.quick_ratio() >= AEHNLICH \
                            and sm.ratio() >= AEHNLICH:
                        grund = "fast gleicher Titel"
                if grund:
                    g.verbinde([liste[i]["id"], liste[j]["id"]], grund)

    gruppen = defaultdict(list)
    nach_id = {p["id"]: p for p in produkte}
    for pid in g.gruende:
        gruppen[g.finde(pid)].append(nach_id[pid])
    return [m for m in gruppen.values() if len(m) > 1], g


RANG = {"ACTIVE": 0, "DRAFT": 1, "ARCHIVED": 2}


def main():
    print("Lese alle Produkte …")
    produkte = holen()
    gruppen, g = analysieren(produkte)

    # stärkste Gründe zuerst: EAN, SKU, gleicher Titel, dann Ähnlichkeit
    def staerke(m):
        gr = set().union(*(g.gruende[p["id"]] for p in m))
        return (0 if any(x.startswith("gleiche EAN") for x in gr) else
                1 if any(x.startswith("gleiche SKU") for x in gr) else
                2 if "gleicher Titel" in gr else 3)

    gruppen.sort(key=lambda m: (staerke(m), hersteller_schluessel(m[0]["vendor"]), m[0]["_norm"]))

    zeilen = 0
    with open(AUSGABE, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Gruppe", "Grund", "Vorschlag", "Hersteller", "Produkt", "Status", "Bestand",
                    "SKU", "EAN", "Preis", "Angelegt", "Admin-Link", "Shop-Link"])
        for nr, m in enumerate(gruppen, 1):
            m.sort(key=lambda p: (RANG.get(p["status"], 3), -(p["totalInventory"] or 0), p["createdAt"]))
            for k, p in enumerate(m):
                kurz = p["id"].rsplit("/", 1)[-1]
                preise = sorted({v["price"] for v in p["variants"]["nodes"]})
                w.writerow([nr, " | ".join(sorted(g.gruende[p["id"]])),
                            "behalten" if k == 0 else "prüfen",
                            p["vendor"], p["title"], p["status"], p["totalInventory"] or 0,
                            ", ".join(p["_skus"]), ", ".join(p["_eans"]), ", ".join(preise),
                            p["createdAt"][:10], ADMIN + kurz,
                            SHOP + p["handle"] if p["status"] == "ACTIVE" else ""])
                zeilen += 1

    print("\nGeprüft:                %d Produkte" % len(produkte))
    print("Mögliche Duplikate:     %d Gruppen mit %d Produkten" % (len(gruppen), zeilen))
    for name, n in [("gleiche EAN", 0), ("gleiche SKU", 1), ("gleicher Titel", 2), ("ähnlicher Titel", 3)]:
        print("  davon %-17s %d Gruppen" % (name + ":", sum(1 for m in gruppen if staerke(m) == n)))
    print("\nListe gespeichert: %s" % AUSGABE)


if __name__ == "__main__":
    main()
