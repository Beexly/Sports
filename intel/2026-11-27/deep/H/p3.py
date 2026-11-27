import urllib.request,re,html
UA={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126 Safari/537.36"}
for u in ["https://www.covers.com/sport/football/nfl/odds","https://www.covers.com/sport/football/nfl/player-props","https://www.covers.com/sport/nfl/weather","https://www.covers.com/sport/football/nfl/injuries"]:
    r=urllib.request.Request(u,headers=UA)
    s=urllib.request.urlopen(r,timeout=25).read(400000).decode('utf-8','ignore')
    s2=re.sub(r'<script.*?</script>','',s,flags=re.S); s2=re.sub(r'<style.*?</style>','',s2,flags=re.S)
    t=re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',s2)))
    print("###",u,len(t))
    for kw in ["Open","Line movement","Consensus","Projected","Ownership","Wind","Weather"]:
        print(" ",kw,t.find(kw))
    i=t.find("Open")
    print(t[i-200:i+500] if i>0 else t[1500:2400]); print()
