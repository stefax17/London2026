"""Controllo giornaliero dei voli: legge FlightAware e scrive voli.json per la pagina.

Uso: python3 tools/check_flights.py  (dalla cartella del repository)
Stato per volo: ok = orari confermati, cambiato = orario diverso o volo cancellato,
attesa = il volo non è ancora nell'elenco (FlightAware mostra solo i prossimi 1-2 giorni).
"""
import datetime, json, re, sys, urllib.request

# Orari attesi in UTC (a dicembre Londra = UTC, Italia = UTC+1)
FLIGHTS = [
    {"id": "BA569",  "fa": "BAW569",  "date": "2026-12-04", "from": "LIN", "to": "LHR", "dep": "11:40", "arr": "13:40"},
    {"id": "FR2476", "fa": "RYR2476", "date": "2026-12-04", "from": "BDS", "to": "STN", "dep": "09:15", "arr": "12:15"},
    {"id": "BA572",  "fa": "BAW572",  "date": "2026-12-07", "from": "LHR", "to": "LIN", "dep": "12:35", "arr": "14:40"},
    {"id": "FR2475", "fa": "RYR2475", "date": "2026-12-07", "from": "STN", "to": "BDS", "dep": "16:15", "arr": "19:05"},
]

def fetch(ident):
    req = urllib.request.Request("https://www.flightaware.com/live/flight/" + ident, headers={"User-Agent": "Mozilla/5.0"})
    html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")
    m = re.search(r"trackpollBootstrap = (\{.*?\});\s*</script>", html, re.S)
    data = json.loads(m.group(1))
    out = []
    for f in data["flights"].values():
        out += f.get("activityLog", {}).get("flights", [])
    return out

TZ = {"LIN": 1, "BDS": 1, "LHR": 0, "STN": 0}  # ore rispetto a UTC a dicembre

def hm(ts):
    return datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).strftime("%H:%M") if ts else None

def local(hhmm, airport):
    """Orario UTC "HH:MM" -> ora locale dell'aeroporto, per i messaggi sulla pagina."""
    if not hhmm:
        return "?"
    h, m = map(int, hhmm.split(":"))
    return f"{(h + TZ.get(airport, 0)) % 24}:{m:02d}"

def check(fl):
    try:
        legs = fetch(fl["fa"])
    except Exception as e:
        return {"status": "errore", "note": "FlightAware non raggiungibile"}
    for leg in legs:
        dep = (leg.get("gateDepartureTimes") or {}).get("scheduled")
        if not dep:
            continue
        day = datetime.datetime.fromtimestamp(dep, datetime.timezone.utc).strftime("%Y-%m-%d")
        if day != fl["date"]:
            continue
        o = leg["origin"].get("iata"); d = leg["destination"].get("iata")
        sdep = hm(dep); sarr = hm((leg.get("gateArrivalTimes") or {}).get("scheduled"))
        edep = hm((leg.get("gateDepartureTimes") or {}).get("estimated"))
        if leg.get("cancelled"):
            return {"status": "cambiato", "note": "Volo cancellato"}
        diffs = []
        if (o, d) != (fl["from"], fl["to"]):
            diffs.append(f"tratta {o}→{d}")
        if sdep != fl["dep"]:
            diffs.append(f"partenza alle {local(sdep, fl['from'])} invece delle {local(fl['dep'], fl['from'])} (ora locale)")
        if sarr and sarr != fl["arr"]:
            diffs.append(f"arrivo alle {local(sarr, fl['to'])} invece delle {local(fl['arr'], fl['to'])} (ora locale)")
        if diffs:
            return {"status": "cambiato", "note": "; ".join(diffs)}
        note = "Orari confermati"
        if edep and edep != sdep:
            note += f", partenza stimata alle {local(edep, fl['from'])}"
        return {"status": "ok", "note": note}
    return {"status": "attesa", "note": "Non ancora nell'elenco dei voli (compare 1-2 giorni prima)"}

def main():
    res = {"checked": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "flights": {}}
    for fl in FLIGHTS:
        res["flights"][fl["id"]] = check(fl)
    with open("voli.json", "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 1 if any(v["status"] == "cambiato" for v in res["flights"].values()) else 0

if __name__ == "__main__":
    sys.exit(main())
