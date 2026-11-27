import urllib.request,sys
UA={"User-Agent":"Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36"}
urls="""https://sportsbook.fanduel.com/navigation/nfl
https://sportsbook.fanduel.com/nfl
https://www.fanduel.com/research
https://www.fanduel.com/research/nfl/ownership-projections
https://www.fanduel.com/dfs
https://sportsbook.draftkings.com/leagues/football/nfl
https://sportsbook.draftkings.com/sites/US-SB/api/v5/eventgroups/88808?format=json
https://dknetwork.draftkings.com/nfl-ownership-projections
https://www.draftkings.com/dfs
https://www.caesars.com/sportsbook-and-casino/sports/nfl
https://www.caesars.com/sportsbook-and-casino/promo
https://www.covers.com/sport/football/nfl/odds
https://www.covers.com/sport/football/nfl/injuries
https://www.covers.com/sport/football/nfl/weather
https://www.covers.com/picks/nfl
https://kalshi.com/markets
https://docs.kalshi.com/welcome
https://api.elections.kalshi.com/trade-api/v2/markets?limit=2""".split()
for u in urls:
    try:
        r=urllib.request.Request(u,headers=UA)
        with urllib.request.urlopen(r,timeout=25) as resp:
            b=resp.read(200000); print(resp.status, len(b), u)
    except Exception as e: print("ERR", str(e)[:70], u)
