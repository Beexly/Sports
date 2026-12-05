lane: gse-night-growth
date: 2026-12-05
kind: equation-wire-receipt
status: landed
writer: gse-night-growth
mind_jsonl: not_written
mind_train: not_started
picks_settled: 0
js_hold: 63d5c908 held until Lin 1991 IEEE TIT 37:145-151 opens
source_page: https://ar5iv.labs.arxiv.org/html/2406.14814
page_status: opened
equation: (1) c_theta^{Frank}(u,v) = theta*(1-exp(-theta))*exp(-theta*(u+v)) / [1-exp(-theta)-(1-exp(-theta*u))*(1-exp(-theta*v))]^2
eng_file: docs/research/2026-10-03/engine-plan/eng/frank_copula_density.py
test_file: docs/research/2026-10-03/engine-plan/eng/test_frank_copula_density.py
note: guarded function returns None on bad input; test count 5; not a pick
