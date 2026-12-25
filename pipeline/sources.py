"""One function per publisher. Each returns {'YYYY-MM-DD': float}, unsorted."""
import csv
import io
import json
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta
from functools import lru_cache

UA = "Mozilla/5.0 (compatible; economic-data-tracker/1.0)"
MONTHS = {m: i + 1 for i, m in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split())}
PUBLISHED = {}  # code -> date the publisher says its data came out, where it says so
_locks = {h: threading.Semaphore(n) for h, n in
          {"fred.stlouisfed.org": 3, "www.ons.gov.uk": 2, "ec.europa.eu": 4, "data.stats.gov.cn": 2}.items()}


def get(url, tries=4, body=None):
    lock = _locks.get(urllib.parse.urlsplit(url).hostname) or threading.Semaphore(4)
    for i in range(tries):
        try:
            with lock:
                req = urllib.request.Request(url, data=body,
                                             headers={"User-Agent": UA, "Accept": "*/*", "Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=60) as r:
                    return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (400, 403, 404) or i == tries - 1:
                raise
            time.sleep(3 * 2 ** i)
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if i == tries - 1:
                raise
            time.sleep(2 * 2 ** i)


def num(x):
    try:
        return float(str(x).replace(",", ""))
    except ValueError:
        return None


def period(p):
    """'2025', '2025-Q3', '2025-08', '2025-08-14' -> first day of the period."""
    if m := re.fullmatch(r"(\d{4})-?Q([1-4])", p):
        return f"{m[1]}-{int(m[2]) * 3 - 2:02d}-01"
    if re.fullmatch(r"\d{4}-\d\d", p):
        return p + "-01"
    if re.fullmatch(r"\d{4}", p):
        return p + "-01-01"
    return p[:10]


def fred(code):
    rows = csv.reader(io.StringIO(get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={code}").decode()))
    next(rows)
    return {r[0]: v for r in rows if len(r) > 1 and (v := num(r[1])) is not None}


@lru_cache(1)
def _pink():
    import openpyxl
    page = get("https://www.worldbank.org/en/research/commodity-markets").decode("utf8", "replace")
    m = re.search(r'https://thedocs\.worldbank\.org/[^"\s]+CMO-Historical-Data-Monthly\.xlsx', page)
    if not m:
        raise ValueError("World Bank page no longer links the monthly price file")
    ws = openpyxl.load_workbook(io.BytesIO(get(m[0])), read_only=True, data_only=True)["Monthly Prices"]
    rows = [list(r) for r in ws.iter_rows(values_only=True)]
    first = next(i for i, r in enumerate(rows) if re.fullmatch(r"\d{4}M\d\d", str(r[0])))
    head = next(r for r in rows[:first] if any(str(c).strip().startswith("Crude oil") for c in r))
    return [str(c or "").replace("*", "").strip() for c in head], rows[first:]


_pink_lock = threading.Lock()


def worldbank(code):
    with _pink_lock:
        head, rows = _pink()
    exact = [i for i, h in enumerate(head) if h.lower() == code.lower()]
    cols = exact or [i for i, h in enumerate(head) if h.lower().startswith(code.lower())]
    if len(cols) != 1:
        raise ValueError(f"{len(cols)} columns match {code!r}")
    return {f"{r[0][:4]}-{r[0][5:]}-01": v for r in rows
            if r[0] and (v := num(r[cols[0]])) is not None}


def _eurostat(code):
    dataset, q = code.split("?")
    j = json.loads(get("https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
                       f"{dataset}?format=JSON&lang=EN&{q}"))
    if "value" not in j:
        raise ValueError(f"Eurostat: {str(j)[:200]}")
    if any(n > 1 for d, n in zip(j["id"], j["size"]) if d != "time"):
        raise ValueError(f"query is not one series: {dict(zip(j['id'], j['size']))}")
    at = {v: k for k, v in j["dimension"]["time"]["category"]["index"].items()}
    return {period(at[int(i)]): float(v) for i, v in j["value"].items() if v is not None}


def eurostat(code):
    if not code.endswith("geo=EA"):
        return _eurostat(code)
    # The euro area grows; take the aggregate with the newest figures, longest history on a tie.
    best = {}
    for geo in ("EA21", "EA20", "EA", "EA19"):
        try:
            d = _eurostat(code + geo[2:])
        except (ValueError, urllib.error.HTTPError):
            continue
        if d and (not best or (max(d), len(d)) > (max(best), len(best))):
            best = d
    if not best:
        raise ValueError("no euro area aggregate")
    return best


def ecb(code):
    flow, key = code.split("/")
    text = get(f"https://data-api.ecb.europa.eu/service/data/{flow}/{key}?format=csvdata&detail=dataonly").decode()
    return {period(r["TIME_PERIOD"]): v for r in csv.DictReader(io.StringIO(text))
            if (v := num(r["OBS_VALUE"])) is not None}


def ons(code):
    # 'path/qna|pn2': the same series in two releases (first estimate, full accounts); use the newer.
    path, sets = code.rsplit("/", 1)
    j = max((json.loads(get(f"https://www.ons.gov.uk/{path}/{x}/data")) for x in sets.split("|")),
            key=lambda j: j["description"]["releaseDate"])
    released = j["description"]["releaseDate"]  # midnight UK time, so the evening before in UTC in summer
    PUBLISHED[code] = (datetime.fromisoformat(released.replace("Z", "+00:00")) + timedelta(hours=2)).date().isoformat()
    out = {}
    for r in j.get("months") or j.get("quarters") or j["years"]:
        d = r["date"].split()  # '2025 AUG', '2025 Q3'
        if len(d) > 1 and d[1][:3].upper() in MONTHS:
            k = f"{d[0]}-{MONTHS[d[1][:3].upper()]:02d}-01"
        else:
            k = period("-".join(d))
        if (v := num(r["value"])) is not None:
            out[k] = v
    return out


def boe(code):
    q = urllib.parse.urlencode({"csv.x": "yes", "Datefrom": "01/Jan/1990", "Dateto": date.today().strftime("%d/%b/%Y"),
                                "SeriesCodes": code, "CSVF": "TN", "UsingCodes": "Y", "VPD": "Y", "VFD": "N"})
    text = get("https://www.bankofengland.co.uk/boeapps/database/_iadb-fromshowcolumns.asp?" + q).decode("utf8", "replace")
    if not text.startswith("DATE"):
        raise ValueError("Bank of England did not return CSV")
    rows = csv.reader(io.StringIO(text))
    next(rows)
    return {datetime.strptime(r[0], "%d %b %Y").date().isoformat(): v for r in rows
            if len(r) > 1 and (v := num(r[1])) is not None}


def nbs(code):
    """National Bureau of Statistics of China. It renamed this endpoint in 2026 and may again."""
    freq, *parts = code.split()
    root = {"MM": "fc982599aa684be7969d7b90b1bd0e84", "SS": "a94b8b7365a94874968cabbe392cf679"}[freq]
    out = {}
    for part in reversed(parts):  # oldest first, so the newest catalogue wins an overlap
        cid, indicator = part.split("/")
        body = dict(cid=cid, indicatorIds=[indicator], daCatalogId="", showType="1", rootId=root,
                    das=[dict(text="全国", value="000000000000")],
                    dts=[f"198001{freq}-{date.today().year}{'12' if freq == 'MM' else '04'}{freq}"])
        j = json.loads(get("https://data.stats.gov.cn/dg/website/publicrelease/web/external/stream/esData",
                           body=json.dumps(body).encode()))
        if j.get("state") != 20000:
            raise ValueError(f"NBS: {j.get('message')}")
        found = {}
        for block in j["data"]:
            y, n = block["code"][:4], int(block["code"][4:6])
            v = num(block["values"][0]["value"]) if block["values"] else None
            if v is not None:
                found[f"{y}-{n if freq == 'MM' else n * 3 - 2:02d}-01"] = v
        if not found:
            raise ValueError(f"NBS returned nothing for {part}")
        out |= found
    return out


FETCH = dict(fred=fred, worldbank=worldbank, eurostat=eurostat, ecb=ecb, ons=ons, boe=boe, nbs=nbs)


def link(source, code):
    """A page where a reader can check the figure."""
    return {
        "fred": f"https://fred.stlouisfed.org/series/{code}",
        "worldbank": "https://www.worldbank.org/en/research/commodity-markets",
        "eurostat": f"https://ec.europa.eu/eurostat/databrowser/view/{code.split('?')[0]}/default/table",
        "ecb": f"https://data.ecb.europa.eu/data/datasets/{code.split('/')[0]}/{code.replace('/', '.')}",
        "ons": f"https://www.ons.gov.uk/{code.split('|')[0]}",
        "nbs": "https://data.stats.gov.cn/english/",
        "boe": f"https://www.bankofengland.co.uk/boeapps/database/fromshowcolumns.asp?SeriesCodes={code}&UsingCodes=Y&VPD=Y&CSVF=TN&Datefrom=01/Jan/2020&Dateto=now",
    }[source]
