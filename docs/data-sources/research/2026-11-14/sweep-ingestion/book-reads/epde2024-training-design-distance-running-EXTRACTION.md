# Extraction Dossier: Gonzalez Almaguer et al., "Training Design for Distance Running" (EPDE 2024, paper 1218)

## Bibliographic identity (from the document itself)

- Title: "Training Design for Distance Running; How to Apply Statistics, Design of Experiments, and Data Science for Active Learning in University Students"
- Authors: Carlos Alberto Gonzalez Almaguer, Veronica Saavedra Gastelum, Natalia Frias Reid, Claudia Ramirez Zubieta and Arantza Sanchez Gallardo, Tecnologico de Monterrey, Mexico
- Venue: 26th International Conference on Engineering and Product Design Education (EPDE2024), 5-6 September 2024, Aston University, Birmingham, United Kingdom. Running footer on every page: "EPDE2024/1218" - the filename 1218.pdf is the conference paper number.
- Source tonight: Garrett's upload (the same paper is distributed via the Design Society publication page). PDF produced from Microsoft Word (1218.docx) by Acrobat Distiller 24.0, 13 June 2024; PDF metadata author "NadinePearce" is the proceedings production editor, not an author.
- Length: 6 pages, complete (Sections 1-6, Acknowledgements, 10 references). Not a fragment and not a duplicate of anything else ingested tonight; it is an engineering-education paper that uses distance running as the teaching vehicle.

## Content extraction

### Framing (Sections 1-2, pp. 1-2)
Problem: long-distance race participation is booming in Mexico while sudden cardiac events rise, attributed to non-personalised training from coaches without scientific backing. The paper's dual aim: (a) a personalised, statistics-driven training design for university students, and (b) an active-learning vehicle for teaching statistics, design of experiments (DOE), and data science in the Tec21 educational model (learning activity = student engagement + disciplinary learning + competence development, per Gonzalez et al. 2021).
Physiological core: performance is governed by VO2 Max and heart rate acting through three levels - maximum aerobic capacity, effort economy (running economy), and anaerobic threshold. Data per athlete: heart rate, VO2 Max, weight, blood pressure, red/white blood cell levels, stride length, arm-stroke technique, stride.

### Baseline data mining (Section 3, pp. 2-3)
Source data: the Tec race database (race held 25 August 2019, Campus Queretaro) plus wearable data (smart watches, phone apps, cardiac bands). Fifty male and female students were invited into the "Improve your times through data science and applied statistics" program. Students built the database in Excel and Minitab, dropped non-informative columns, and computed descriptive statistics on age, start/end time, partial time, average speed.
Race statistics (Table 1, p. 3), n = 1,352 runners in the August 2019 Tec race:
- Age: mean 35.953, SD 14.06, min 14, median 34, max 103, mode 20.
- Finish time (min): mean 48.102, SD 14.34, min 18.73, median 46.98, max 102.43.
- Pace (min/km): mean 7.5067, SD 2.15, min 3.73, median 7.03, max 18.35.
- "VO2 Max" column: mean 10.134, SD 2.90, min 5.04, median 9.50, max 24.77. NOTE: these values are on the same scale as pace and are evidently derived from pace (see honesty note below); they are not physiological VO2 Max values in ml/kg/min.
Worked example given in text: men's 10k - mean 50 min 32 s, SD 28 min, winner 37 min 18 s, last finisher 1 h 36 min 7 s (p. 3).

### Training design (Section 4, pp. 3-5; a second section also numbered 5, pp. 5-6)
Diagnosis: a Cooper test on the track - 2400 m (six 400 m laps) at maximum speed, plus flexibility and strength tests, run in three mixed groups seeded by 5k times. The paper cites Pat Bradley (former US Olympic Committee physiologist): most people can hold VO2 Max pace for 8-10 minutes, a trained runner 10-12 minutes.
Training-pace formula (Equation 1, p. 4): target training time per km is computed from best time per km (BT) at a target training percentage (TTP); the printed formula is BT*Km + (1 - TTP*Km*BT*Km), which as printed is dimensionally garbled (see honesty note). Worked example: Cooper-test average of 4 min 20 s/km = 260 s; training at 65% of VO2 Max capacity gives 351 s/km = 5 min 51 s per km (260 / 0.65 = 400 would be the naive division; 351 s corresponds to a different, unstated adjustment - the paper does not reconcile this).
Maximum heart rate by age: HRmax = 220 - age (a 19-year-old: 201 bpm), p. 4.
Periodisation (Table 2, p. 5), after coach Tadeuz Kempka, four stages over 24 weeks: Stage 1 (weeks 1-6) development of aerobic resistance; Stage 2 (weeks 7-12) anaerobic training; Stage 3 (weeks 13-18) increased tolerance of lactic acid; Stage 4 (weeks 19-24) advanced anaerobic training.
DOE element: intensity parameters are modified based on heart-rate and average-speed reports to improve VO2 Max, with observed variables distance, speed, and training-ground time, using Saavedra's data-science methodology and "concatenated experiment designs" (no design matrix, factors/levels table, or ANOVA output is reported).

### Results (Section 5, p. 5)
Program ran October 2019 to February 2020, was halted by COVID-19 confinement, resumed October 2021 with a physical-conditioning stage, and in August 2022 results were received from 32 students who had resumed and followed the program. Comparing a 10 km race at sea level vs the Tec Race at 1,885 m altitude (Figure 4): average pace improved from 5 min 54 s/km to 4 min 37 s/km, and heart rate fell from 182 bpm to 154 bpm. The paper calls this "an excellent performance". No control group, no significance testing, and the altitude/sea-level comparison confounds the training effect with the venue effect.

### Conclusions (Section 6, p. 6)
Claims: statistics/DOE-based training design substantially improves athlete performance and, academically, increases engagement and learning transfer to professional work. Evidence offered is the 32-student before/after summary above plus self-reported student perceptions.

## Tags for GSE

- CONTEXT-ONLY for engine purposes: this is an education paper with a small, confounded case study. Its DOE is named but never specified (no factors, levels, design, or analysis), so there is nothing to implement.
- TRANSFER (methodological caution): the paper is a clean specimen of three failure modes GSE's own evaluation harness is built to reject - a derived metric mislabeled as a physiological one (the "VO2 Max" column tracks pace), an unreconciled worked example (260 s at 65% giving 351 s), and a headline improvement (5:54 to 4:37 per km) drawn from a comparison that changes two variables at once (training plus altitude). Useful as a citation example in GSE's "claims audit" material, not as a source of training science.
- TRANSFER (light): the four-stage, 24-week periodisation table (Kempka) and the HRmax = 220 - age thresholding are standard practice, already superseded by the library's sports-science texts.

## Honest scope note

Complete 6-page conference paper, read entire. Quantitative content is thin and partly defective: Equation 1 as printed is not dimensionally coherent; the 65% worked example (351 s) does not follow from the stated inputs by any formula shown; the Table 1 "VO2 Max" variable cannot be VO2 Max in standard units (range 5.04-24.77, distributed like pace); the results section has no inferential statistics despite the paper's DOE framing. Treat every number above as "as printed". The paper's real subject is pedagogy (teaching statistics through a running program at Tecnologico de Monterrey), and on that subject it is descriptive rather than evaluative.
