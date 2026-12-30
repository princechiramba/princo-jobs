"""Princo Jobs: collects remote partnership roles and builds site/index.html. Python 3, no installs."""
import json, re, html, datetime, pathlib, urllib.request

# Add companies here: "Name": "careers-page-id" (the last part of their Greenhouse, Lever or Ashby address)
COMPANIES = {
 "Canonical":"canonical","Supabase":"supabase","Automattic":"automatticcareers","RevenueCat":"revenuecat",
 "SafetyWing":"safetywing","Deel":"deel","Remote":"remotecom","Oyster":"oyster","GitLab":"gitlab",
 "Camunda":"camunda","ElevenLabs":"elevenlabs","Paystack":"paystack","Stitch":"stitch",
 "Peach Payments":"peachpayments","Ozow":"ozow","BVNK":"bvnk","Carry1st":"carry1st","Electrum":"electrum",
}
ROLE = re.compile(r"partnership|alliance|\bchannel|partner (manager|sales|success|lead|development|account|director|program)|(manager|head|director|lead)\W+(of )?partners?\b|ecosystem", re.I)
NOT_ROLE = re.compile(r"(people|talent|hr|human resources|finance) (business )?partner", re.I)
GOOD = re.compile(r"south africa|africa|emea|worldwide|anywhere|global|cape town|johannesburg", re.I)
REMOTE = re.compile(r"remote|home.?based|anywhere|worldwide", re.I)

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent":"PrincoJobs/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def company_jobs(name, slug):
    """Try the three common careers systems. Returns None if none answers."""
    try:
        d = get(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs")
        return [(j["title"], name, j["location"]["name"], j["absolute_url"]) for j in d["jobs"]]
    except Exception: pass
    try:
        d = get(f"https://api.ashbyhq.com/posting-api/job-board/{slug}")
        return [(j["title"], name, " / ".join([j.get("location") or ""] + [s.get("location","") for s in j.get("secondaryLocations",[])]) + (" (Remote)" if j.get("isRemote") else ""), j["jobUrl"]) for j in d["jobs"]]
    except Exception: pass
    try:
        d = get(f"https://api.lever.co/v0/postings/{slug}?mode=json")
        return [(j["text"], name, j.get("categories",{}).get("location","") + " " + j.get("workplaceType",""), j["hostedUrl"]) for j in d]
    except Exception: return None

def board_jobs():
    out = []
    d = get("https://jobicy.com/api/v2/remote-jobs?count=100&tag=partner")
    out += [(html.unescape(j["jobTitle"]), j["companyName"], "Remote, " + j.get("jobGeo",""), j["url"]) for j in d.get("jobs",[])]
    d = get("https://remoteok.com/api")
    out += [(j["position"], j.get("company",""), "Remote, " + (j.get("location") or ""), j["url"]) for j in d if "position" in j]
    return out

def fit(location):
    """'yes' = location names SA, Africa, EMEA or worldwide. 'check' = unclear. None = not for you."""
    if not REMOTE.search(location) and not re.search("south africa|cape town|johannesburg", location, re.I): return None
    if GOOD.search(location): return "yes"
    rest = re.sub(r"remote|home.?based|fully|[^a-z]", "", location.lower())
    return "check" if not rest else None

def main():
    found, missing = [], []
    for name, slug in COMPANIES.items():
        jobs = company_jobs(name, slug)
        if jobs is None: missing.append(name)
        else: found += jobs
    try: found += board_jobs()
    except Exception as e: missing.append(f"a job board ({type(e).__name__})")

    seen_file = pathlib.Path("seen.json")
    seen = json.loads(seen_file.read_text()) if seen_file.exists() else {}
    today = datetime.date.today().isoformat()
    rows, urls = [], set()
    for title, company, loc, url in found:
        f = fit(loc)
        if not f or url in urls or not url.startswith("http") or not ROLE.search(title) or NOT_ROLE.search(title): continue
        urls.add(url)
        rows.append({"t":title,"c":company,"l":loc,"u":url,"f":f,"d":seen.setdefault(url, today)})
    rows.sort(key=lambda r: (r["d"], r["f"]=="yes"), reverse=True)
    seen_file.write_text(json.dumps(seen, indent=0))
    data = json.dumps({"day":today,"jobs":rows,"missing":missing}).replace("<","\\u003c")
    pathlib.Path("site").mkdir(exist_ok=True)
    pathlib.Path("site/index.html").write_text(PAGE.replace("__DATA__", data), encoding="utf-8")
    print(len(rows), "roles. Not reached:", missing)

PAGE = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Princo Jobs</title>
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:wght@700&family=Source+Sans+3:wght@400;600&display=swap" rel="stylesheet">
<style>
:root{color-scheme:light dark;--bg:#eef3f4;--ink:#10333b;--soft:#4d6a70;--line:#bccfd2;--new:#ffd23f}
@media(prefers-color-scheme:dark){:root{--bg:#0e262c;--ink:#e6f0f1;--soft:#9db8bd;--line:#2c4d55}}
body{margin:0 auto;max-width:46rem;padding:2rem 1rem;background:var(--bg);color:var(--ink);font:1.05rem/1.5 "Source Sans 3",sans-serif}
h1{font:700 clamp(2.5rem,10vw,4rem)/1 "Bricolage Grotesque",sans-serif;margin:0}
input,select,button{font:inherit;color:var(--ink);background:var(--bg);border:1px solid var(--line);padding:.5rem}
input,select{margin:0 .4rem .5rem 0}a{color:inherit;font-weight:600;font-size:1.2rem}
li{list-style:none;border-top:1px solid var(--line);padding:1rem 0}ul{padding:0}
small{display:block;color:var(--soft)}mark{background:var(--new);color:#10333b;padding:0 .4rem;margin-right:.5rem}
.done a{text-decoration:line-through;opacity:.6}
</style>
<h1>Princo Jobs</h1><p id="sum"></p>
<input id="q" type="search" placeholder="Search title or company" aria-label="Search">
<select id="v" aria-label="Show"><option value="all">All roles</option><option value="yes">Likely open to me</option><option value="new">New today</option></select>
<ul id="list"></ul><small id="miss"></small>
<script>
const D=__DATA__;let done=[];try{done=JSON.parse(localStorage.princo||"[]")}catch(e){}
function el(tag,text){const n=document.createElement(tag);if(text)n.textContent=text;return n}
function draw(){const s=q.value.toLowerCase(),k=v.value;list.textContent="";
const rows=D.jobs.filter(j=>(j.t+" "+j.c).toLowerCase().includes(s)&&(k=="all"||(k=="yes"&&j.f=="yes")||(k=="new"&&j.d==D.day)));
for(const j of rows){const li=el("li"),a=el("a",j.t),b=el("button",done.includes(j.u)?"Applied":"Mark applied");a.href=j.u;a.target="_blank";a.rel="noopener";
if(j.d==D.day)li.append(el("mark","New"));li.append(a,el("small",j.c+", "+j.l),el("small",(j.f=="yes"?"Likely open to you":"Check the location")+". First seen "+j.d),b);
if(done.includes(j.u))li.className="done";
b.onclick=()=>{done=done.includes(j.u)?done.filter(u=>u!=j.u):[...done,j.u];try{localStorage.princo=JSON.stringify(done)}catch(e){}draw()};list.append(li)}
if(!rows.length)list.append(el("li","No roles match. Try All roles, or check again tomorrow."))}
sum.textContent=D.jobs.length+" partnership roles, updated "+D.day;
if(D.missing.length)miss.textContent="Could not reach: "+D.missing.join(", ")+". Check these careers pages yourself.";
q.oninput=v.onchange=draw;draw();
</script></html>"""

if __name__ == "__main__":
    main()
