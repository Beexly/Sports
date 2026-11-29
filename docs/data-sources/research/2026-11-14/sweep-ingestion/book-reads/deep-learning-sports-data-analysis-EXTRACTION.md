# Extraction Dossier: Deep Learning Algorithms for Sports Data Analysis and Prediction in Sports Competitions (Wei)

## Bibliographic identity

- Author: Shuguang Wei (sole author). Affiliation as printed: School of Physical Education, Huanghuai University, Zhumadian City, 463000 Henan Province, China. Corresponding author email as printed: Weishuguang3995@126.com.
- Title: "Deep Learning Algorithms for Sports Data Analysis and Prediction in Sports Competitions."
- Venue: Applied Mathematics and Nonlinear Sciences, 9(1) (2024), pages 1 to 14. Publisher: Sciendo.
- DOI: 10.2478/amns-2024-0013. ISSN 2444-8656. AMS 2020 code as printed: 00A06.
- Submission info as printed (p. 1): communicated by Z. Sabir; received January 15, 2024; accepted February 22, 2024; available online April 10, 2024. That is 38 days from receipt to acceptance as printed.
- License as printed: Creative Commons Attribution alone 4.0 License (p. 1).
- Source read: the full extracted text of the 14 page PDF, all sections including references.

## Scope note

This paper claims to introduce a new method, a Puzzle-Optimized Artificial Neural Network (PO-ANN), and to beat three existing methods on Indian Premier League (IPL) cricket data. Read in full, it does not deliver that claim in a checkable form. The puzzle optimizer is described as a standalone population metaheuristic (Section 3.2.1, pp. 4 to 6), the neural network section is a generic textbook account of a three layer back propagation network (Section 3.2.2, pp. 7 to 8), and the only code shown (Algorithm 1, pp. 8 to 9) is a plain Keras classifier in which no puzzle optimization appears at all. The prediction target is never defined, no accuracy number is ever reported despite accuracy being the headline word in the abstract, and the three error metrics in the results are internally inconsistent with the binary classifier in the code. Honest depth grade, stated up front: a thin, formulaic methods paper, not a credible original method paper and not a survey. Details and the evidence for that grade are below.

## Data and design / method

### Dataset as actually described (p. 4)

- Source: past IPL match information, matches from 2008 to 2022, acquired from reference [20], which the reference list (p. 14) gives as a Kaggle dataset: "ipl complete player performance 2008 2022" (URL printed in the references).
- Size as stated in the abstract (p. 1) and in Section 3.1 (p. 4): 950 matches and 20 variables.
- The 20 variables, reproduced from Table 1 (p. 4): Match ID, City, Date, Season, MatchNumber, Team1, Team2, Venue, Tosswinner, TossDecision, SuperOver, WinningTeam, Won By, Margin, Method, Player of Match, Team1Players, Team2Players, Umpire1, Umpire2.
- League structure note (p. 4): only eight clubs compete in each IPL season, but 13 teams appear in the dataset because teams were formed and disbanded over the period. The paper names Delhi Daredevils, Mumbai Indians, Chennai Super Kings, Royal Challengers Bangalore, Kings XI Punjab, and Kolkata Knight Riders as the teams that won the most games in several seasons. No win counts are given for that claim.
- Critical dataset fact the paper never addresses: at least five of the 20 listed variables are only known after the match ends: WinningTeam, Won By, Margin, Method, and Player of Match. The paper never says which variables are inputs, which is the target, or whether the post match variables were excluded. If any of them were used as inputs, the model is reading the answer. If WinningTeam is the target, it is a multi class categorical outcome (13 possible teams), which does not match the single sigmoid output in the code (see below).

### The puzzle optimization algorithm as actually described (pp. 4 to 6)

Mechanically, as written in Section 3.2.1 and Equations (1) to (11), the Puzzle Optimization (PO) is a population based metaheuristic framed in puzzle language:

- A "community" of M candidate solutions ("puzzle pieces" / participants) is a matrix W of size M by n, where n is the number of problem variables and each row W_j is one candidate (Eq. 1, p. 5).
- Each candidate is scored by a goal (objective) function, collected in a vector E (Eq. 2, p. 5). The best participant A is the candidate with the minimum objective value, e_l = min(E) (Eq. 3, p. 5).
- Update phase 1 (Eqs. 4 to 8, p. 5): each participant is updated "according to the advice of other participants." A guiding participant HN_j is picked from the community; a coefficient J = round(1 + rand), so J is 1 or 2 (Eq. 6); the change to each dimension moves toward or away from the guide depending on whether the guide objective value E_h is better than the participant value E_j (Eq. 5); the new candidate is W_j_new = W_j + q times the change, where q is described only as "a randomly selected number in the interval" with the interval never stated (Eq. 7, p. 5; text p. 6). The new candidate is kept only if its objective is better (Eq. 8).
- Update phase 2 (Eqs. 9 to 11, p. 6): each participant copies puzzle pieces proposed by other participants. The number of pieces copied is M_o = round(0.5 times (1 minus s/S) times M), where s is the iteration counter and S is the maximum number of iterations (Eq. 9), so the number copied shrinks as iterations proceed. The copied dimensions are taken from a randomly chosen participant g (Eq. 10). Again the revised candidate is kept only if its objective improves (Eq. 11).
- The loop repeats Eqs. (3) to (11) "till final repetition" and PO is said to provide "the best quasi-optimal optimization solution" (p. 6). Figure 1 (p. 6) is a PO workflow diagram.

What is missing from that description, and never supplied anywhere in the paper: the population size M used, the maximum iteration count S used, the range of q, the objective function used for the sports problem, and, most importantly, what PO optimizes in the PO-ANN. The paper never states whether PO sets the network weights, the network topology, the hyperparameters, or anything else. The abstract claim (p. 1) that "the technique constantly modifies the weights and network topology" is not implemented or demonstrated in any equation, table, or code in the paper. No topology change mechanism appears anywhere in the text.

### The neural network as actually described (pp. 7 to 9)

- Section 3.2.2 (p. 7) is a generic account of a multi layer ANN trained by batch error back propagation: net input as a weighted sum plus bias (Eq. 12), a sigmoidal activation (Eq. 13, printed in a garbled form in the PDF text), a weight update x[t+1] = x[t] plus eta times a derivative term (Eq. 14), the derivative of an energy function E (Eq. 15), and the energy function itself as half the sum of squared output errors (Eq. 16, p. 7). Figure 2 (p. 8) is captioned "Tri-Layer of ANN."
- The worked notation on p. 7 describes an example network with input layer m_0 = 2, a layer m_1 = 2, and output layer m_p = 1 neuron. That example does not match the 20 variable dataset, and the paper never gives the actual PO-ANN architecture in this section.
- The only concrete architecture in the paper is in Algorithm 1 (pp. 8 to 9), which is captioned "Algorithm 1: PS-DNN" - a different name from PO-ANN, and a name that appears nowhere else in the paper. The code, as printed:
  - Imports TensorFlow and, from sklearn, a train test split function spelled "training_testing_spliting" and StandardScaler (p. 8). As printed, that import name would not run.
  - Loads data with placeholder calls load_sports_data() and preprocess_data(data); no real preprocessing is shown. In particular there is no encoding step for the many categorical variables in Table 1 (team names, cities, venues, player lists, umpires).
  - Splits features and labels 80/20: test_size = 0.2, random_state = 42 (p. 8). This is the only train test split specification in the paper.
  - Standardizes with StandardScaler fit on the training set (p. 8).
  - Builds a Keras Sequential model (pp. 8 to 9): Dense(64, activation relu, input_dim = number of features), Dense(32, activation relu), Dense(1, activation sigmoid).
  - Compiles with optimizer adam, loss binary_crossentropy, metrics accuracy (p. 9).
  - Trains for epochs = 10, batch_size = 32, with the test set passed as validation_data (p. 9), then evaluates and prints "Test Accuracy", and ends with a predict call on a variable X_test that is never defined in the listing (the split variables are named A_testing and B_testing).
- Nothing in Algorithm 1 calls, implements, or references the puzzle optimizer. As printed, PO-ANN and the code are two unrelated objects: a metaheuristic described in prose and equations, and a standard three layer Keras binary classifier.

### Experimental setup as actually described (p. 9)

- Section 4 opens by claiming the hyperparameters were updated "using a perceptron structure with multiple layers architecture, a large dataset, and a grid search." No grid, no searched values, and no selected hyperparameters from any search are reported anywhere.
- Environment as stated: Python with TensorFlow and scikit-learn, and a system with 16 GB of RAM. No CPU, GPU, library versions, run times, or repetition counts are given.
- Figure 3 (p. 9) is captioned "The outcome of accuracy and loss" and is described as showing accuracy and loss over epochs. No numeric accuracy or loss value from that figure is stated anywhere in the text, and the test accuracy the code prints is never reported.

### What is being predicted

The paper never defines it. The abstract (p. 1) says the work forecasts "accuracy in sports data analysis and prediction" and speaks generally of predicting sports competition outcomes. The code implies a binary label (one sigmoid output, binary crossentropy), but no variable in Table 1 is binary as listed, no label construction is described, and no class balance is given. The results section then reports regression style errors (MSE, MAE, MAPE) against "actual values" such as "real scores, player statistics" (p. 10), which is a different task from the binary classifier in the code. A reader cannot reconstruct what quantity any number in Tables 2 to 4 refers to.

## Results with numbers and page cites

All results for the proposed method are three small tables, each with the same three baselines. The baselines are named on p. 10: Back Propagation Neural Network (BPNN), Multiple Linear Regression (MLR), and De-trend cross-correlation analysis (DCCA). No baseline architecture, parameters, training procedure, data split, or citation is given for any of them; reference [21], cited for the metrics on p. 10, is the same Li (2020) BPNN paper already cited as reference [13].

### MSE (Table 2, p. 10; Figure 4, p. 10)

| Methods | Mean Squared Error |
|---|---|
| MLR | 13.78 |
| BPNN | 9.46 |
| DCCA | 15.45 |
| PO-ANN [Proposed] | 3.456 |

The prose on p. 10 prints these same values with percent signs attached ("the MLR model 13.78%, the BPNN Model - 9.46%, the DCCA model - 15.45%, and our proposed approach PO-ANN - 3.456%"). MSE is not a percentage, and the tables themselves carry no percent signs. The claimed ordering: PO-ANN lowest, then BPNN, then MLR, then DCCA highest.

### MAE (Table 3, p. 11; Figure 5, p. 11)

| Methods | Mean Absolute Error |
|---|---|
| MLR | 16.82 |
| BPNN | 7.58 |
| DCCA | 20.56 |
| PO-ANN [Proposed] | 4.57 |

The prose on p. 11 again attaches percent signs to the same values. Note the internal oddity: for MLR and DCCA the MAE exceeds the MSE on the same task (MLR: MAE 16.82 against MSE 13.78; DCCA: MAE 20.56 against MSE 15.45). That is arithmetically possible only for errors mostly below 1 in magnitude combined with some large errors, and it sits oddly next to errors of this size on an undefined target. The paper offers no error distribution, no target scale, and no units that would let a reader check any of this.

### MAPE (Table 4, p. 12; Figure 6, p. 12)

| Methods | Mean Absolute Percentage Error |
|---|---|
| MLR | 0.128 |
| BPNN | 0.098 |
| DCCA | 0.149 |
| PO-ANN [Proposed] | 0.058 |

The prose on p. 12 calls these "0.058%", "0.128%", "0.098%", and "0.149%". The MAPE formula (Eq. 19, p. 11) as printed multiplies by 10, not by 100. If the table values are fractions, PO-ANN MAPE is 5.8 percent in ordinary terms; if they are already percents, the errors are implausibly tiny next to an MSE of 3.456 on the same predictions. The paper never resolves which. Either way, a MAPE near 0.06 alongside an MAE of 4.57 would require typical actual values around 75 to 80, and no target with that scale is ever identified.

### Accuracy

There is none. Despite the abstract promising forecast accuracy, the code computing a test accuracy, and Figure 3 plotting accuracy over epochs, no accuracy figure for PO-ANN or for any baseline appears anywhere in the paper. There are also no confidence intervals, no standard deviations, no repeated runs, no significance tests, and no per season or per team breakdowns. The entire empirical case for PO-ANN is the nine baseline numbers and three proposed numbers in Tables 2 to 4 above.

### Numbers appearing only in the related works section (p. 3)

For completeness, the only other quantities in the paper are secondhand claims about other studies, not results of this paper: a test group score of 14.2 against 11.53 for an untreated group in reference [11]; a 2 to 4 percent accuracy improvement in NBA prediction in reference [12]; XGBoost at 95.2 percent accuracy in reference [14]; 222 post ACL patients with 61 percent returning to pre injury performance in reference [17]; and for VAR in reference [19], 9,732 inspections and 2,195 matches from 13 countries, an average inspection time of 22 seconds, and decision accuracy rising from 92.1 percent to 98.3 percent. None of these is connected to the PO-ANN experiments.

### Conclusion as printed (p. 12)

The conclusion restates that PO-ANN "achieves better sports data processing and prediction performance than other existing techniques," acknowledges that the IPL is its exclusive focus and that validation across a range of sports datasets is necessary, and calls for more features, regular algorithm updates, collaboration with domain specialists, and integration of real time data. No new numbers appear in the conclusion.

## Internal consistency check

- Abstract against results: the abstract (p. 1) promises a comparison "using numerous metrics, including MSE, MAE, and MAPE" and says PO-ANN "produced better outcomes." The tables do show lower errors for PO-ANN on all three metrics. But the abstract also frames the work around forecast accuracy, and no accuracy is ever reported. Partial match on the error metrics, failure on accuracy.
- Abstract against method: the abstract says the technique "constantly modifies the weights and network topology." No topology modification exists in the method, the equations, or the code. Not supported by the paper itself.
- Method against code: the method describes PO plus a generic back propagation ANN; the code (Algorithm 1, captioned PS-DNN, not PO-ANN) contains no PO at all. The two halves of the claimed method are never joined in the document.
- Architecture against data: the notation example uses 2 input neurons (p. 7); the dataset has 20 variables (p. 4); the code uses however many features preprocessing happens to produce, which is never stated. Three different answers, none reconciled.
- Task against metrics: a binary classifier (sigmoid, binary crossentropy) is evaluated, if it is evaluated at all, with regression errors on an undefined continuous sounding target. DCCA, one of the three baselines, is a cross correlation analysis technique, not a predictive model, and the paper never explains how it produced predictions that could have an MSE, MAE, or MAPE.
- Leakage: the variable list includes the match result itself (WinningTeam, Won By, Margin, Method, Player of Match). With no stated feature exclusion, the experimental design as documented cannot be cleared of target leakage.
- Baseline fairness: no baseline is specified well enough to reproduce or to judge fairness. There is nothing to show the baselines were trained on the same split, the same features, or tuned at all, despite the grid search claim on p. 9 applying, by its wording, only to the proposed ANN.
- Template signs, judged only from this document: a generic introduction and related works section in which most summarized studies (student wellbeing, ACL recovery, VAR refereeing, smartphone health data) have no bearing on the method; a methods section assembled from a standalone optimizer description, textbook ANN material, and an unrelated code snippet under a third name (PS-DNN); prose that repeats the same closing sentence ("Sports Data Analysis and Prediction in Sports Competitions were improved by the suggested method PO-ANN when compared to existing methods") after each metric; percent signs attached to non percentage metrics; and a 38 day receipt to acceptance window as printed on p. 1. Together these are the marks of a formulaic template paper rather than a worked research result.

## What transfers to GSE

- Nothing transfers as a method. There is no implementable PO-ANN here: the optimizer to network connection is never specified, the code contains no optimizer beyond Adam, and the results cannot be trusted as evidence that puzzle optimization helps sports prediction. No TRANSFER or IMPLEMENTATION tag is warranted for the proposed technique, and this dossier says that plainly rather than inventing one.
- TRANSFER (negative lesson, evaluation hygiene): the paper is a compact checklist of failure modes for GSE to screen out of any ingested method claim: undefined prediction target, post outcome variables sitting in the feature list with no exclusion statement, a headline metric (accuracy) that is plotted and coded but never numerically reported, regression metrics attached to a classification setup, percent signs on non percentage errors, and baselines named but never specified. Any external method GSE considers adopting should be required to pass the opposite of each of these before its numbers are used.
- TRANSFER (one salvageable design instinct, not from the results): the phase 2 copying count in PO, M_o = round(0.5 times (1 minus s/S) times M) (Eq. 9, p. 6), is a simple schedule that reduces population mixing as iterations proceed. That is a common cooling pattern in metaheuristics and is already standard practice; the paper adds no evidence about it. It is noted here only so the record shows the one concrete formula in the paper that is coherent as written. It does not justify implementing anything.

## Honest limits

- Of this dossier: it is built from the extracted text of the PDF. Figures 1, 3, 4, 5, and 6 are charts and diagrams whose plotted values are not in the text layer, so any numbers visible only inside those figures are not captured here. Equation (13) is garbled in the text extraction, and the MAPE factor in Eq. (19) is read as printed (times 10). The identity, tables, and prose numbers above are all directly in the text.
- Of the paper: single dataset, single sport, single league; an undefined target; possible target leakage left unaddressed; unspecified baselines; no accuracy, variance, or significance reporting; no code or data release beyond the Kaggle source link; and a method whose two named components are never actually combined in anything the reader can inspect.
- Honest depth grade: thin formulaic methods paper. It is not a survey (the related works section is a set of disconnected one paragraph summaries) and it is not a credible original method paper (the method is not joined up, the experiment is not reproducible, and the headline numbers are internally inconsistent). Its value to GSE is as a screened out source and as a negative example for evaluation hygiene, nothing more.
