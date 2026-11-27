import urllib.request,re,html
UA={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126 Safari/537.36"}
urls=["https://www.caesars.com/sportsbook-and-casino/promo",
"https://www.caesars.com/sportsbook-and-casino/sports/nfl",
"https://www.covers.com/sport/football/nfl/odds",
"https://www.covers.com/sport/football/nfl/injuries",
"https://www.covers.com/sport/football/nfl/line-history",
"https://www.covers.com/picks/nfl",
"https://www.covers.com/nfl/consensus-picks",
"https://www.covers.com/sport/football/nfl/weather"]
for u in urls:
    try:
        r=urllib.request.Request(u,headers=UA)
        with urllib.request.urlopen(r,timeout=25) as resp:
            s=resp.read(300000).decode('utf-8','ignore'); code=resp.status
    except Exception as e:
        print("ERR",str(e)[:50],u); continue
    s2=re.sub(r'<script.*?</script>','',s,flags=re.S); s2=re.sub(r'<style.*?</style>','',s2,flags=re.S)
    t=re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',s2)))
    print("###",code,len(t),u); print(t[:400]); print()
