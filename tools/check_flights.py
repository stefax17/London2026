"""Controllo giornaliero dei voli: confronta più fonti e scrive voli.json per la pagina.

Uso: python3 tools/check_flights.py  (dalla cartella del repository)

Fonti:
- Ryanair, calendario ufficiale dei voli: tutto il mese, solo per i voli FR.
- FlightStats: orari dei prossimi 2-3 giorni, anche per British Airways.
- FlightAware: voli in tempo reale (cancellazioni, ritardi stimati) negli ultimi 1-2 giorni.

Stato per volo: ok = orari confermati da almeno una fonte e nessuna fonte segnala differenze,
cambiato = orario diverso o volo cancellato, attesa = nessuna fonte vede ancora il volo,
errore = nessuna fonte raggiungibile.
"""
import datetime, json, re, sys, urllib.request

# Orari attesi in ora locale dell'aeroporto. A dicembre Londra = UTC, Italia = UTC+1.
FLIGHTS = [
    {"id": "FR2476", "fa": "RYR2476", "date": "2026-12-04", "from": "BDS", "to": "STN", "dep": "10:15", "arr": "12:15"},
    {"id": "BA572",  "fa": "BAW572",  "date": "2026-12-07", "from": "LHR", "to": "LIN", "dep": "12:35", "arr": "15:40"},
    {"id": "FR2475", "fa": "RYR2475", "date": "2026-12-07", "from": "STN", "to": "BDS", "dep": "16:15", "arr": "20:05"},
]
TZ = {"LIN": 1, "BDS": 1, "LHR": 0, "STN": 0}  # ore rispetto a UTC a dicembre
UA = {"User-Agent": "Mozilla/5.0"}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read().decode("utf-8", "ignore")


def utc_to_local(ts, airport):
    if not ts:
        return None
    t = datetime.datetime.fromtimestamp(ts, datetime.timezone.utc) + datetime.timedelta(hours=TZ.get(airport, 0))
    return t.strftime("%H:%M"), t.strftime("%Y-%m-%d")


def norm(hhmm):
    h, m = hhmm.split(":")
    return f"{int(h)}:{m}"


def compare(fl, dep, arr, src):
    """Differenze tra orari trovati (locali) e attesi."""
    diffs = []
    if dep and norm(dep) != norm(fl["dep"]):
        diffs.append(f"{src}: partenza alle {norm(dep)} invece delle {norm(fl['dep'])}")
    if arr and norm(arr) != norm(fl["arr"]):
        diffs.append(f"{src}: arrivo alle {norm(arr)} invece delle {norm(fl['arr'])}")
    return diffs


def ryanair(fl, cache={}):
    """Calendario ufficiale Ryanair: None se non è un volo FR."""
    if not fl["id"].startswith("FR"):
        return None
    y, m, d = fl["date"].split("-")
    key = (fl["from"], fl["to"], y, m)
    if key not in cache:
        cache[key] = json.loads(get(f"https://www.ryanair.com/api/timtbl/3/schedules/{fl['from']}/{fl['to']}/years/{y}/months/{int(m)}"))
    num = fl["id"][2:]
    for day in cache[key].get("days", []):
        if day["day"] == int(d):
            for f in day["flights"]:
                if f["number"] == num:
                    return {"found": True, "diffs": compare(fl, f["departureTime"], f["arrivalTime"], "Ryanair")}
    return {"found": False, "diffs": [f"Ryanair: il volo {fl['id']} non risulta più nel calendario del {int(d)}/{int(m)}"]}


def flightstats(fl):
    """FlightStats: vede i voli solo 2-3 giorni prima; None se la data non è ancora visibile."""
    y, m, d = fl["date"].split("-")
    carrier, num = fl["id"][:2], fl["id"][2:]
    html = get(f"https://www.flightstats.com/v2/flight-tracker/{carrier}/{num}?year={y}&month={int(m)}&date={int(d)}")
    mt = re.search(r"__NEXT_DATA__\s*=\s*(\{.*?\});__NEXT_LOADED_PAGES__", html, re.S)
    if not mt:
        return None
    data = json.loads(mt.group(1))
    label = datetime.date(int(y), int(m), int(d)).strftime("%d-%b")
    days = data.get("props", {}).get("initialState", {}).get("flightTracker", {}).get("otherDays", [])
    for i, day in enumerate(days):
        if day.get("date1") == label:
            for f in day.get("flights", []):
                if f.get("departureAirport", {}).get("iata") == fl["from"]:
                    return {"found": True, "diffs": compare(fl, f.get("departureTime24"), f.get("arrivalTime24"), "FlightStats")}
            if i == len(days) - 1:
                return None  # ultimo giorno della finestra: spesso è ancora vuoto, non è un segnale affidabile
            return {"found": False, "diffs": [f"FlightStats: nessun volo {fl['id']} il {int(d)}/{int(m)}"]}
    return None


def flightaware(fl):
    """FlightAware: in tempo reale, vede i voli 1-2 giorni prima; None se non ancora visibile."""
    html = get("https://www.flightaware.com/live/flight/" + fl["fa"])
    mt = re.search(r"trackpollBootstrap = (\{.*?\});\s*</script>", html, re.S)
    data = json.loads(mt.group(1))
    for f in data["flights"].values():
        for leg in f.get("activityLog", {}).get("flights", []):
            sched = (leg.get("gateDepartureTimes") or {}).get("scheduled")
            loc = utc_to_local(sched, fl["from"])
            if not loc or loc[1] != fl["date"]:
                continue
            if leg.get("cancelled"):
                return {"found": True, "diffs": ["FlightAware: volo cancellato"]}
            arr = utc_to_local((leg.get("gateArrivalTimes") or {}).get("scheduled"), fl["to"])
            res = {"found": True, "diffs": compare(fl, loc[0], arr[0] if arr else None, "FlightAware")}
            est = utc_to_local((leg.get("gateDepartureTimes") or {}).get("estimated"), fl["from"])
            if est and norm(est[0]) != norm(loc[0]):
                res["extra"] = f"partenza stimata alle {norm(est[0])}"
            return res
    return None


def check(fl):
    # volo già partito: le fonti lo tolgono dagli orari futuri, non è un cambiamento
    dep_utc = datetime.datetime.strptime(fl["date"] + " " + fl["dep"], "%Y-%m-%d %H:%M") - datetime.timedelta(hours=TZ.get(fl["from"], 0))
    if datetime.datetime.utcnow() > dep_utc + datetime.timedelta(hours=1):
        return {"status": "ok", "note": "volo già effettuato"}
    found, diffs, extra, sources, errors = False, [], [], [], 0
    for name, fn in (("Ryanair", ryanair), ("FlightStats", flightstats), ("FlightAware", flightaware)):
        try:
            r = fn(fl)
        except Exception:
            errors += 1
            continue
        if r is None:
            continue
        diffs += r["diffs"]
        if r.get("extra"):
            extra.append(r["extra"])
        if r["found"]:
            found = True
            if not r["diffs"]:
                sources.append(name)
    if diffs:
        return {"status": "cambiato", "note": "; ".join(diffs)}
    if found:
        note = "fonte " + ", ".join(sources)
        if extra:
            note += ", " + "; ".join(extra)
        return {"status": "ok", "note": note}
    if errors == 3:
        return {"status": "errore", "note": "Siti dei voli non raggiungibili"}
    return {"status": "attesa", "note": "compare negli orari 2-3 giorni prima"}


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
