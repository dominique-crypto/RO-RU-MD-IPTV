"""Adaugă sigle (tvg-logo) din baza iptv-org și pune canalele românești populare primele."""
import json, re, sys, urllib.request

M3U = "canale_RO_MD_RU.m3u"
PRIORITY = ["TVR1.", "PROTV.", "Antena1.", "KanalD.", "PrimaTV.", "Digi24.", "Antena3CNN.", "RealitateaPlus.",
            "RomaniaTV.", "B1.", "EuronewsRomania.", "TVR2.", "TVR3.", "TVRInternational.", "Pro2.", "AntenaStars.",
            "HappyChannel.", "NationalTV.", "FavoritTV.", "EtnoTV.", "Acasa.", "AcasaGold.", "PROCinema.", "FilmNow.",
            "DigiSport1.", "DigiSport2.", "DigiSport3.", "DigiSport4.", "Antena1.", "Nasul", "MetropolaTV.", "PrimaNews."]

logos = json.load(urllib.request.urlopen("https://iptv-org.github.io/api/logos.json", timeout=120))
by_ch = {}
for l in logos:
    if l.get("in_use") is False:
        continue
    by_ch.setdefault(l["channel"], []).append(l)

def pick_logo(tid):
    ch, _, feed = tid.partition("@")
    cands = by_ch.get(ch, [])
    if not cands:
        return None
    cands.sort(key=lambda l: (l.get("feed") != feed, l.get("format") != "PNG", -(l.get("width") or 0)))
    return cands[0]["url"]

lines = open(M3U, encoding="utf-8").read().splitlines()
head, entries, cur = lines[0], [], None
for l in lines[1:]:
    if l.startswith("#EXTINF"):
        cur = l
    elif l.strip() and not l.startswith("#") and cur:
        entries.append([cur, l.strip()]); cur = None

added = 0
for e in entries:
    m = re.search(r'tvg-id="([^"]*)"', e[0])
    if m and "tvg-logo=" not in e[0]:
        url = pick_logo(m.group(1))
        if url:
            e[0] = e[0].replace(f'tvg-id="{m.group(1)}"', f'tvg-id="{m.group(1)}" tvg-logo="{url}"'); added += 1

def rank(e):
    tid = (re.search(r'tvg-id="([^"]*)"', e[0]) or [None, ""])[1]
    grp = (re.search(r'group-title="([^"]*)"', e[0]) or [None, ""])[1]
    gi = {"România": 0, "Moldova": 1, "Rusia": 2}.get(grp, 3)
    pi = next((i for i, p in enumerate(PRIORITY) if tid.startswith(p)), len(PRIORITY))
    return (gi, pi)

entries = [e for _, e in sorted(enumerate(entries), key=lambda x: (rank(x[1]), x[0]))]
open(M3U, "w", encoding="utf-8", newline="\n").write("\n".join([head] + [x for e in entries for x in e]) + "\n")
print(f"sigle adăugate: {added} din {len(entries)}")
