import urllib.request, re, json

STREAMING_MAP = {
    "disney-plus": "Disney+", "netflix": "Netflix", "prime-video": "Prime Video",
    "amazon-prime-video": "Prime Video", "max": "Max", "hbo-max": "Max",
    "apple-tv-plus": "Apple TV+", "apple-tv": "Apple TV+", "paramount-plus": "Paramount+",
    "hulu": "Hulu", "peacock": "Peacock", "star-plus": "Star+", "globoplay": "Globoplay",
    "crunchyroll": "Crunchyroll", "mubi": "MUBI", "vudu": "Prime Video / VOD", "fandango-at-home": "VOD"
}

def parse_rt(rt_url):
    res = {"cast_list": "", "duration": "", "genre": "", "rt_score": None, "where_to_watch": ""}
    if not rt_url or not rt_url.startswith("http"):
        return res
    try:
        req = urllib.request.Request(rt_url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
        html = urllib.request.urlopen(req, timeout=10).read().decode("utf-8", errors="ignore")
        for blob in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
            try:
                data = json.loads(blob)
                if isinstance(data, dict) and data.get("@type") in ("Movie", "TVSeries"):
                    actors = [a.get("name") for a in data.get("actor", []) if isinstance(a, dict) and a.get("name")]
                    if actors:
                        res["cast_list"] = ", ".join(actors[:8])
                    mt = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?", data.get("duration") or "")
                    if mt:
                        h, mn = int(mt.group(1) or 0), int(mt.group(2) or 0)
                        if h or mn:
                            res["duration"] = f"{h * 60 + mn} min"
                    g = data.get("genre")
                    if isinstance(g, list) and g:
                        res["genre"] = ", ".join(g[:3])
                    elif isinstance(g, str) and g:
                        res["genre"] = g
                    ag = data.get("aggregateRating", {})
                    if isinstance(ag, dict) and ag.get("ratingValue"):
                        res["rt_score"] = f"{ag['ratingValue']}%"
                    break
            except Exception:
                pass

        if not res["duration"]:
            m_rt = re.search(r'\b(\d+)h\s*(\d+)m\b', html)
            if m_rt:
                res["duration"] = f"{int(m_rt.group(1)) * 60 + int(m_rt.group(2))} min"

        affs = re.findall(r'affiliate=["\']([a-z0-9\-]+)["\']', html, re.I)
        found = []
        for a in affs:
            name = STREAMING_MAP.get(a.lower())
            if name and name not in found:
                found.append(name)
        if not found and ("In Theaters" in html or "in-theaters" in html):
            found.append("Cinemas")
        if found:
            res["where_to_watch"] = ", ".join(found[:4])
    except Exception:
        pass
    return res
