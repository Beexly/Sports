import re,html,json,urllib.request
paths=["/props","/track","/trends","/parlay-mri","/sgp-projections","/optimizer","/weather","/clv","/calibration","/stats","/stats/compare","/bookgrade","/data","/vault","/tools/line-movement","/fantasy/dfs","/standings","/matchups","/slate","/today","/board","/picks","/packages","/pricing","/record","/injury-report","/injuries","/api/odds","/llms.txt","/.well-known/ai-plugin.json","/feed.xml","/rss.xml"]
out={}
for p in paths:
    try:
        r=urllib.request.Request("https://www.galaxysportsedge.com"+p,headers={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
        with urllib.request.urlopen(r,timeout=25) as resp:
            raw=resp.read().decode('utf-8','ignore'); code=resp.status
    except Exception as e:
        out[p]={"code":str(e)[:80]}; continue
    s=re.sub(r'<script.*?</script>','',raw,flags=re.S); s=re.sub(r'<style.*?</style>','',s,flags=re.S)
    t=re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',s)))
    out[p]={"code":code,"len":len(t),"text":t[:1400]}
open("surfaces_gse.json","w").write(json.dumps(out,indent=1))
for k,v in out.items(): print(k,v.get("code"),v.get("len"))
