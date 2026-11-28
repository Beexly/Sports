# Ad libraries - the wall, and what is reachable

One paragraph: all three ad libraries are login or JS walls to a plain client, so `ads.db` stayed empty this run.
Meta Ad Library needs a session for anything beyond a single keyword page, Google Ads Transparency is a
client-rendered app, and TikTok Creative Center gates behind an account. The affiliate-code table in dossier A is
the nearest substitute and is complete for codes, if not for creative volume.

| library | wall | reachable without auth |
|---|---|---|
| Meta Ad Library | session for bulk, JS for the page | one keyword view, no paging |
| Google Ads Transparency | client-rendered app | no |
| TikTok Creative Center | account | no |

## What the codes already show

Every book's promotion runs through per-affiliate codes - `COVERS350`, `CBSSPORTS2`, `FOXDYW`, `MAX60`,
`UDPROMO` - not a house code. That is the modal creative shape in this category: a third party's endorsement
carries the offer, and the book never advertises a code it owns.

## To finish it

Browser-driven paging on the Meta library per book, one session, ~200 ads each at 20 a page. That is a
`browser_exec` loop with a scroll-and-collect, not an API job - roughly an hour of wall clock for 1,400 rows.
