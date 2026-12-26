"""Construiește epg.json (ghid TV compact) pentru canalele din canale_RO_MD_RU.m3u.

Sursa: ghidul public XMLTV epgshare01 (România). Rulează zilnic prin GitHub Actions.
Format: {"generated": epoch, "ch": {"<tvg-id>": [[start, stop, "titlu"], ...]}}  (secunde UTC)
"""
import gzip, io, json, re, sys, time, unicodedata, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime

SOURCES = ["https://epgshare01.online/epgshare01/epg_ripper_RO1.xml.gz"]
M3U = "canale_RO_MD_RU.m3u"
OUT = "epg.json"
WINDOW_BEFORE, WINDOW_AFTER = 6 * 3600, 30 * 3600

def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\.(ro|md|ru)$", "", s)          # sufix de țară din id-ul EPG
    s = re.sub(r"@.*$", "", s)                  # feed din tvg-id (ex. @HD)
    s = re.sub(r"\((\d+p)\)|\[.*?\]", "", s)
    s = re.sub(r"\b(hd|fhd|uhd|4k|sd|tv|romania|ro)\b", "", s)
    return re.sub(r"[^a-z0-9+]", "", s)

def parse_time(t):
    return int(datetime.strptime(t[:20].strip(), "%Y%m%d%H%M%S %z").timestamp())

def main():
    text = open(M3U, encoding="utf-8").read()
    chans = re.findall(r'#EXTINF[^\n]*?tvg-id="([^"]*)"[^\n]*,([^\n]*)', text)
    want = {}
    for tid, name in chans:
        for key in {norm(tid), norm(name)}:
            if key:
                want.setdefault(key, set()).add(tid)

    now = time.time()
    out = {}
    for url in SOURCES:
        raw = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=120).read()
        root = ET.parse(io.BytesIO(gzip.decompress(raw))).getroot()
        idmap = {}
        for c in root.iter("channel"):
            cid = c.get("id")
            names = [cid] + [d.text or "" for d in c.findall("display-name")]
            for n in names:
                for tid in want.get(norm(n), ()):
                    idmap.setdefault(cid, set()).add(tid)
        for p in root.iter("programme"):
            tids = idmap.get(p.get("channel"))
            if not tids:
                continue
            try:
                st, sp = parse_time(p.get("start")), parse_time(p.get("stop"))
            except Exception:
                continue
            if sp < now - WINDOW_BEFORE or st > now + WINDOW_AFTER:
                continue
            title = (p.findtext("title") or "").strip()
            for tid in tids:
                out.setdefault(tid, []).append([st, sp, title])
    for v in out.values():
        v.sort()
    json.dump({"generated": int(now), "ch": out}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"canale cu ghid: {len(out)} din {len(chans)}")

if __name__ == "__main__":
    main()
