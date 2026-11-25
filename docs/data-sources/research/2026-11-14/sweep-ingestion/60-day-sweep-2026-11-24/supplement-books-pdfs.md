# Supplement A: Books and Papers Collections Missed by the 60-Day Master Sweep

Window: 2026-09-25 to 2026-11-24. Built 2026-11-24 night as a supplement to SWEEP-60DAY-MASTER-2026-11-24.md.

Method: every collection below was re-counted from the files on disk with find and wc during this pass. Where a count from the completeness audit (audit-completeness.md) disagrees with the recount, the recount governs and the disagreement is stated in the collection section. Enumerations are complete filename lists taken from find output, sorted.

---

## M1. corpus-intelligence (GSE Intelligence Program, 2026-10-02)

- Path: ~/workspace/corpus-intelligence/
- Verified counts: 3,736 files total, 16,472,730 bytes. By subdir: briefs/ 3,457 files, chunks/ 130, deep/ 89, maps/ 11, handoff/ 40, intake/ 7, plus 2 top-level files (c04-status.md, c09-filelist.txt).
- Briefs: 3,444 files match the .brief.md pattern (the remaining 13 files in briefs/ are reader logs and one stray variant). Briefs are organized into 11 chunk folders (c01 to c10 plus c07d) with per-chunk brief counts: c01 359, c02 300, c03 352, c04 315, c05 312, c06 300, c07 300, c07d 300, c08 308, c09 299, c10 299.
- Unique briefed documents: 3,053, counted by unique brief filename slug (title portion), which matches the audit figure exactly. Counted by the source path embedded in each brief header line, the figure is 3,040; the 13-file difference is header naming variance, not missing briefs.
- What it is: a briefing program run 2026-10-02 over the research paper corpus held in the Sports docs tree (chiefly the arXiv deep dossier set dated 2026-09-21). Reader agents worked chunk by chunk and wrote one brief per source document. A brief is a structured one-document intelligence note with fixed sections: what the paper is in one or two sentences with a reader verdict, key metrics and methods with formulas, data sources named, findings stated as numbers and facts, intelligence connections tagged to GSE signal families (QB behavior, coaching, offensive line, trust signal, scheme, other), and a closing engine-actionable yes or no with a one-line reason. Sample verified this pass: the brief on Functional Ratings in Sports (arXiv:1908.00939v1) carries the full least squares functional rating model, its NCAA basketball data basis, the scalar rating table, and a REJECT verdict with reasons.
- Supporting material: maps/ holds 11 corpus maps, one per chunk (c01-map.md through c10-map.md plus c07d-map.md). deep/ holds 89 files of synthesis waves for chunks c03, c04, and c09: verified claims, syntheses, challenges, buildable systems, plus working files. handoff/ holds 40 files including the program document gse-intelligence-program-2026-10-02.md, reasoning-depth-spec.md, and an HF open-models survey. intake/ holds 7 files: an intake registry plus six X-source intake notes. chunks/ holds 130 chunk working files. c04-status.md records 300 of 300 c04 files briefed.
- Relation to the main sweep: the main sweep inventoried the arXiv program tree itself (the source dossiers) but never named this tree. This is a distinct derived collection: 3,053 documents briefed out of that corpus, with synthesis and handoff layers on top. It does not add new source papers; it adds a full analysis layer over papers the sweep already counts elsewhere.


---

## M3. research-library (book and PDF hunt work product, 2026-11-04 to 2026-11-07)

- Path: ~/workspace/research-library/
- Verified counts: 1,118 files total, 7,785,071,553 bytes for the whole tree (both match the audit). PDF total for the whole tree: 420 files, 6,679,661,440 bytes.
- AUDIT CORRECTION: the audit states 420 PDF files with 2,816,293,362 bytes under pdfs/. That placement and byte figure are wrong. Recount: pdfs/ itself holds 209 PDFs (2,179,099,337 bytes) plus 24 non-PDF dataset files (MIT OCW course zips, UCI, GroupLens, Criteo, Olist, NFLverse and similar CSV and zip datasets), 233 files in total. The GAP-HUNT document inside the collection confirms the same figure in its own words: 233 files in pdfs/, 209 PDFs. The remaining 211 PDFs sit in three dated sub-collections: mega-sweep-2026-11-06 holds 205, skeleton-books-2026-11-06 holds 4, wayback-retry-2026-11-07 holds 2. The audit total of 420 is correct only as a whole-tree count.
- What it is: the work product of the research-library book and PDF hunt goal, built 2026-11-04 to 2026-11-07. Index documents at the top level: INDEX-BATCH-1.md, INDEX-BATCH-2.md, INDEX-BATCH-2B.md, INDEX-BATCH-3.md, INDEX-MARKETING.md, GAP-HUNT-2026-11-05.md (13,537 bytes; a gap re-attack pass recording 25 gaps closed, 2 located, about 40 still open with routes named), REPO-CATALOG.md (14,310 bytes, 21 github.com mentions), HERMES-USE-CASES.md, and lane files for the SEO funnel, deep books, patents and datasets. PDF file dates run 2026-11-04 to 2026-11-07.
- Enumeration: all 420 PDF filenames follow, grouped by the four areas that hold them. pdfs/ is a flat folder. The mega-sweep group is split by its book subfolders.

### M3 enumeration: pdfs/ (209 files, flat)

- Abe-2009-CountingYourCustomersOneByOne-HBParetoNBD.pdf
- AggarwalEtAl-2024-GEO-GenerativeEngineOptimization.pdf
- AlbertBarabasi-2002-StatisticalMechanicsComplexNetworks.pdf
- Alon-2007-NetworkMotifsTheoryExperimental.pdf
- Amazon-US6029141-CustomerReferralSystem.pdf
- Amazon-US6266649-ItemToItemCF.pdf
- AngelopoulosBates-2023-GentleIntroductionConformal.pdf
- Ascarza-2018-RetentionFutility.pdf
- BabicRosarioEtAl-2016-ElectronicWordOfMouthSalesMetaAnalysis.pdf
- Bailey-2017-ProbabilityOfBacktestOverfitting.pdf
- BaileyLopezdePrado-2014-DeflatedSharpeRatio.pdf
- Bajaj-2016-MSMARCO.pdf
- Barabasi-2016-NetworkScience.pdf
- Barber-2023-ConformalBeyondExchangeability.pdf
- BartonZlatevskaOppewal-2022-ScarcityTacticsMetaAnalysis.pdf
- Bass-1969-NewProductGrowthModel.pdf
- Bengio-Courville-Vincent-Representation-Learning.pdf
- BergmeirHyndmanKoo-2018-TimeSeriesCrossValidation.pdf
- BertrandKarlanMullainathanShafirZinman-2010-WhatsAdvertisingContentWorth.pdf
- BetterCollective-US11681937-RealTimeBetWinProbability.pdf
- Bishop-2006-PatternRecognitionAndMachineLearning.pdf
- BlakeNoskoTadelis-2015-PaidSearchEffectivenessEBay.pdf
- Blei-Ng-Jordan-2003-Latent-Dirichlet-Allocation.pdf
- BoydVandenberghe-2004-ConvexOptimization.pdf
- Bprotocol-US11107049-ExchangingEvaluatingVirtualCurrency.pdf
- BrandIsraeliNgwe-2025-UsingLLMsForMarketResearch-MSI-25-136.pdf
- BrinPage-1998-AnatomyLargeScaleSearchEngine.pdf
- BrownReade-2019-WisdomAmateurCrowds.pdf
- BrownYang-2019-WisdomLargeSmallCrowds.pdf
- Busso-2017-IndirectResponseSecondarySignalModel.pdf
- Catapult-US10372975-ManagingMechanicalStress.pdf
- CervoneDamourBornnGoldsberry-2016-EPVBasketball.pdf
- Choi-Varian-Predicting-the-Present-Google-Trends.pdf
- Climate-US11009625-WeatherInsightsCalibration.pdf
- Crooks-1999-EntropyProductionFluctuationTheorem.pdf
- Cunningham-2021-CausalInferenceTheMixtape.pdf
- Cuturi-2013-SinkhornDistances.pdf
- Dawes-2009-BrandLoyaltyUKSportswearMarket.pdf
- DeisenrothFaisalOng-2020-MathematicsForMachineLearning.pdf
- Diebold-2015-ComparingPredictiveAccuracyTwentyYearsLater.pdf
- DiemertBetleiRenaudinAmini-2021-UpliftBenchmarkCriteo.pdf
- DimitriadisGneitingJordan-2021-StableReliabilityDiagrams.pdf
- DixonColes-1997-ModellingAssociationFootballScores.pdf
- Durrett-2019-ProbabilityTheoryAndExamples.pdf
- Durrett-EssentialsOfStochasticProcesses.pdf
- Efron-Hastie-2016-Computer-Age-Statistical-Inference.pdf
- EfronHastie-2016-ComputerAgeStatisticalInference.pdf
- Ehtesham-2025-AgentInteroperabilityProtocolsSurvey.pdf
- Embrechts-1999-CorrelationDependenceRiskPitfalls.pdf
- EscherEtAl-2026-PreciseJustBelowRoundPrices.pdf
- EspositoEtAl-2009-NonequilibriumFluctuationsCountingStatistics.pdf
- FaderHardie-2007-HowToProjectCustomerRetention.pdf
- FaderHardie-2010-CustomerBaseValuationContractualSetting.pdf
- FaderHardieLee-2005-BGNBD-CountingYourCustomers.pdf
- FaderHardieLee-2005-RFM-CLV-IsoValueCurves.pdf
- FaderHardieLee-2019-BGNBDStepByStepDerivation.pdf
- FaderHardieLiuDavinSteenburgh-2018-RetentionRevisitedBdW.pdf
- FaderHardieShang-2010-CustomerBaseAnalysisDiscreteTime-BGBB.pdf
- Fernandez-Salmeron-BayesChess-Bayesian-Networks.pdf
- FerrellTsaiYang-2011-ModelingTheCellCycle.pdf
- Fogg-2002-ProminenceInterpretationTheory.pdf
- Fogg-2009-BehaviorModelPersuasiveDesign.pdf
- FoggEtAl-2002-HowPeopleEvaluateWebSiteCredibility.pdf
- Frazzini-Kabiller-Pedersen-Buffetts-Alpha.pdf
- Gabbett-2016-TrainingInjuryPreventionParadox.pdf
- GarciaPalacios-2007-StochasticProcessesBrownianMotion.pdf
- Gasparrini-2014-DistributedLagNonLinearModels.pdf
- Genevay-2018-LearningGenerativeModelsSinkhorn.pdf
- Georgeot-Giraud-Go-as-a-Complex-Network.pdf
- Glickman-1999-GlickoRatingSystem.pdf
- Glickman-2022-Glicko2WorkedExample.pdf
- Gneiting-2007-ProbabilisticForecastsCalibrationSharpness.pdf
- GneitingRaftery-2007-StrictlyProperScoringRules.pdf
- GodahewaBergmeirWebbHyndmanMonteroManso-2021-MonashTimeSeriesForecastingArchive.pdf
- GoelAndersonHofmanWatts-2016-StructuralVirality.pdf
- Google-US8572075-EvaluatingSearchScoringFunctions.pdf
- Google-US8938463-ImplicitFeedbackPresentationBias.pdf
- GordonZettelmeyerBhargavaChapsky-2019-AdvertisingMeasurementFacebook.pdf
- GrinsteadSnell-1997-IntroductionToProbability.pdf
- Guo-2017-OnCalibrationModernNeuralNetworks.pdf
- GuptaLehmannStuart-2004-ValuingCustomers.pdf
- Haddad-2017-SessionRPEMethodTrainingLoadMonitoring.pdf
- Hastie-Tibshirani-Wainwright-2015-Statistical-Learning-with-Sparsity.pdf
- HastieTibshiraniFriedman-2009-ElementsOfStatisticalLearning.pdf
- HastieTibshiraniWainwright-2015-StatisticalLearningWithSparsity.pdf
- HegartyWhelan-2024-BettingMarketEfficiency.pdf
- HermleMartini-2022-AsymmetricBudgetSplitAdReturns.pdf
- HernanRobins-2020-CausalInferenceWhatIf.pdf
- Heuer-1999-PsychologyOfIntelligenceAnalysis.pdf
- Heusch-2026-StructuralEstimationMMMGeoExperiments.pdf
- HingEtAl-2025-HighCostDirectMarketing.pdf
- HingEtAl-2026-WildWestAffiliateMarketing.pdf
- Hunter-2004-MMAlgorithmsBradleyTerry.pdf
- HyndmanKoehler-2006-AnotherLookForecastAccuracyMASE.pdf
- IBM-US7483986-SelfOrganizingMultiAgentTopology.pdf
- Intel-US11049031-PredictSportsInjuries.pdf
- Intellions-US7330839-DynamicPricing.pdf
- JamesWittenHastieTibshirani-2021-IntroductionStatisticalLearning.pdf
- JamesWittenHastieTibshiraniTaylor-2023-IntroductionStatisticalLearningPython.pdf
- Jarzynski-2011-EqualitiesInequalitiesSecondLaw.pdf
- Jiang-2022-SystematicReviewWorkloadInjuryRiskSoccer.pdf
- JinWangSunChanKoehler-2017-BayesianMediaMixModeling.pdf
- KahnemanTversky-1979-ProspectTheory.pdf
- Kardar-2013-LectureNotesStatisticalMechanicsParticles-Lectures7-26-Supplement.pdf
- Kardar-2013-LectureNotesStatisticalMechanicsParticles.pdf
- Kelly-1956-NewInterpretationInformationRate.pdf
- KimMaslowskaTamaddoni-2019-SponsorshipDisclosureParadox.pdf
- KimTyson-2020-MisuseMichaelisMentenRateLawTQSSA.pdf
- Kitano-2002-SystemsBiologyBriefOverview.pdf
- Kontro-2025-ThreeDimensionalImpulseResponseModel.pdf
- Kumar-2026-GEOAtScale-BrandVisibility.pdf
- Kumyaito-2018-PlanningSportsTrainingBanisterPSO.pdf
- KunzelSekhonBickelYu-2019-MetalearnersHTE.pdf
- LeCun-etal-1989-Handwritten-Digit-Recognition-Backprop.pdf
- Lei-2018-DistributionFreePredictiveInference.pdf
- LeskovecAdamicHuberman-2007-DynamicsOfViralMarketing.pdf
- LewisRao-2015-UnfavorableEconomicsAdvertisingReturns.pdf
- LiBeloLi-2025-RewardUncertaintySocialReferrals.pdf
- Longitude-US6321212-DemandBasedAdjustableReturn.pdf
- Luo-2025-AgentLightning.pdf
- MIT-OCW-18-05-Reading-Probability.pdf
- MIT-OCW-18-05-Reading-Statistics.pdf
- MIT-OCW-18-440-LectureNotes.pdf
- MIT-US7599876-ElectronicMarketMaker.pdf
- MacKay-2003-InformationTheoryInferenceLearningAlgorithms.pdf
- MakridakisSpiliotisAssimakopoulos-2018-StatisticalVsMLForecasting.pdf
- MakridakisSpiliotisAssimakopoulos-2022-M5AccuracyCompetition.pdf
- Manning-Raghavan-Schuetze-2009-Introduction-to-Information-Retrieval.pdf
- ManningRaghavanSchutze-2008-IntroductionToInformationRetrieval.pdf
- Mellers-2015-IdentifyingCultivatingSuperforecasters.pdf
- Microsoft-US7664735-SearchDiversityRanking.pdf
- Microsoft-US8503720-HumanBodyPoseEstimation.pdf
- MillerSanjurjo-2018-SurprisedByTheHotHand.pdf
- Milo-2002-NetworkMotifs.pdf
- MonteroMansoAthanasopoulosHyndmanTalagala-2020-FFORMA.pdf
- Murphy-2022-ProbabilisticMachineLearningIntroduction.pdf
- Murphy-2023-ProbabilisticMachineLearningAdvancedTopics.pdf
- NgWangDai-2021-BayesianTimeVaryingCoefficientMMM.pdf
- Nikolopoulos-2021-SuperforecastingRealityCheck.pdf
- OCeallaighEtAl-2025-InducementsSportsGambling.pdf
- OpenStax-2018-Biology2e.pdf
- OpenStax-2019-Chemistry2e.pdf
- OpenStax-2022-AnatomyAndPhysiology2e.pdf
- OpenStax-UniversityPhysics-Volume1.pdf
- OpenStax-UniversityPhysics-Volume2.pdf
- OpenStax-UniversityPhysics-Volume3.pdf
- Overwijk-2022-ClueWeb22.pdf
- PageBrinMotwaniWinograd-1999-PageRankTechReport.pdf
- Patton-2012-ReviewCopulaModelsEconomicTimeSeries.pdf
- Pearl-2009-CausalInferenceInStatisticsOverview.pdf
- PeyreCuturi-2019-ComputationalOptimalTransport.pdf
- QianEtAl-2026-LLMsTxt-ManifestAssistedRetrieval.pdf
- Robertson-Zaragoza-2009-Probabilistic-Relevance-Framework-BM25.pdf
- RobynMMM-2024-Paper.pdf
- Romano-2019-ConformalizedQuantileRegression.pdf
- SAP-US7437703-EnterpriseMultiAgentSystem.pdf
- SahniWheelerChintagunta-2018-PersonalizationEmailMarketing.pdf
- SavolainenEtAl-2025-GamblingAdvertisingOnline.pdf
- SchmittSkieraVandenBulte-2011-ReferralProgramsCustomerValue-WP.pdf
- SecondSpectrum-US10521671-SpatiotemporalPatternRecognition-Parent.pdf
- SecondSpectrum-US10755102-SpatiotemporalPatternRecognition.pdf
- Seifert-2012-StochasticThermodynamics.pdf
- Sethna-2021-StatisticalMechanicsEntropyOrderParametersComplexity.pdf
- ShaferVovk-2008-TutorialConformalPrediction.pdf
- ShalevShwartzBenDavid-2014-UnderstandingMachineLearning.pdf
- Singh-2025-AIAgentRegistrySolutions.pdf
- SnowbergWolfers-2010-FavoriteLongshotBias-NBER15923.pdf
- Sony-US11244457-ImageProcessing.pdf
- Sportzco-US7715982-MonitoringSports.pdf
- Stanford-Dembo-ProbabilityTheory-STAT310-LectureNotes.pdf
- Stanford-US6285999-PageRank.pdf
- Stats-US12299852-BodyPoseTrackingBroadcast.pdf
- Stats-US8482612-LocationTracking.pdf
- StatsLLC-US12367244-SpatialDataSportsPredictions.pdf
- StraussEtAl-2025-PatreonEarningsInequality.pdf
- SuttonBarto-2018-ReinforcementLearningIntroduction.pdf
- SyvertsenEtAl-2022-GamblingExposureProblemGambling.pdf
- ThakurEtAl-2021-BEIR-HeterogeneousBenchmark.pdf
- Thaler-1985-MentalAccountingConsumerChoice.pdf
- Therneau-2024-SurvivalAnalysisInR-Vignette.pdf
- Thorp-2006-KellyCriterionBlackjackSportsBettingStockMarket.pdf
- Tibshirani-2019-ConformalCovariateShift.pdf
- Tong-FluidMechanics-LectureNotes.pdf
- Tong-KineticTheory-LectureNotes.pdf
- Tong-StatisticalPhysics-LectureNotes.pdf
- Touchette-2009-LargeDeviationApproachStatisticalMechanics.pdf
- Train-2003-DiscreteChoiceMethodsWithSimulation.pdf
- TurnerFirth-2012-BradleyTerryModelsInR.pdf
- TverskyKahneman-1974-JudgmentUnderUncertainty.pdf
- TverskyKahneman-1981-FramingOfDecisions.pdf
- TysonNovak-2015-ModelsInBiologyCellCycle.pdf
- USGovernment-2009-TradecraftPrimerStructuredAnalyticTechniques.pdf
- VerleghRyuTukFeick-2013-RewardedReferralsReceiverResponses.pdf
- Vershynin-2026-HighDimensionalProbability.pdf
- VolpiniEtAl-2026-StructuredLinkedData-RAG.pdf
- WagerAthey-2018-CausalForestEstimation.pdf
- Wagner-US4903201-AutomatedFuturesTrading.pdf
- Wan-2017-MuscleFatigueReview.pdf
- Wang-2024-SurveyLLMAutonomousAgents.pdf
- WeatherCompany-US12025768-AirportCapacityProbabilistic.pdf
- WeatherCompany-US12631787-ProbabilisticWeatherScenarios.pdf
- Whoop-US10264982-PhysiologicalMeasurement.pdf
- Whoop-US9743848-HRVwithSleepDetection.pdf
- WilliamsEtAl-2018-ModellingHRVResponseTrainingLoads.pdf
- Xi-2023-RisePotentialLLMbasedAgents.pdf
- Xsens-US10222450-InertialTrackingPositionAiding.pdf
- Yahoo-US10967281-FantasySportsDataAnalysis.pdf
- YurkoEtAl-2019-GoingDeepTrackingDataFootball.pdf
- YurkoVenturaHorowitz-2019-nflWAR.pdf

### M3 enumeration: mega-sweep-2026-11-06/books-a-sports (34 files)

- Benezet-1904-Three-Years-of-Football-at-Dartmouth.pdf
- Berry-1921-The-Forward-Pass-in-Football.pdf
- Camp-1891-American-Football.pdf
- Camp-1894-Football-Facts-and-Figures.pdf
- Camp-1900-Book-of-College-Sports.pdf
- Camp-1902-Spaldings-How-to-Play-Foot-Ball.pdf
- Camp-1910-The-Book-of-Foot-Ball.pdf
- Camp-1911-Football-for-the-Spectator.pdf
- Camp-1920-Football-Without-a-Coach.pdf
- Camp-Deland-1896-Football.pdf
- Cavanaugh-1919-Inside-Football.pdf
- Clemente-Ed-2022-Training-Load-WellBeing-Readiness-MDPI.pdf
- Clemente-Sarmento-2022-Fitness-Assessment-Monitoring-Training-Team-Sports-MDPI.pdf
- Congelio-2023-Introduction-to-NFL-Analytics-with-R.pdf
- Daly-1921-American-Football.pdf
- Davis-1911-Football-The-American-Intercollegiate-Game.pdf
- Edwards-1916-Football-Days.pdf
- Fujii-2025-Machine-Learning-in-Sports-Springer.pdf
- Goncalves-Bravo-Folgado-2022-Training-Methods-Sports-Performance-Health-MDPI.pdf
- Haughton-1922-Football-and-How-to-Watch-It.pdf
- Lewis-1896-A-Primer-of-College-Football.pdf
- NCAA-1922-Official-Football-Guide-Rules-and-Record-Book.pdf
- Oliveira-Brito-Eds-2023-Wellness-Fitness-Performance-Monitoring-Athletes-MDPI.pdf
- Reed-1913-Football-for-Public-and-Player.pdf
- Rockne-1925-Coaching-The-Way-of-the-Winner.pdf
- Rockne-1925-The-Four-Winners.pdf
- Roper-1920-Winning-Football.pdf
- Spaldings-Official-Foot-Ball-Guide-1915.pdf
- Stagg-1927-Touchdown.pdf
- Stagg-Williams-1893-Scientific-and-Practical-Treatise-on-American-Football.pdf
- Wilce-1923-Football-How-to-Play-It-and-How-to-Understand-It.pdf
- Willaman-1928-Football-Today-and-Tomorrow.pdf
- Yost-1905-Football-for-Player-and-Spectator.pdf
- Zuppke-1922-Football-Technique-and-Tactics.pdf

### M3 enumeration: mega-sweep-2026-11-06/books-b-medical (33 files)

- AgrawalEd-2012-BrainInjury-FunctionalAspectsRehabilitationPrevention.pdf
- AgrawalEd-2012-BrainInjury-PathogenesisMonitoringRecoveryManagement.pdf
- AndelicEtAlEds-2022-NewPerspectivesRehabilitationAfterTBI-MDPI.pdf
- AreasEtAlEds-2026-NeurorehabilitativeRegenerativeMethodsBrainSpinalInjuriesVolII-Frontiers.pdf
- BadenesEd-2022-TBI-ClinicalCharacteristicsAndOutcomes-MDPI.pdf
- CDC-2018-ReportToCongress-ManagementOfTBIInChildren.pdf
- ChenBurkeCohenEds-2017-TBI-AsSystemsNeuroscienceProblem-Frontiers.pdf
- DavisEd-2023-CombatMedicSpecialistFieldcraft-II-Borden.pdf
- FregniEd-2019-Neurotrauma-FromEmergencyRoomToDayByDayLife-Frontiers.pdf
- Frontiers-2024-NewInsightsPerspectivesOnTBI.pdf
- GrahamEtAl-2014-SportsRelatedConcussionsInYouth.pdf
- HildebrandHorstEds-2020-SeverelyInjuredPatient-MDPI.pdf
- KanakisEd-2025-TBI-CTE-AsCauseOfAlzheimers-MDPI.pdf
- LinKrishnamurthyEds-2026-NeurologicalNeuropsychiatricDisordersMilitaryVolII-Frontiers.pdf
- MarshallEtAl-2018-ONF-GuidelineConcussion-mTBI-PersistentSymptoms-3rdEd.pdf
- MavroudisCiobica-2025-TraumaticBrainInjury-RecentAdvancesAndChallenges.pdf
- MondelloHayesEds-2015-BiomarkersForBrainInjury-Frontiers.pdf
- NASEM-2022-TraumaticBrainInjury-RoadmapForAcceleratingProgress.pdf
- NICE-2022-RehabilitationAfterTraumaticInjury-NG211.pdf
- NICE-2023-HeadInjury-NG232.pdf
- NICE-2025-RehabilitationChronicNeurologicalDisorders-AcquiredBrainInjury-NG252.pdf
- ONeilEtAl-2013-VA-ESP-ComplicationsOfMildTBI.pdf
- PierreLuckeWoldEds-2025-Neurotrauma-MDPI.pdf
- ReedZemekEtAl-2021-LivingGuideline-PediatricConcussion.pdf
- SIGN-2013-BrainInjuryRehabilitationInAdults-SIGN130.pdf
- SilverbergPonsfordBarlowEds-2020-ConcussionRehabilitation-Frontiers.pdf
- SozenKanatEds-2022-TraumaAndEmergencySurgery.pdf
- SuLvEds-2022-FrontiersInTraumaticBrainInjury.pdf
- TsaoEtAlEds-2021-Concussion-Frontiers.pdf
- VADoD-2021-CPG-PostAcute-mTBI.pdf
- VaibhavAhluwaliaGaurEds-2023-BrainInjuryNeurodegeneration-MolecularFunctionalTranslational-MDPI.pdf
- VaibhavEtAlEds-2025-BrainInjuryAndNeurodegeneration-MDPI.pdf
- ZhouEd-2019-TBI-NeurobiologyDiagnosisAndTreatment.pdf

### M3 enumeration: mega-sweep-2026-11-06/books-c-systems (35 files)

- Albrecht-Christianos-Schaefer-2024-MultiAgentReinforcementLearning.pdf
- ArpaciDusseau-2018-OperatingSystemsThreeEasyPieces-FreeEd.pdf
- Aspnes-2025-NotesOnTheoryOfDistributedSystems.pdf
- Bailis-2015-CoordinationAvoidanceInDistributedDatabases-Thesis.pdf
- Bailis-Hellerstein-Stonebraker-2015-ReadingsInDatabaseSystems-5e.pdf
- Barroso-Holzle-Ranganathan-2018-TheDatacenterAsAComputer-3e.pdf
- Beekmans-Dubbs-2025-LinuxFromScratch-12.4.pdf
- Betts-etal-2012-ExploringCQRSAndEventSourcing.pdf
- Blum-Hopcroft-Kannan-2020-FoundationsOfDataScience.pdf
- Burns-2018-DesigningDistributedSystems.pdf
- Cox-Kaashoek-Morris-2018-xv6Book-rev11.pdf
- Dordal-2023-AnIntroductionToComputerNetworks-2e.pdf
- Downey-2016-LittleBookOfSemaphores.pdf
- Downey-2018-ThinkComplexity-2e.pdf
- Easley-Kleinberg-2010-NetworksCrowdsMarkets.pdf
- Hailperin-2019-OperatingSystemsAndMiddleware.pdf
- Hall-Beej-GuideToNetworkProgramming.pdf
- Hamilton-2020-GraphRepresentationLearning.pdf
- Hellerstein-Stonebraker-Hamilton-2007-ArchitectureOfADatabaseSystem.pdf
- Kleppmann-2016-MakingSenseOfStreamProcessing.pdf
- Kochenderfer-Wheeler-Wray-2022-AlgorithmsForDecisionMaking.pdf
- Kreps-2014-IHeartLogs.pdf
- Lampson-2021-HintsAndPrinciplesForComputerSystemDesign.pdf
- Majors-FongJones-Miranda-2026-ObservabilityEngineering-2e.pdf
- McKenney-2025-IsParallelProgrammingHard-AndIfSoWhatCanYouDoAboutIt.pdf
- Microsoft-2023-DotNetMicroservicesArchitecture-eBook.pdf
- Narkhede-Shapira-Palino-2017-KafkaTheDefinitiveGuide-1e.pdf
- Peterson-Davie-2024-ComputerNetworksASystemsApproach-v6.1.pdf
- Robinson-Webber-Eifrem-2015-GraphDatabases-2e.pdf
- Rogov-2023-PostgreSQL14Internals.pdf
- Saltzer-Kaashoek-2009-PrinciplesOfComputerSystemDesign-PartII.pdf
- Shoham-LeytonBrown-2009-MultiagentSystems.pdf
- Stopford-2018-DesigningEventDrivenSystems.pdf
- Xiao-Zhu-2025-FoundationsOfLargeLanguageModels.pdf
- vanderAalst-Carmona-2022-ProcessMiningHandbook-OA.pdf

### M3 enumeration: mega-sweep-2026-11-06/books-d-models (40 files)

- AgarwalEtAl-2026-ReinforcementLearningTheoryAndAlgorithms-Draft.pdf
- AlbrechtEtAl-2024-MultiAgentReinforcementLearning.pdf
- Bach-2024-LearningTheoryFromFirstPrinciples.pdf
- BarocasHardtNarayanan-2023-FairnessAndMachineLearning.pdf
- Bertsekas-2020-RolloutPolicyIterationAndDistributedRL.pdf
- Bertsekas-2026-ACourseInReinforcementLearning-2ed.pdf
- BlumHopcroftKannan-2020-FoundationsOfDataScience.pdf
- BrazdilEtAl-2022-Metalearning-AutoMLAndDataMining.pdf
- BronsteinEtAl-2021-GeometricDeepLearning.pdf
- Daume-2017-CourseInMachineLearning.pdf
- DengYu-2014-DeepLearningMethodsAndApplications.pdf
- Eisenstein-2019-IntroductionToNaturalLanguageProcessing-Draft.pdf
- Fleuret-2023-LittleBookOfDeepLearning.pdf
- Garnett-2023-BayesianOptimization.pdf
- GelmanEtAl-2013-BayesianDataAnalysis-3ed.pdf
- Goldberg-2017-NeuralNetworkMethodsForNLP-PrimerDraft.pdf
- Hamilton-2020-GraphRepresentationLearning.pdf
- HardtRecht-2022-PatternsPredictionsAndActions.pdf
- HutterKotthoffVanschoren-2019-AutomatedMachineLearning.pdf
- JurafskyMartin-2026-SpeechAndLanguageProcessing-3edDraft.pdf
- LaValle-2006-PlanningAlgorithms.pdf
- LattimoreSzepesvari-2020-BanditAlgorithms.pdf
- LindholmEtAl-2026-MachineLearningAFirstCourseForEngineersAndScientists-Draft.pdf
- Luo-2022-UnderstandingDiffusionModels.pdf
- MoerlandEtAl-2023-ModelBasedReinforcementLearning-SurveyMonograph.pdf
- Nielsen-2015-NeuralNetworksAndDeepLearning.pdf
- PetersenZech-2024-MathematicalTheoryOfDeepLearning.pdf
- Prince-2012-ComputerVisionModelsLearningAndInference.pdf
- Prince-2023-UnderstandingDeepLearning.pdf
- RasmussenWilliams-2006-GaussianProcessesForMachineLearning.pdf
- ReddiEtAl-2026-MachineLearningSystems-Vol1-Foundations.pdf
- ReddiEtAl-2026-MachineLearningSystems-Vol2-AtScale.pdf
- RobertsYaida-2022-PrinciplesOfDeepLearningTheory.pdf
- Settles-2012-ActiveLearning.pdf
- ShalevShwartz-2012-OnlineLearningAndOnlineConvexOptimization.pdf
- ShalevShwartzBenDavid-2014-UnderstandingMachineLearning.pdf
- Szeliski-2022-ComputerVisionAlgorithmsAndApplications-Draft.pdf
- Szepesvari-2010-AlgorithmsForReinforcementLearning.pdf
- XiaoZhu-2025-FoundationsOfLargeLanguageModels.pdf
- ZhangEtAl-2023-DiveIntoDeepLearning.pdf

### M3 enumeration: mega-sweep-2026-11-06/books-must-have (59 files) and books-must-have/surplus (4 files)

- AndersonGuionnetZeitouni-2010-IntroductionToRandomMatrices.pdf
- ArmstrongEd-2001-PrinciplesOfForecasting.pdf
- AroraBarak-2009-ComputationalComplexity.pdf
- Ashby-1956-IntroductionToCybernetics.pdf
- AstromMurray-2008-FeedbackSystems1.pdf
- Axler-2023-LinearAlgebraDoneRight4.pdf
- Bach-2024-LearningTheoryFromFirstPrinciples.pdf
- Bernard-1865-IntroductionExperimentalMedicine.pdf
- Boole-1854-LawsOfThought.pdf
- Bubeck-2015-ConvexOptimizationAlgorithmsAndComplexity.pdf
- Devroye-1986-NonUniformRandomVariateGeneration.pdf
- EasleyKleinberg-2010-NetworksCrowdsAndMarkets.pdf
- Fisher-1928-StatisticalMethodsForResearchWorkers.pdf
- Galton-1889-NaturalInheritance.pdf
- GelmanEtAl-2013-BayesianDataAnalysis3.pdf
- Gray-2011-EntropyAndInformationTheory2.pdf
- Grimmett-2018-ProbabilityOnGraphs2.pdf
- Hajek-2015-RandomProcessesForEngineers.pdf
- Halmos-1950-MeasureTheory.pdf
- Hatcher-2002-AlgebraicTopology.pdf
- Hazan-2022-IntroductionToOnlineConvexOptimization.pdf
- HopcroftUllman-1979-AutomataTheoryLanguagesComputation.pdf
- Hull-1943-PrinciplesOfBehavior.pdf
- James-1890-PrinciplesOfPsychology-Vol1.pdf
- James-1890-PrinciplesOfPsychology-Vol2.pdf
- Keynes-1921-TreatiseOnProbability.pdf
- Knight-1921-RiskUncertaintyAndProfit.pdf
- KochenderferWheeler-2026-AlgorithmsForOptimization2.pdf
- Kolmogorov-1933-FoundationsOfTheTheoryOfProbability.pdf
- LaValle-2006-PlanningAlgorithms.pdf
- Laplace-1814-PhilosophicalEssayOnProbabilities.pdf
- LattimoreSzepesvari-2020-BanditAlgorithms.pdf
- LevinPeresWilmer-2017-MarkovChainsAndMixingTimes2.pdf
- LuceRaiffa-1957-GamesAndDecisions.pdf
- MohriRostamizadehTalwalkar-2018-FoundationsOfMachineLearning2.pdf
- MortersPeres-2010-BrownianMotion.pdf
- Olson-1965-LogicOfCollectiveAction.pdf
- Pavlov-1927-ConditionedReflexes.pdf
- Pearson-1892-GrammarOfScience.pdf
- PolyanskiyWu-2025-InformationTheoryFromCodingToLearning.pdf
- RasmussenWilliams-2006-GaussianProcessesForMachineLearning.pdf
- Sayama-2015-ModelingAndAnalysisOfComplexSystems.pdf
- ShalevShwartzBenDavid-2014-UnderstandingMachineLearning.pdf
- ShannonWeaver-1963-MathematicalTheoryOfCommunication.pdf
- Sherrington-1906-IntegrativeActionOfTheNervousSystem.pdf
- ShohamLeytonBrown-2009-MultiagentSystems.pdf
- ShumwayStoffer-2017-TimeSeriesAnalysisAndItsApplications4.pdf
- Skinner-1953-ScienceAndHumanBehavior.pdf
- Slivkins-2019-IntroductionToMultiArmedBandits.pdf
- Spielman-2023-SpectralAndAlgebraicGraphTheory.pdf
- Taleb-2020-StatisticalConsequencesOfFatTails.pdf
- Tolman-1932-PurposiveBehaviorInAnimalsAndMen.pdf
- Tropp-2015-IntroductionToMatrixConcentrationInequalities.pdf
- Virchow-1858-CellularPathology.pdf
- VonNeumannMorgenstern-1944-TheoryOfGamesAndEconomicBehavior.pdf
- WainwrightJordan-2008-GraphicalModelsExponentialFamiliesVariationalInference.pdf
- Wiener-1950-HumanUseOfHumanBeings.pdf
- WilliamsonShmoys-2011-DesignOfApproximationAlgorithms.pdf
- Yeung-2008-InformationTheoryAndNetworkCoding.pdf

Surplus subfolder:

- OpenStax-2013-AnatomyAndPhysiology.pdf
- PeyreCuturi-2019-ComputationalOptimalTransport.pdf
- ShalevShwartz-2012-OnlineLearningAndOnlineConvexOptimization.pdf
- Szepesvari-2010-AlgorithmsForReinforcementLearning.pdf

### M3 enumeration: skeleton-books-2026-11-06 (4 files)

- CsiszarShields-2004-InformationTheoryAndStatisticsTutorial.pdf
- Diebold-2024-Forecasting.pdf
- HennigOsborneKersting-2022-ProbabilisticNumerics.pdf
- PetersJanzingScholkopf-2017-ElementsOfCausalInference.pdf

### M3 enumeration: wayback-retry-2026-11-07 (2 files)

- dixon-coles-1997.pdf
- understanding-machine-learning.pdf

Relation to the main sweep (M3): the main sweep inventoried the separate full-library-2026-11-12 tree (218 PDFs). This tree is a different and larger collection from a week earlier, built by a different hunt, and none of it was counted in the sweep. Some titles may coincide with the later library scan; no dedupe between the two trees was performed in this pass.

---

## M4. research-pdfs-2026-10-30 (50 doctoral-grade papers)

- Path: ~/workspace/research-pdfs-2026-10-30/
- Verified counts: 106 files, 117,172,491 bytes (both match the audit). pdfs/ holds 50 PDFs; text/ holds 50 extracted text files. Top level also holds dossiers.json, metadata.json, REPORT.md, firstpages.txt, dedupe_ids.txt, selected_ids.txt. All dated 2026-10-30.
- AUDIT CORRECTION: the audit states 53 extracted text files under text/. Recount finds 50 files. The audit figure is wrong by 3.
- What it is: a one-day hunt run 2026-10-30 under a doctoral-grade provenance bar (named authors with verifiable institutional affiliation, institutional technical report series, or peer-reviewed venues), deduped by arXiv ID against a union set of 4,057 IDs from the earlier arXiv sweep. REPORT.md records 50 papers, 1,549 total pages, each opened and page-count verified, full text extracted. Verdicts: ADOPT 22, ADAPT 15, LEARN-ONLY 13; 11 items flagged as datasets, corpora, or harnesses. dossiers.json holds one entry per paper keyed by arXiv ID, with topic, what the paper proves, why it matters to GSE, target systems, second-order transfer, verdict, and first-page text.
- Relation to the main sweep: not part of the library scan, the extraction masters, the arXiv program tree, the foundry set, or the 603 OCR papers as inventoried. It is a standalone curated set of 50.
- Enumeration: the 50 papers, by PDF filename (author, year, title slug as filed).

- Barber_2022_conformal_prediction_beyond_exchangeability.pdf
- Bingham_2018_pyro_deep_universal_probabilistic_programming.pdf
- Blei_2016_variational_inference_review_statisticians.pdf
- Bong_2020_nonparametric_estimation_dynamic_bradley_terry.pdf
- Brunton_2015_discovering_governing_equations_data_sparse.pdf
- Caron_2010_efficient_bayesian_inference_generalized_bradley.pdf
- Chen_2018_neural_ordinary_differential_equations.pdf
- Chen_2021_evaluating_large_language_models_trained.pdf
- Chu_2019_route_identification_national_football_league.pdf
- Cobbe_2021_training_verifiers_solve_math_word.pdf
- Falkner_2018_bohb_robust_efficient_hyperparameter_optimization.pdf
- Frankle_2018_lottery_ticket_hypothesis_finding_sparse.pdf
- Frazier_2018_tutorial_bayesian_optimization.pdf
- Gibbs_2021_adaptive_conformal_inference_under_distribution.pdf
- Glazer_2024_frontiermath_benchmark_evaluating_advanced_mathematical.pdf
- He_2015_deep_residual_learning_image_recognition.pdf
- Hendrycks_2021_measuring_mathematical_problem_solving_math.pdf
- Hoffman_2011_no_u_turn_sampler_adaptively.pdf
- Hoffmann_2022_training_compute_optimal_large_language.pdf
- Hu_2021_lora_low_rank_adaptation_large.pdf
- Jacot_2018_neural_tangent_kernel_convergence_generalization.pdf
- Jimenez_2023_swe_bench_can_language_models.pdf
- Kaplan_2020_scaling_laws_neural_language_models.pdf
- Kingma_2014_adam_method_stochastic_optimization.pdf
- Lei_2016_distribution_free_predictive_inference_regression.pdf
- Li_2016_hyperband_novel_bandit_based_approach.pdf
- Li_2018_system_massively_parallel_hyperparameter_tuning.pdf
- Li_2020_fourier_neural_operator_parametric_partial.pdf
- Liang_2022_holistic_evaluation_language_models.pdf
- Lu_2019_deeponet_learning_nonlinear_operators_identifying.pdf
- Nakkiran_2019_deep_double_descent_where_bigger.pdf
- Nguyen_2025_multilevel_model_heterogeneous_variances_snap.pdf
- Ouyang_2022_training_language_models_follow_instructions.pdf
- Phan_2019_composable_effects_flexible_accelerated_probabilistic.pdf
- Rafailov_2023_direct_preference_optimization_your_language.pdf
- Raissi_2017_physics_informed_deep_learning_part.pdf
- Salvatier_2015_probabilistic_programming_python_pymc.pdf
- Sanchez-Gonzalez_2020_learning_simulate_complex_physics_graph.pdf
- Shinn_2023_reflexion_language_agents_verbal_reinforcement.pdf
- Snoek_2012_practical_bayesian_optimization_machine_learning.pdf
- Tibshirani_2019_conformal_prediction_under_covariate_shift.pdf
- Vaswani_2017_attention_is_all_you_need.pdf
- Wei_2022_chain_thought_prompting_elicits_reasoning.pdf
- Wu_2022_asymptotic_comparison_identifying_constraints_bradley.pdf
- Yang_2023_leandojo_theorem_proving_retrieval_augmented.pdf
- Yang_2024_swe_agent_agent_computer_interfaces.pdf
- Yao_2022_react_synergizing_reasoning_acting_language.pdf
- Zhang_2016_understanding_deep_learning_requires_rethinking.pdf
- Zheng_2021_minif2f_cross_system_benchmark_formal.pdf
- Zheng_2023_judging_llm_as_judge_mt.pdf

---

## M5. research-deep-wave2-2026-10-30

- Path: ~/workspace/research-deep-wave2-2026-10-30/
- Verified counts: 119 files, 275,318,496 bytes (both match the audit). pdfs/ holds 31 PDFs; dossiers/ holds 50 dossier files; text/ holds 33 extracted text files. Five synthesis documents sit at the top level: 00-SYNTHESIS.md, 01-CRITICAL-REGISTER.md, 02-NEW-PDF-INDEX.md, 03-GAP-AUDIT.md, 04-CRITIC-PASS-2.md. All dated 2026-10-30.
- What it is: the second wave of the 2026-10-30 deep research push, companion to M4. Where M4 hunted 50 new papers, this wave dossiered 50 subjects across method families (A1: neural operators and physics-informed methods such as DeepONet, FNO, GNS, NeuralODE, PINN, SINDy; A2: conformal prediction, Bradley-Terry models, and Bayesian inference tooling; A3: mathematics references; B1 and B2: the 31 downloaded papers, weighted toward physics-informed machine learning, turbulence, and Navier-Stokes) and downloaded 31 of them as PDFs with text extracts.
- Relation to the main sweep: named in no lane file. The 31 PDFs overlap in subject with M4 but are a separate download set in a separate tree; no dedupe between M4 and M5 was performed in this pass.
- Enumeration 1: the 31 PDFs, by filename.

- Angelopoulos_2021_gentle_introduction_conformal.pdf
- Betancourt_2017_conceptual_introduction_hmc.pdf
- Brunton_2019_ml_fluid_mechanics.pdf
- Buckmaster_2017_nonuniqueness_ns.pdf
- Champion_2019_data_driven_discovery_coordinates.pdf
- Cranmer_2019_frontier_simulation_based_inference.pdf
- Cuomo_2022_scientific_machine_learning_pinn_review.pdf
- Doering_2009_3d_ns_problem.pdf
- Duraisamy_2018_turbulence_modeling_data.pdf
- Eivazi_2021_pinns_rans_turbulence.pdf
- Gelman_2020_bayesian_workflow.pdf
- Grossmann_2023_pinn_vs_fem.pdf
- Guastoni_2023_thesis_turbulent_flows_dl.pdf
- Isett_2016_onsager_conjecture.pdf
- Karniadakis_2021_physics_informed_machine_learning.pdf
- Kochkov_2021_ml_accelerated_cfd.pdf
- Kovachki_2023_neural_operator.pdf
- Krishnapriyan_2021_failure_modes_pinns.pdf
- Li_2025_neural_operator_scientific_computing_thesis.pdf
- Ling_2016_rans_dnn_invariance.pdf
- Moseley_2022_thesis_piml.pdf
- Papamakarios_2019_normalizing_flows.pdf
- Raissi_2018_deep_hidden_physics_models.pdf
- Romano_2019_conformalized_quantile_regression.pdf
- Rudy_2016_data_driven_discovery_pde.pdf
- Tao_2014_blowup_averaged_ns.pdf
- Trautner_2025_operator_learning_thesis.pdf
- Vehtari_2019_rank_normalization_rhat.pdf
- Wang_2020_when_why_pinns_fail_ntk.pdf
- Wang_2021_gradient_pathologies_pinns.pdf
- Wang_2022_causal_pinns.pdf

- Enumeration 2: the 50 dossier files in dossiers/, by filename (subject is the method or paper slug in each name).

- A1-deeponet.md
- A1-fno.md
- A1-gns.md
- A1-neuralode.md
- A1-pinn.md
- A1-sindy.md
- A2-aci-gibbs.md
- A2-beyond-exchangeability-barber.md
- A2-bt-bong.md
- A2-bt-caron.md
- A2-covariate-shift-tibshirani.md
- A2-lei2016.md
- A2-nuts.md
- A2-pyro.md
- A2-vi-blei.md
- A3-cmu-mathematics.md
- A3-petersen-zech.md
- B1-angelopoulos-conformal.md
- B1-betancourt-hmc.md
- B1-champion-sindy-autoencoder.md
- B1-cranmer-sbi.md
- B1-cuomo-pinn-review.md
- B1-gelman-bayesian-workflow.md
- B1-index-partial.md
- B1-karniadakis-piml-review.md
- B1-kovachki-neural-operator.md
- B1-li-thesis.md
- B1-papamakarios-flows.md
- B1-raissi-hidden-physics.md
- B1-romano-cqr.md
- B1-rudy-pde-find.md
- B1-trautner-thesis.md
- B1-vehtari-rhat.md
- B2-01-wang-ntk-pinn-failure.md
- B2-02-krishnapriyan-failure-modes.md
- B2-03-wang-gradient-pathologies.md
- B2-04-eivazi-pinn-rans.md
- B2-05-wang-causal-pinns.md
- B2-06-tao-blowup-averaged-ns.md
- B2-07-buckmaster-vicol-nonuniqueness.md
- B2-08-isett-onsager.md
- B2-09-doering-3d-ns-problem.md
- B2-10-brunton-ml-fluid-mechanics.md
- B2-11-duraisamy-turbulence-age-of-data.md
- B2-12-ling-tbnn-invariance.md
- B2-13-kochkov-ml-cfd.md
- B2-14-guastoni-thesis-turbulence-dl.md
- B2-14b-moseley-thesis-piml.md
- B2-15-grossmann-pinn-vs-fem-wildcard.md
- B2-index-partial.md

---

## M6. eng-mine (October mining operation, 2026-10-03 to 2026-10-05)

- Path: ~/workspace/eng-mine/
- Verified counts: 12,439 files, 5,957,887,598 bytes. By type: 361 PDFs, 445 JSONL, 4,890 MD, 2,281 TXT. Every figure matches the audit exactly.
- What it is: an extraction and mining operation run 2026-10-03 to 2026-10-05 by a set of extractor scripts at the top level (agents_extract.py, fulldepth_extract.py, compintel_deep_extract.py, dataassets_inventory.py, plus knowledge, distill, and feed scripts). It worked over the arXiv sweep corpus, the comp-intel feed, and a Garrett Drive inventory pull. Output areas by file count: drive-inventory/ 10,911 files (the Drive mirror, most of the tree), eq-extract/ 728, muse-reader/ 558, distilled/ 124 (wave shards c01 to c08), shards-out/ 69, knowledge/ 8, knowledge_u/ 5, dfs-week4-ingest/ 5. JSONL split: drive-inventory 147, muse-reader 100, distilled 79, shards-out 58, eq-extract 49, knowledge 7, knowledge_u 4, dfs-week4-ingest 1.
- The 361 PDFs sit in exactly two areas. eq-extract holds 220, and they are figure and plot PDFs extracted from candidate papers, filed under eq-extract/candidates/ in one folder per source paper (folder names carry the source arXiv ID). drive-inventory holds 141: a flat download pool of 115 under dl/pdf/, plus 26 mirrored inside the Drive workspace copies it pulled (the eyi and zx trees mirror each other, so several files appear twice, once per copy).
- Relation to the main sweep: the main sweep covers the later extraction-mandate program (2026-11-10) and foundry Tier-B. This earlier October program is separate work product and was not inventoried. Some of its source corpora are covered elsewhere in the sweep; its outputs were counted nowhere.
- Enumeration: all 361 PDF filenames. The eq-extract set is grouped by source-paper candidate folder with filenames as filed. The drive-inventory set lists dl/pdf/ filenames as filed, then the remaining 26 by path relative to eng-mine.

### M6 enumeration: eq-extract/candidates (220 figure and plot PDFs, grouped by source paper folder)


_tmp_1505_01462 (20 PDFs):

- fig_areaCircle_ordinal.pdf
- fig_distanceCities_cardinal.pdf
- fig_distanceCities_ordinal.pdf
- fig_photoAge_ordinal.pdf
- fig_searchRelevance_cardinal.pdf
- fig_searchRelevance_ordinal.pdf
- fig_spelling_cardinal.pdf
- fig_tagline_cardinal.pdf
- fig_tones_ordinal.pdf
- plots/mturk_circle_area_topology.pdf
- plots/mturk_city_distances_topology.pdf
- plots/mturk_photo_age_topology.pdf
- plots/vary_n_uniform.pdf
- plots/vary_n_uniform_rescaled.pdf
- plots/vary_topology_barbell_ULaminvz.pdf
- plots/vary_topology_complete_ULaminvz.pdf
- plots/vary_topology_gaussian.pdf
- plots/vary_topology_path_ULaminvz.pdf
- plots/vary_topology_star_ULaminvz.pdf
- plots/vary_topology_uniform.pdf

_tmp_1704_00197 (15 PDFs):

- kdd-lssa.pdf
- lssa16-sportsnetrank-poster.pdf
- plots/brier-accuracy.pdf
- plots/fullwinprob-new.pdf
- plots/fullwinprob.pdf
- plots/fullwinprob2.pdf
- plots/iwinrNFL.pdf
- plots/iwinrnfl-final.pdf
- plots/nba.pdf
- plots/net.pdf
- plots/non-linear.pdf
- plots/rating-effect.pdf
- plots/rating-score-effect.pdf
- plots/sb51.pdf
- plots/tensor.pdf

_tmp_2006_08189 (9 PDFs):

- ELplot1.pdf
- ELplot2.pdf
- FIFAplot1.pdf
- FIFAplot2.pdf
- ICCplot1.pdf
- ICCplot2.pdf
- MFplot1.pdf
- MFplot2.pdf
- MFplot3.pdf

_tmp_2102_07545 (0 PDFs):


_tmp_2204_00003 (7 PDFs):

- assets/244fr.pdf
- assets/annotation_approach.pdf
- assets/detection.pdf
- assets/mae.pdf
- assets/oracle.pdf
- assets/sizes.pdf
- assets/sl.pdf

_tmp_2303_11174 (0 PDFs):


_tmp_2304_06489 (4 PDFs):

- Figures/Cross-Position.pdf
- Figures/Cross-device.pdf
- Figures/Cross-person.pdf
- Figures/TL-hierarchy.pdf

_tmp_2402_10979 (13 PDFs):

- figs/conflict.pdf
- figs/curves.pdf
- figs/curves_previous.pdf
- figs/episodic_memory.pdf
- figs/example-data.pdf
- figs/game-scores.pdf
- figs/json-obj.pdf
- figs/memory-results.pdf
- figs/memory.pdf
- figs/robustness.pdf
- figs/sub-nba-player.pdf
- figs/sub-novel-character.pdf
- figs/tasks.pdf

_tmp_2403_12977 (22 PDFs):

- diagrams/MSE_graph.pdf
- diagrams/counterfactual_all.pdf
- diagrams/football_filmstrip.pdf
- diagrams/game_engine_flowchart_2.pdf
- diagrams/input_sequence_cropped.pdf
- results/Player_encoding_study_7.pdf
- results/ball_output_probabilities2col.pdf
- results/bounce_plot_5.pdf
- results/calibration_plot2.pdf
- results/mean_metric_comparison_4.pdf
- results/physical_metrics_nucleus2.pdf
- results/probsum_nonphysical_nucleus_stats3.pdf
- results/rally_lengths.pdf
- results/rollouts_shot_decision3.pdf
- results/rollouts_shot_decision_categories.pdf
- results/rollouts_shot_decision_multipanel.pdf
- results/serve_speeds_4.pdf
- results/serve_speeds_app_4.pdf
- results/shot_type_labeller_val_2.pdf
- results/training_time_study_phy.pdf
- results/transfer_learning_study_7.pdf
- results/win_percentage_histogram.pdf

_tmp_2406_19563 (28 PDFs):

- Figures/NBA202324_EDA.pdf
- Figures/NBA202324_cluster.pdf
- Figures/NBA202324_main.pdf
- Figures/NBA202324_posterior.pdf
- Figures/NBA202324_traceK.pdf
- Figures/NBA202324_traceOmega.pdf
- Figures/NBA_EDA.pdf
- Figures/eurobarometer_EDA.pdf
- Figures/eurobarometer_cluster.pdf
- Figures/eurobarometer_main.pdf
- Figures/eurobarometer_posterior.pdf
- Figures/eurobarometer_traceK.pdf
- Figures/eurobarometer_traceOmega.pdf
- Figures/mayor_EDA.pdf
- Figures/mayor_compare.pdf
- Figures/mayor_main.pdf
- Figures/mayor_traceK.pdf
- Figures/mayor_traceOmega.pdf
- Figures/nba_main.pdf
- Figures/nba_traceK.pdf
- Figures/nba_traceOmega.pdf
- Figures/pssf_prior.pdf
- Figures/sushi_EDA.pdf
- Figures/sushi_cluster.pdf
- Figures/sushi_main.pdf
- Figures/sushi_posterior.pdf
- Figures/sushi_traceK.pdf
- Figures/sushi_traceOmega.pdf

_tmp_2503_15225 (24 PDFs):

- new_figures/EMD_matrix_velocity_profiles.pdf
- new_figures/IMS_comparison.pdf
- new_figures/IMS_comparison_P3T4.pdf
- new_figures/SignalsP2T4.pdf
- new_figures/SignalsP3T4.pdf
- new_figures/amplitude_distance_matrix.pdf
- new_figures/ellipse_Similarity_plane_of_amplitudes-Dataset0.pdf
- new_figures/ellipse_Similarity_plane_of_amplitudes0.pdf
- new_figures/ellipse_Similarity_plane_of_amplitudes1.pdf
- new_figures/ellipse_Similarity_plane_of_velocity_profiles-Dataset0.pdf
- new_figures/ellipse_Similarity_plane_of_velocity_profiles0.pdf
- new_figures/ellipse_Similarity_plane_of_velocity_profiles1.pdf
- new_figures/experiment_setup.pdf
- new_figures/heatmap_1.pdf
- new_figures/heatmap_2.pdf
- new_figures/heatmap_3.pdf
- new_figures/heatmap_4.pdf
- new_figures/metrics_histogram_delta_amp.pdf
- new_figures/metrics_histogram_delta_v.pdf
- new_figures/metrics_histogram_omega_amp.pdf
- new_figures/metrics_histogram_omega_v.pdf
- new_figures/scheme_v2.pdf
- new_figures/training_scheme.pdf
- report.pdf

_tmp_2512_02651 (0 PDFs):


_tmp_2512_15386 (27 PDFs):

- figures/appendix/incrementing_number_samples_test_transformer_svg-tex.pdf
- figures/appendix/incrementing_number_samples_val_transformer_svg-tex.pdf
- figures/appendix/offline_training_curve_transformer_svg-tex.pdf
- figures/appendix/val_test_accuracies_transformer_svg-tex.pdf
- figures/dataset/durations_distribution_svg-tex.pdf
- figures/dataset/relative_timestamps_distribution_svg-tex.pdf
- figures/dataset/timestamps_distribution_svg-tex.pdf
- figures/results/action_classification/CM_svg-tex.pdf
- figures/results/action_classification/training_curve_svg-tex.pdf
- figures/results/action_spotting/after_nms_svg-tex.pdf
- figures/results/action_spotting/after_smoothing_svg-tex.pdf
- figures/results/action_spotting/after_thresholding_svg-tex.pdf
- figures/results/action_spotting/histogram_confidences_svg-tex.pdf
- figures/results/action_spotting/histogram_detections_svg-tex.pdf
- figures/results/action_spotting/mAP_barplot_svg-tex.pdf
- figures/results/action_spotting/mAP_deltas_evo_svg-tex.pdf
- figures/results/action_spotting/raw_probabilities_svg-tex.pdf
- figures/results/offline_anticipation/CM_0_5_AI_svg-tex.pdf
- figures/results/offline_anticipation/CM_1_5_AI_svg-tex.pdf
- figures/results/offline_anticipation/CM_humans_0_5_svg-tex.pdf
- figures/results/offline_anticipation/CM_humans_1_5_svg-tex.pdf
- figures/results/offline_anticipation/incrementing_num_samples_val_svg-tex.pdf
- figures/results/offline_anticipation/incrementing_number_samples_svg-tex.pdf
- figures/results/offline_anticipation/offline_training_curve_svg-tex.pdf
- figures/results/offline_anticipation/val_test_accuracies_svg-tex.pdf
- figures/results/online_anticipation/AW_len_val_svg-tex.pdf
- figures/results/online_anticipation/clip_len_val_svg-tex.pdf

_tmp_2601_00421 (0 PDFs):


_tmp_2601_11492 (10 PDFs):

- figs/advantage_exp.pdf
- figs/boxergraph.pdf
- figs/curation.pdf
- figs/dataset_distribution.pdf
- figs/indicator.pdf
- figs/indicator_corr.pdf
- figs/indicator_model.pdf
- figs/liqian.pdf
- figs/outcome_tree.pdf
- figs/recommendation_exp.pdf

_tmp_2603_09896 (21 PDFs):

- img/annotation.pdf
- img/commentary.pdf
- img/distribution.pdf
- img/error_analysis.pdf
- img/qa.pdf
- img/supp/examples/supp-examples1.pdf
- img/supp/examples/supp-examples10.pdf
- img/supp/examples/supp-examples11.pdf
- img/supp/examples/supp-examples12.pdf
- img/supp/examples/supp-examples13.pdf
- img/supp/examples/supp-examples2.pdf
- img/supp/examples/supp-examples3.pdf
- img/supp/examples/supp-examples4.pdf
- img/supp/examples/supp-examples5.pdf
- img/supp/examples/supp-examples6.pdf
- img/supp/examples/supp-examples7.pdf
- img/supp/examples/supp-examples8.pdf
- img/supp/examples/supp-examples9.pdf
- img/supp/supp-player.pdf
- img/supp/supp_depth.pdf
- img/teaser.pdf

_tmp_2604_11786 (5 PDFs):

- figures/Appendix/trajectory/tutorial.pdf
- figures/fig1.pdf
- figures/fig3.pdf
- figures/fig4.pdf
- figures/fig5.pdf

_tmp_2604_27865 (0 PDFs):


_tmp_2605_24445 (0 PDFs):


_tmp_2606_28570 (0 PDFs):


_tmp_2606_30449 (3 PDFs):

- figures/F2_cross_model.pdf
- figures/F6_extraction_set.pdf
- figures/F7_e7_lodo.pdf

_tmp_2607_00164 (4 PDFs):

- figs/F2_trajectory.pdf
- figs/F3_reliability.pdf
- figs/F4_triangulation.pdf
- figs/F5_faithfulness.pdf

_tmp_2608_01260 (5 PDFs):

- LIME_method.pdf
- LIME_motivation.pdf
- attribution_recovered_users.pdf
- fig_ablation.pdf
- fig_shuffle_control.pdf

_tmp_2609_01337 (3 PDFs):

- figures/figure1.pdf
- figures/lead_time_delta_figure.pdf
- figures/pipeline_figure.pdf

### M6 enumeration: drive-inventory/dl/pdf (115 PDFs)

- 1505.01462v1.pdf
- 1704.00197v3 (1).pdf
- 1704.00197v3.pdf
- 1708.06694v2.pdf
- 1906.04066v1.pdf
- 2003.12185v1.pdf
- 2006.03700v1.pdf
- 2006.08189v1.pdf
- 2102.07545v2.pdf
- 2106.12666v2.pdf
- 2109.13743v2.pdf
- 2203.14782v1.pdf
- 2204.00003v3.pdf
- 2210.00507v1.pdf
- 2212.03041v1.pdf
- 2212.05223v1.pdf
- 2303.00285v1.pdf
- 2303.11174v2.pdf
- 2304.06489v1.pdf
- 2305.13654v3.pdf
- 2308.01492v1.pdf
- 2310.16813v1.pdf
- 2311.04726v1.pdf
- 2402.10979v2.pdf
- 2403.04031v1.pdf
- 2403.12977v3.pdf
- 2405.02715v1.pdf
- 2406.19563v2 (1).pdf
- 2406.19563v2.pdf
- 2408.14305v1.pdf
- 2411.08055v1.pdf
- 2412.11814v2.pdf
- 2412.12209v1.pdf
- 2502.08621v2.pdf
- 2503.15225v3 (1).pdf
- 2503.15225v3.pdf
- 2505.08665v5.pdf
- 2506.03032v1.pdf
- 2507.10571v3.pdf
- 2509.03682v1.pdf
- 2509.05913v3.pdf
- 2509.11362v2.pdf
- 2509.11796v1.pdf
- 2509.21673v1.pdf
- 2510.06789v2.pdf
- 2510.15983v1.pdf
- 2510.19150v1.pdf
- 2510.19457v4.pdf
- 2511.00261v2.pdf
- 2511.00553v1.pdf
- 2511.01340v1.pdf
- 2511.11983v1.pdf
- 2511.12908v2.pdf
- 2511.13326v2.pdf
- 2512.02651v1.pdf
- 2512.05277v4.pdf
- 2512.14121v2.pdf
- 2512.15386v1.pdf
- 2512.19551v1.pdf
- 2512.21877v3.pdf
- 2601.00421v2 (1).pdf
- 2601.00421v2.pdf
- 2601.00998v1.pdf
- 2601.11492v2.pdf
- 2601.12132v1.pdf
- 2602.00676v1.pdf
- 2602.02979v3.pdf
- 2602.08996v1.pdf
- 2602.23123v1.pdf
- 2603.07091v1.pdf
- 2603.09896v1 (1).pdf
- 2603.09896v1 (2).pdf
- 2603.09896v1.pdf
- 2603.17324v1.pdf
- 2603.26575v1.pdf
- 2604.02447v1.pdf
- 2604.08885v1.pdf
- 2604.11786v1 (1).pdf
- 2604.11786v1.pdf
- 2604.16588v1.pdf
- 2604.19792v2.pdf
- 2604.20861v3.pdf
- 2604.26501v1.pdf
- 2604.27865v1.pdf
- 2605.05997v2.pdf
- 2605.12437v1.pdf
- 2605.12799v1.pdf
- 2605.13142v2.pdf
- 2605.14855v1.pdf
- 2605.22073v2.pdf
- 2605.24445v1.pdf
- 2605.25409v1.pdf
- 2605.31529v2.pdf
- 2606.05966v1.pdf
- 2606.08064v1.pdf
- 2606.09842v1.pdf
- 2606.18242v1.pdf
- 2606.28570v1 (1).pdf
- 2606.28570v1.pdf
- 2606.30449v1 (1).pdf
- 2606.30449v1.pdf
- 2607.00164v1.pdf
- 2607.01152v2.pdf
- 2607.07498v1.pdf
- 2607.12447v2.pdf
- 2608.01260v1 (1).pdf
- 2608.01260v1.pdf
- 2608.01696v1.pdf
- 2608.12926v1.pdf
- 2608.21381v1.pdf
- 2608.25246v1.pdf
- 2609.01337v1.pdf
- 2609.28049v1.pdf
- 2610.00302v1.pdf
- 2610.00399v1.pdf

### M6 enumeration: drive-inventory, remaining 26 PDFs outside dl/pdf (paths relative to eng-mine)

- drive-inventory/dl/eyi/x1003/workspace/goals/draftkings-week-2-dfs-lineup/files/Week-2-DFS-Complete-Dossier.pdf
- drive-inventory/dl/eyi/x1003/workspace/goals/fsa-reimbursement-sweep/files/hsa-receipts/heb_pharmacy_2026-08-21_56.78.pdf
- drive-inventory/dl/eyi/x1003/workspace/goals/fsa-reimbursement-sweep/files/hsa-receipts/lyra_19d98f3ecd090071.pdf
- drive-inventory/dl/eyi/x1003/workspace/goals/fsa-reimbursement-sweep/files/hsa-receipts/lyra_19d9cafbfd707998.pdf
- drive-inventory/dl/eyi/x1003/workspace/goals/fsa-reimbursement-sweep/files/hsa-receipts/lyra_19da152c0e823929.pdf
- drive-inventory/dl/eyi/x1003/workspace/goals/fsa-reimbursement-sweep/files/hsa-receipts/lyra_19da15536d9a5476.pdf
- drive-inventory/dl/eyi/x1003/workspace/goals/fsa-reimbursement-sweep/files/hsa-receipts/vytalus_receipt.pdf
- drive-inventory/dl/eyi/x1003/workspace/goals/fsa-reimbursement-sweep/files/hsa-receipts/vytalus_receipt_2025-09-22_75.pdf
- drive-inventory/dl/eyi/x1003/workspace/user/files/Billing___Payments_-_Vytalus_Medical_Group.pdf
- drive-inventory/dl/eyi/x1003/workspace/user/files/GSE-Week2-Lineup-Card.pdf
- drive-inventory/zx/arxiv-sweep-2026-10-02/arxiv-sweep/fulltext/2002.12860v1.pdf
- drive-inventory/zx/arxiv-sweep-2026-10-02/arxiv-sweep/fulltext/2004.14108v2.pdf
- drive-inventory/zx/arxiv-sweep-2026-10-02/arxiv-sweep/reader18-fullreads/2609.10615.pdf
- drive-inventory/zx/arxiv-sweep-2026-10-02/arxiv-sweep/reader18-fullreads/p2609_10615.pdf
- drive-inventory/zx/eyi1003/workspace/goals/draftkings-week-2-dfs-lineup/files/Week-2-DFS-Complete-Dossier.pdf
- drive-inventory/zx/eyi1003/workspace/goals/fsa-reimbursement-sweep/files/hsa-receipts/heb_pharmacy_2026-08-21_56.78.pdf
- drive-inventory/zx/eyi1003/workspace/goals/fsa-reimbursement-sweep/files/hsa-receipts/lyra_19d98f3ecd090071.pdf
- drive-inventory/zx/eyi1003/workspace/goals/fsa-reimbursement-sweep/files/hsa-receipts/lyra_19d9cafbfd707998.pdf
- drive-inventory/zx/eyi1003/workspace/goals/fsa-reimbursement-sweep/files/hsa-receipts/lyra_19da152c0e823929.pdf
- drive-inventory/zx/eyi1003/workspace/goals/fsa-reimbursement-sweep/files/hsa-receipts/lyra_19da15536d9a5476.pdf
- drive-inventory/zx/eyi1003/workspace/goals/fsa-reimbursement-sweep/files/hsa-receipts/vytalus_receipt.pdf
- drive-inventory/zx/eyi1003/workspace/goals/fsa-reimbursement-sweep/files/hsa-receipts/vytalus_receipt_2025-09-22_75.pdf
- drive-inventory/zx/eyi1003/workspace/user/files/Billing___Payments_-_Vytalus_Medical_Group.pdf
- drive-inventory/zx/eyi1003/workspace/user/files/GSE-Week2-Lineup-Card.pdf
- drive-inventory/zx/gse-competitive-intel-main (1)/gse-competitive-intel-main/fp-api-terms.pdf
- drive-inventory/zx/gse-competitive-intel-main (1)/gse-competitive-intel-main/raw/grid.gg-open-data-platform-agreement.pdf

---

## M13. arxiv-ledgers-2026-09-25

- Path: ~/workspace/arxiv-ledgers-2026-09-25/
- Verified counts: 8 files, 174,306 bytes (both match the audit): 7 arXiv paper dossier MDs plus tracker-fragment.jsonl (7 lines). Files dated 2026-09-26.
- What it is: a small standalone set of seven arXiv paper dossiers written as ledger entries, with a seven-line tracker fragment. Separate from the arXiv program tree in the Sports checkout that the main sweep covered (dossiers dated 2026-09-21 and its trackers); this root set is dated five days later and was named in no lane file.
- The 7 dossiers:
- 2601.14727-bradley-terry-advances.md (Bradley-Terry advances)
- 2605.23597-structure-guided-entity-resolution.md (structure-guided entity resolution)
- 2607.00164-verifiable-rewards-calibrated-forecasting.md (verifiable rewards, calibrated forecasting)
- 2609.01337-leap-likelihood-elicitation-aggregation.md (LEAP: likelihood elicitation and aggregation)
- 2609.07617-live-tennis-match-winner.md (live tennis match winner prediction)
- 2609.22497-wisdom-artificial-deliberative-crowds.md (wisdom of artificial deliberative crowds)
- 2609.23158-skin-state-monitoring-77ghz-radar.md (skin state monitoring, 77 GHz radar)

---

## M14. stealth-intel-upgrade-2026-11-06

- Path: ~/workspace/stealth-intel-upgrade-2026-11-06/
- Verified counts: 3 files, 77,098 bytes total (matches the audit): arxiv-papers.md 35,563 bytes and 194 lines, books-pdfs.md 22,070 bytes and 145 lines, datasets.md 19,465 bytes and 141 lines. All dated 2026-11-06.
- What it is: a three-lane upgrade research set written 2026-11-06. Each lane checked the existing corpus first, named what was already owned, and then reported only verified new material with a stated route or source for each item.
- arxiv-papers.md (lane 1): 21 numbered new arXiv papers across four topics: probabilistic forecasting and calibration (items 1 to 5, including adaptive conformal inference and conformalized quantile regression), forecasting benchmark design (items 6 to 8, ForecastBench and human-level forecasting with language models), sports forecasting models and betting-market structure (items 9 to 15, including within-play valuation with tracking data, dynamic Bradley-Terry, and beating the bookies), and reasoning under uncertainty and forecast aggregation (items 16 to 21, LLM calibration and crowd aggregation). A front section names 8 books and 5 repos already in the corpus so they are not double counted as finds.
- books-pdfs.md (lane 3): 13 new verified full texts with legal full-text routes, numbered 2.1 to 2.13: Murphy, Probabilistic Machine Learning: Advanced Topics; Bishop, Pattern Recognition and Machine Learning; MacKay, Information Theory, Inference, and Learning Algorithms; Sutton and Barto, Reinforcement Learning: An Introduction; Barber, Bayesian Reasoning and Machine Learning; Boyd and Vandenberghe, Convex Optimization; Hastie, Tibshirani and Friedman, The Elements of Statistical Learning; Hernan and Robins, Causal Inference: What If; Peters, Janzing and Scholkopf, Elements of Causal Inference; Vershynin, High-Dimensional Probability; Diebold, Forecasting (2024 edition); Hennig, Osborne and Kersting, Probabilistic Numerics; Goodfellow, Bengio and Courville, Deep Learning. A front section lists already-owned advanced titles in 27 bullets drawn from the 205 mega-sweep PDFs inventoried under M3. The file closes with one borderline exclusion and a gap note naming must-haves with no legal full-text route found.
- datasets.md (lane 2): 13 numbered new datasets: 6 in section A (NFL and NCAAF lines, props, and tracking, including the Spreadspoke Kaggle betting history with kickoff weather, weekly NFL odds, US Sports Master closing odds, a graded player props archive, the CFBD betting lines API, and NFL Big Data Bowl 2026), 4 in section B (prediction markets: Polymarket, Kalshi, PredictDesks, and a timestamped football forecasts set), and 3 in section C (forecasting and calibration corpora: ForecastBench datasets, a resolved Metaculus and forecasting-tournament corpus, and the Monash archive), plus an OpenAlex lane on dataset papers and a gap note on what does not exist. Its stated verdict: the corpus owned play-by-play and tracking but no closing-line truth, no graded props, and no resolved forecasting questions; this file supplies those three.
- Relation to the main sweep: a research and shopping-list layer, not a download collection. Its already-owned sections point back at the M3 mega-sweep library; its new items are named targets with routes, most not downloaded inside this tree.

---

## M15. dfs-training-data-hunt, library part (2026-11-08)

- Path: ~/workspace/dfs-training-data-hunt/library/ (parent tree ~/workspace/dfs-training-data-hunt/, all dated 2026-11-08)
- Verified counts: library/ holds 35 files (matches the audit): 16 research PDFs under library/pdfs/, 16 text extracts under library/text/, MANIFEST.md, and 2 download logs (download.log, bda3.log).
- What it is: the library arm of a DFS training-data hunt: sixteen foundational papers and books for DFS and sports modeling, each downloaded with a text extract. Eleven are arXiv papers; the rest are two theses, an SSAC 2021 paper, and two books (Think Stats 2 and Gelman et al., Bayesian Data Analysis 3).
- Relation to the main sweep: named in no lane file. One overlap: the Newell 2017 thesis is held here in full and appears in M20 as a partial dossier. The BDA3 copy here is a second copy of a title also listed as owned in the M3 mega-sweep set. Only the library part is inventoried in this supplement; the parent tree also holds lane documents, specs, and a repos subtree that belong to other lanes.
- The 16 PDFs:
- arxiv_1601.04203.pdf
- arxiv_1802.00998.pdf
- arxiv_1906.01760.pdf
- arxiv_1906.11373.pdf
- arxiv_2207.13747.pdf
- arxiv_2305.10262.pdf
- arxiv_2311.03490.pdf
- arxiv_2403.14769.pdf
- arxiv_2406.16171.pdf
- arxiv_2407.08508.pdf
- arxiv_2409.04889.pdf
- bda3_gelman.pdf (Gelman et al., Bayesian Data Analysis, 3rd ed.)
- newell_2017_kstate_thesis.pdf (Newell 2017, Kansas State thesis)
- selig_2018_vienna_thesis.pdf (Selig 2018, Vienna thesis)
- sharpstack_ssac2021.pdf (SSAC 2021 paper)
- thinkstats2.pdf (Think Stats 2)

---

## M16. user/files research PDFs (Garrett handovers)

- Path: ~/workspace/user/files/
- Verified: the folder is a large mixed upload folder. Exactly 4 research PDFs in it carry dates inside the window, and all 4 match the audit names. Two older PDFs in the same folder (a Sep 12 billing document and the Sep 20 GSE Week 2 lineup card) fall before the window and are excluded.
- The 4 PDFs, with size and subject as titled:
- The_Probabilistic_Relevance_Framework_BM25_and_Bey.pdf, 423,997 bytes, dated 2026-11-05. The probabilistic relevance framework paper behind BM25 and beyond: the foundational ranking model from information retrieval.
- PostHog_516325_Executive_HogQL_and_CopilotKit_OpenDots_Spaces.pdf, 189,930 bytes, dated 2026-11-07. A PostHog executive document (account 516325) covering HogQL, with CopilotKit and OpenDots Spaces material.
- GSE_GSI_SEO_WCAG22_and_Hybrid_Cloud_Audit_2026_11_06.pdf, 212,832 bytes, dated 2026-11-07. An audit of GSE and GSI covering SEO, WCAG 2.2 accessibility, and hybrid cloud, dated 2026-11-06 in its title.
- Unified_Quantitative_NFL_Projection_Architecture.pdf, 455,033 bytes, dated 2026-11-10. A unified quantitative architecture document for NFL projections.
- Relation to the main sweep: the main sweep inventoried ~/workspace/your_files/ (5 PDFs) as its user-handover source. This separate ~/workspace/user/files/ folder was not named in any lane file.

---

## M20. dk-dfs-library (2026-11-07 to 2026-11-11)

- Path: ~/workspace/dk-dfs-library/
- Verified counts: 19,210,158 bytes (matches the audit). File count basis: 315 files on disk including the .git internals of the code clones; 228 content files excluding .git, which is the figure the audit printed. The audit byte total is a whole-tree figure, so its two numbers rest on different bases; both are stated here so the record is exact. File dates run 2026-11-07 to 2026-11-11.
- Contents: 9 PDF papers, 7 paper dossiers under dossiers/, 5 text extracts under text/, MANIFEST.md, a code/ subtree holding the library code clones, and one extra note (rams-no-puka-adams-2021-2026.md).
- What it is: a DFS research library: the core academic papers on DFS lineup optimization and robust portfolio construction, each with a dossier and a text extract, plus the working code that implements them.
- Relation to the main sweep: the GitHub lane carries the library 3 code clones (pydfs-lineup-optimizer, draftfast, RobustDFS) but the PDFs, dossiers, and texts were not inventoried in the books lane. One paper overlaps M15: Newell 2017, held in full there and held here as a partial dossier.
- The 9 PDFs. Under pdfs/ (5):
- getty_etal_2018_siam_review.pdf (Getty et al. 2018, SIAM Review)
- haugh_singal_2019_columbia.pdf (Haugh and Singal 2019, Columbia)
- hunter_vielma_zaman_arxiv1604.01455v3.pdf (Hunter, Vielma and Zaman, arXiv:1604.01455)
- mahoney_2023_arxiv2309.15253.pdf (Mahoney 2023, arXiv:2309.15253)
- mbeledogu_2023_ssac.pdf (Mbeledogu 2023, SSAC)
- Under code/RobustDFS/Documents/ (4):
- DFS Robust Optimization Problem Formulation.pdf
- Data Whitening.pdf
- Projection to PSD Derivation.pdf
- SSAC23 RobustDFS Manuscript_Final.pdf
- The 7 dossiers under dossiers/:
- bergner_2017_PARTIAL.md
- getty_etal_2018.md
- haugh_singal_2021.md
- hunter_vielma_zaman_2019.md
- mahoney_2023.md
- mbeledogu_2023.md
- newell_2017_PARTIAL.md

---

## Supplement totals and audit corrections

PDF files inventoried in this supplement, by collection: M3 research-library 420 (whole tree; 209 of them in pdfs/), M4 research-pdfs-2026-10-30 50, M5 research-deep-wave2-2026-10-30 31, M6 eng-mine 361, M15 dfs-training-data-hunt library 16, M16 user/files 4, M20 dk-dfs-library 9. Total: 891 PDF files. M1 holds no PDFs (it briefs papers held in the Sports docs tree), M13 holds 7 MD dossiers, and M14 holds 3 research MDs naming further papers, books, and datasets.

Audit counts found wrong in this pass, stated plainly:
1. M3: the audit put 420 PDFs with 2,816,293,362 bytes under pdfs/. Wrong on placement and bytes. pdfs/ holds 209 PDFs at 2,179,099,337 bytes; 420 is the whole-tree PDF count at 6,679,661,440 bytes, spread over pdfs/, mega-sweep-2026-11-06, skeleton-books-2026-11-06, and wayback-retry-2026-11-07. The collection own GAP-HUNT document agrees with the recount (233 files in pdfs/, 209 PDFs).
2. M4: the audit counted 53 extracted text files under text/. The recount finds 50. Wrong by 3.
3. M20: the audit printed 228 files beside a whole-tree byte total. The 228 is a content-file count excluding clone .git internals; the tree holds 315 files on disk. Not a wrong number, but a mixed basis, corrected here by stating both.

Every other audit figure checked in this pass (M1 all counts and the 3,053 unique briefs, M3 tree totals of 1,118 files and 7,785,071,553 bytes, M4 totals, M5 all counts, M6 all counts, M13, M14, M15, M16, M20 PDFs, dossiers, and bytes) matched the recount exactly.
