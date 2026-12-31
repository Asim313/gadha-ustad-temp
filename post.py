#!/usr/bin/env python3
"""Gadha Ustad: cloud ka hissa. Mac ne jo reel Instagram ke paas pehle se tayyar rakhi hai, use waqt par post karta hai.

  python3 cloud_post.py run     is bari ki reel lagana (dobara chalane se dobara nahi lagti)
  python3 cloud_post.py test    poori jaanch, kuch POST nahi hota

Yahan koi chabi nahi hai: woh cloud environment ke "Network secrets" mein hai aur graph.facebook.com ki request mein khud lagti hai.
Cloud khud kuch yaad nahi rakhta. Kya lag chuka hai, yeh har baar Instagram se poocha jata hai.
"""
import datetime as dt, hashlib, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
T = os.environ.get("GADHA_TEST")                      # sirf test: naqli server, sirf isi computer par
if T and not re.fullmatch(r"http://127\.0\.0\.1:\d+", T): sys.exit("GADHA_TEST sirf 127.0.0.1 ho sakta hai")
IG = "1789" if T else "17841449426936434"             # @gadha_ustad
GRAPH = (T or "https://graph.facebook.com") + "/v27.0/"
NOTE = T + "/bari.json" if T else "https://raw.githubusercontent.com/Asim313/gadha-ustad-temp/HEAD/bari.json"
PK, M = dt.timezone(dt.timedelta(hours=5)), dt.timedelta(minutes=1)
SLOTS = (18, 21)
class Masla(Exception):
    def __init__(self, msg, unsure=False): super().__init__(msg); self.unsure = unsure
def now(): return dt.datetime.fromisoformat(os.environ["GADHA_NOW"] + "+05:00") if T else dt.datetime.now(PK)
def nap(s): time.sleep(.01 if T else s)
def say(m): print(f"{dt.datetime.now(PK):%H:%M:%S}  {m}", flush=True)

def http(method, url, data=None):
    """GET 3 dafa tak. POST kabhi khud dobara nahi jata: pehle Instagram se poocha jata hai."""
    h = {"User-Agent": "gadha-ustad"}; body = None
    if T: h["Authorization"] = "Bearer test-token"
    if data and method == "GET": url += "?" + urllib.parse.urlencode(data)
    elif data: body = urllib.parse.urlencode(data).encode()
    for i in range(3 if method == "GET" else 1):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=body, headers=h, method=method), timeout=60) as r: return json.loads(r.read())
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8", "replace")
            try: x = json.loads(raw).get("error") or {}
            except (ValueError, AttributeError): x = {}
            err = Masla(f"[HTTP {e.code}, code {x.get('code')}/{x.get('error_subcode')}] {x.get('error_user_msg') or x.get('message') or raw[:200]}", e.code >= 500)
            if not err.unsure: raise err
        except (OSError, ValueError) as e: err = Masla(f"raabta nahi hua: {type(e).__name__} {getattr(e, 'reason', '')}", True)
        nap(10)
    raise err
def get(path, **q): return http("GET", GRAPH + path, q)
def post(path, **q): return http("POST", GRAPH + path, q)
def status(cid): return get(cid, fields="status_code").get("status_code")
def norm(t): return re.sub(r"[^\w]+", " ", re.sub(r"#\w+", " ", (t or "").lower())).strip()
def mark(cap): return hashlib.sha256(norm((cap or "").split("\n", 1)[0]).encode()).hexdigest()[:16]
def account(): return get(f"{IG}/media", fields="id,caption,permalink,timestamp,is_ai_generated", limit="50").get("data", [])
def find(x):
    for _ in range(6):
        for m in account():
            if mark(m.get("caption")) == x["h"]: return m["id"]
        nap(10)
def when(x): return dt.datetime.fromisoformat(x["slot"])
def pick(note): return next((x for x in note["reels"] if when(x) - 8 * M <= now() < dt.datetime.fromisoformat(x["end"])), None)

def publish(cid, found):
    """Wahi tayyar cheez post karna. Jawab kho jaye to pehle Instagram se poochna, phir hi dobara koshish."""
    for i in range(2):
        try: return post(f"{IG}/media_publish", creation_id=cid)["id"]
        except Masla as e:
            for _ in range(6 if e.unsure else 1):
                if e.unsure: nap(10)
                if status(cid) == "PUBLISHED": return found()
            if not e.unsure or i: raise
def comment(mid, text):
    for _ in range(3):                                # har koshish se pehle dekhna, taake do baar na lage
        try:
            if any(norm(c.get("text")) == norm(text) for c in get(f"{mid}/comments", fields="text").get("data", [])): return "haan"
            post(f"{mid}/comments", message=text); return "haan"
        except Masla as e: say(f"Comment ka masla: {e}"); nap(10)
    return "NAHI laga, khud likh dein"
def story(x):
    try:
        st = status(x["story"])
        if st == "PUBLISHED": return "haan"
        if st != "FINISHED": return f"nahi ({st})"
        sid = publish(x["story"], lambda: None)
        if not sid: return "haan"
        ai = get(sid, fields="is_ai_generated").get("is_ai_generated"); return "haan" if ai is not False else "haan, MAGAR us par AI label nahi"
    except Masla as e: say(f"Story ka masla: {e}"); return "nahi"

def run():
    note = http("GET", NOTE); x = pick(note); t = now()
    if not note["live"]: return "posting BAND hai, kuch nahi lagaya"
    slot = next((b for h in SLOTS if (b := t.replace(hour=h, minute=0, second=0, microsecond=0)) - 8 * M <= t < b + 90 * M), None)
    if not x and not slot: return "abhi kisi reel ka waqt nahi, kuch nahi lagaya"
    if not x and not note["baqi"]: return "sab reels lag chuki hain, nayi reels tayyar karein"
    if not x:
        for m in account():
            if mark(m.get("caption")) in note["purani"] and dt.datetime.strptime(m["timestamp"], "%Y-%m-%dT%H:%M:%S%z") >= slot - 16 * M: return f"is bari ki reel Mac laga chuka hai {m.get('permalink')}"
        if note["reels"] and slot < min(map(when, note["reels"])): return f"is bari mein koi reel nahi, agli {min(map(when, note['reels'])):%d %B %H:%M}"
    while not x:                                      # Mac abhi abhi on hua ho to thora intezar
        if T or now() > slot + 3 * M: raise Masla("is bari ki reel tayyar nahi thi. Mac 10 minute on karein, reel agli bari par jaye gi")
        nap(40); note = http("GET", NOTE); x = pick(note)
    say(f"Reel {x['n']:02d}, {when(x):%H:%M} ki bari"); st = status(x["container"])
    for _ in range(12):
        if st != "IN_PROGRESS": break
        nap(15); st = status(x["container"])
    if st == "PUBLISHED": say("Pehle lag chuki hai, sirf comment aur Story dekhta hoon"); mid = find(x)
    elif st != "FINISHED": raise Masla(f"reel {x['n']:02d} Instagram ke paas tayyar nahi ({st}). Mac on karein")
    else:
        ours = {y["h"] for y in note["reels"]} | set(note["purani"])
        for m in account():
            h = mark(m.get("caption"))
            if h == x["h"]: return f"reel {x['n']:02d} account par pehle se hai {m.get('permalink')}, dobara nahi lagayi"
            if h in ours and m.get("is_ai_generated") is not True: raise Masla(f"pichli reel par AI label nahi hai, is liye nayi nahi lagayi: {m.get('permalink')}")
        wait = (when(x) - now()).total_seconds()
        if wait > 0: say(f"{when(x):%H:%M} ka intezar"); nap(wait)
        try: note = http("GET", NOTE)                 # aakhri lamhe mein 'pause' ya 'skip' to nahi hua?
        except Masla as e: say(f"Note dobara nahi mila, pehle wala theek hai: {e}")
        if not note["live"] or x["container"] not in [y["container"] for y in note["reels"]]: return f"reel {x['n']:02d} rok di gayi, nahi lagayi"
        mid = publish(x["container"], lambda: find(x))
    if not mid: raise Masla(f"reel {x['n']:02d} lag gayi, magar account ki list mein nahi mili. Phone par dekh lein")
    m = get(mid, fields="permalink,is_ai_generated"); ai = m.get("is_ai_generated") is True; say(f"LAG GAYI {m.get('permalink')}")
    out = f"reel {x['n']:02d} lag gayi {m.get('permalink')}, comment {comment(mid, x['comment'])}"
    if not ai: raise Masla(out + ", MAGAR AI label ki tasdeeq nahi hui. Phone par label dekhein")
    return out + ", AI label haan" + (f", Story {story(x)}" if x.get("story") and note["stories"] else "")

def test():
    ok = True
    def step(name, f):
        nonlocal ok
        try: print(f"THEEK   {name}: {f()}", flush=True)
        except Exception as e: ok = False; print(f"GHALAT  {name}: {type(e).__name__} {e}", flush=True)
    def post_auth():
        """Adhoori request (video ke baghair): kuch ban ya post nahi sakta. Jawab se pata chalta hai ke chabi aur request dono Instagram tak sahi pohanchi."""
        try: post(f"{IG}/media", media_type="REELS")
        except Masla as e:
            if "video_url is required" in str(e): return "chabi aur request dono sahi pohanchi"
            raise
        raise Masla("jawab samajh nahi aaya")
    N = {}
    step("waqt", lambda: f"{now():%Y-%m-%d %H:%M} Pakistan, Python {sys.version.split()[0]}")
    step("Mac ka note", lambda: (N.update(http("GET", NOTE)), f"{'CHALU' if N['live'] else 'BAND'}, {len(N['reels'])} tayyar, {N['baqi']} baqi")[1])
    step("account", lambda: f"@{get(IG, fields='username')['username']}, {len(account())} posts")
    step("post ki ijazat", post_auth)
    step("comments parhna", lambda: f"{len(get(account()[0]['id'] + '/comments', fields='text').get('data', []))} mile")
    for x in N.get("reels", []):
        def one(x=x):
            a, b = status(x["container"]), status(x["story"]) if x.get("story") else "nahi hai"
            if a != "FINISHED" or b not in ("FINISHED", "nahi hai"): raise Masla(f"reel {a}, Story {b}")
            return f"reel {a}, Story {b}, waqt {x['slot'][:16]}"
        step(f"tayyar reel {x['n']:02d} (POST NAHI hui)", one)
    return ok

if __name__ == "__main__":
    c = sys.argv[1] if len(sys.argv) > 1 else ""
    if c == "test": ok = test(); print("NATEEJA:", "sab theek, kuch POST nahi hua" if ok else "masla hai, kuch POST nahi hua"); sys.exit(not ok)
    if c != "run": sys.exit(__doc__)
    try: print("NATEEJA:", run())
    except Masla as e: print(f"NATEEJA: NAKAAM. {e}"); sys.exit(1)
