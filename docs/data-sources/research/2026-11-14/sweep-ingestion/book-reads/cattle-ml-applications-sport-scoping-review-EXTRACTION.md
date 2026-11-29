# Extraction Dossier: Machine Learning Applications in Sport - A Scoping Review (Cattle et al., Frontiers in Psychology 2026)

## Bibliographic identity (fingerprinted from the PDF itself)

- Title: Machine learning applications in sport: a scoping review.
- Authors: Antonia Cattle, Kathryn Johnston (Tanenbaum Institute for Science in Sport, University of Toronto), Alexander B. T. McAuley, Adam Kelly (RAYSD Lab, Birmingham City University), Joseph Baker (Toronto).
- Venue: Frontiers in Psychology 17:1802549, published 25 May 2026. DOI 10.3389/fpsyg.2026.1802549. Open access, CC BY. Received 3 Feb 2026, accepted 5 May 2026.
- Local files: links-2026-11-28/e3/fpsyg-17-1802549.pdf (616,233 bytes, 9 pages); text/e3-fpsyg-17-1802549.txt (69,770 chars). Read entire.

## Method and corpus

- Scoping review under Arksey and O'Malley / PRISMA-ScR, searching Scopus, SPORTDiscus and MEDLINE. From 5,419 records (5,052 after deduplication, 666 full-text assessed), 270 peer-reviewed studies published 2002 to 2024 met inclusion (ML or deep learning or neural networks, human competitive athletes, English).
- Landscape numbers: 44 countries; China 33 studies (12.22 percent), USA 31 (11.48 percent), Germany 27, Australia 26, Canada 15. Forty sports; soccer 69 studies (25.55 percent), mixed sports 24, marathon and running 22, basketball 16, tennis 11. Team sports 65.18 percent of studies. Athlete samples 46.26 percent, existing datasets 45.18 percent, image and video datasets 6.66 percent. Expert-level athletes (international, Olympic, professional) in 42.96 percent of studies.
- Twelve broad subject areas: Computer Science largest at 41.85 percent (113 studies), then Biomechanics 17.03 percent, Sport Psychology 15.55 percent, Physiology 8.88 percent, Sport Medicine 8.88 percent.

## Findings worth keeping

- Injury work is 17 percent of the corpus (prediction, prevention, diagnosis, risk assessment). The review repeats the sobering benchmark from Van Eetvelde et al. (2021): injury-risk models across 11 papers achieved AUCs from 0.52 to 0.87, i.e. from coin flip to good, with small injury counts driving instability (Hecksteden et al. 2023: gradient boosting AUC 0.61 on training and 0.62 on holdout, on 88 professional soccer players with only 51 injuries).
- Action recognition is the other mass application (classifying movements from wearables and video; tennis stroke classification up to 98 percent accuracy with SVM and random forest, Perri et al. 2022), split into activity recognition (what movement) versus form measurement (how well).
- Outcome prediction appears as one application among many, with Beal et al. (2020) on NFL classifier comparison cited as the representative design (nine algorithms, 42 features per team).
- Talent identification: psychosocial traits were as predictive as physical metrics for athlete selection in Owen et al. (2022); neural networks beat logistic regression for predicting Australian Rules draft success in Jennings et al. (2024).
- The review's central conclusion is an implementation gap: across all 270 studies, the consistent finding is a disconnect between model development and practical utility for coaches, athletes and stakeholders; reporting of populations (age, sex, level) is inconsistent enough to block transfer; the authors' prescription is interpretable models, user training, and interdisciplinary co-design, with ML supporting rather than replacing human expertise.

## Honest scope notes

- A scoping review by design does not appraise study quality; every accuracy figure is as-reported by the original authors. There are no betting, wagering, or market applications in the corpus at all, and no evaluation-discipline content (no walk-forward, calibration, or leakage discussion beyond a general data-quality warning).
- Its value to GSE is as a census of the adjacent sport-science ML literature and a check on which application areas are crowded (injury, action recognition) versus empty.

## TRANSFER / IMPLEMENTATION

- TRANSFER: the injury-prediction AUC range (0.52 to 0.87 across the reviewed literature, with the best-documented holdout result at 0.62) is the realistic prior for GSE's health layer: injury-risk signals should enter the reasoning engine as weak, wide-interval inputs, never as point adjustments. This corroborates the thin state of the sleep, fatigue and injury families found in the Nov 28 signal coverage audit.
- TRANSFER: cite the 270-study census when GSE needs to show that outcome prediction is a minority use of ML in sport and that the field's own reviewers find an implementation gap; supports the reasoning-first positioning.
- IMPLEMENTATION: none direct.
