#!/usr/bin/env python3
import json, subprocess, time, os
APEX = ["betus.com.pa", "covers.com", "draftkings.com", "kalshi.com",
        "underdogsports.com", "caesars.com", "fanduel.com"]
os.makedirs("ct", exist_ok=True)
for a in APEX:
    fn = f"ct/{a}.json"
    for attempt in range(3):
        p = subprocess.run(["curl", "-sS", "-m", "120", "--compressed",
                            "-A", "recon-research/1.0",
                            f"https://crt.sh/?q=%25.{a}&output=json",
                            "-o", fn], capture_output=True, text=True)
        try:
            d = json.load(open(fn))
            if isinstance(d, list):
                print(a, "entries:", len(d), flush=True)
                break
        except Exception:
            pass
        print(a, "retry", attempt, p.stderr[:120], flush=True)
        time.sleep(8)
    time.sleep(4)
