# Identification and Extraction: Advance Engineering Statistics, Simulation (exercise sheet)

## What this file actually is

- Identity: NOT a book. The PDF (877,610 bytes, 1 page) is a scanned exercise worksheet titled Simulation, authored by Dr. Hussein K. Sultan, the same lecturer named on the companion Al-Muthanna University course description form dossiered tonight. The scan carries no text layer; the page was rendered to an image and transcribed visually on 2026-11-29. Producer metadata: GPL Ghostscript 9.10, created 2017-07-20.
- Source of this copy: Garrett's Google Drive upload, downloaded 2026-11-29 via the Drive CLI; byte size verified against the Drive record. The transcription is stored as text/advance-engineering-statistics-simulatio.txt with a transcription note.

## The three exercises, transcribed in full

Question 1, department assignment simulation. One hundred students are to be assigned to five departments of a college of engineering. Probabilities of assignment: Department 1, 0.30; Department 2, 0.10; Department 3, 0.40; Department 4, 0.15; Department 5, 0.05. Task: perform the simulation and estimate the numbers assigned to the five departments. This is a multinomial simulation from a stated probability vector; the expected counts are 30, 10, 40, 15, 5, and the exercise is the random-digit mechanics of the draw.

Question 2, operation time simulation. Operation times for a job (presumably in hours) take values 0.5, 1.0, 1.5, 2.0, 2.5, 3.0 with probabilities 0.20, 0.35, 0.25, 0.10, 0.07, 0.03. Task: using random digits from the first row, simulate the operation time and estimate the average time. For reference, the exact mean of the stated distribution is 0.5(0.20) + 1.0(0.35) + 1.5(0.25) + 2.0(0.10) + 2.5(0.07) + 3.0(0.03) = 1.29 hours; the exercise's simulation estimate is checked against this.

Question 3, Poisson simulation. The number of cars passing through a city per day follows a Poisson distribution with mean 150. Task: simulate the number of cars and find the probability that exactly 160 cars pass. For reference, the exact Poisson(150) probability of 160 is approximately 0.023 (computable from the mass function); the exercise asks for the simulated estimate.

## Assessment for the shelf

- The sheet is a complete, self-contained specimen of Monte Carlo teaching at the exercise level: discrete distribution simulation by random digits, an empirical mean estimate, and an empirical probability estimate for a large-mean Poisson count. Its three target quantities each have known exact answers (multinomial expectations, mean 1.29 hours, Poisson mass near 0.023), which is the correct design for a first simulation assignment: the simulation is validated against the analytic result.
- TRANSFER: the design pattern is worth keeping as a checklist item for simulation work generally: never run a simulation whose answer is not independently known on at least one calibration case. The engine's 10,000-world simulator should carry the same discipline (analytic or brute-force checks on small cases before trusting the large run).
- Disposition: retained as an identification record. There is no further content in the file; the single page is transcribed above in full.
