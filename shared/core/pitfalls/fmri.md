# Functional MRI (fMRI) rigor pitfalls

Failure modes specific to task and resting-state fMRI that invalidate or weaken a paper and that a general reviewer misses; extends the core catalog (do not re-litigate its generic leakage/multiplicity/imbalance entries — the entries below go deeper on the fMRI-specific mechanism).

---

### 1. Cluster-inference false positives (parametric RFT thresholds)
**Failure mode:** Whole-brain voxelwise maps thresholded by cluster *extent* using parametric random field theory (SPM/FSL Gaussian RFT, AFNI 3dClustSim) with a liberal cluster-forming threshold (e.g. voxel p<0.01, or p<0.001 uncorrected as the only control) violate RFT's smoothness/Gaussian-shape assumptions and yield familywise false-positive rates far above 5% (empirically up to ~70%). Includes results from the pre-2015 AFNI 3dClustSim bug.
**Check:** Is spatial-extent inference parametric or nonparametric permutation? What was the cluster-forming threshold, and is a FWE/voxelwise correction reported? Any "p<0.001 uncorrected, k>N voxels" standing alone?
**Quote:** the thresholding sentence — cluster-forming threshold, correction method + software/version, and the extent threshold.
**Clean:** nonparametric permutation cluster inference (FSL randomise, SnPM) or threshold-free cluster enhancement; cluster-forming threshold ≥ p<0.001; FWE-corrected; AFNI version post-dating the 3dClustSim fix.
**Source:** Eklund, Nichols & Knutsson 2016 (PNAS, "Cluster failure"); Smith & Nichols 2009 (TFCE). Extends core #6.
<!-- source-id: eklund-2016-cluster-failure -->

### 2. Double dipping / non-independent ROI selection ("voodoo correlations")
**Failure mode:** An ROI, peak voxel, or voxel set is selected using the same data and contrast it is then tested on — defining a region by a group activation and reporting its effect size, or selecting voxels that correlate with a behavioral/trait score and then reporting that (inflated) correlation. Non-independent selection guarantees biased, often spectacular, effects.
**Check:** Was ROI/voxel selection independent of the effect reported (separate localizer, anatomical mask, leave-one-subject-out, or split-half)? Any "we identified voxels correlated with [trait], then computed the correlation within those voxels"?
**Quote:** the ROI/voxel-selection sentence *and* the sentence reporting the effect measured in that same ROI.
**Clean:** independent functional localizer or anatomical ROI; selection cross-validated / on held-out data; whole-brain corrected maps reported rather than selected-voxel effect sizes.
**Source:** Kriegeskorte et al. 2009 (Nat Neurosci, circular analysis / double dipping); Vul et al. 2009 (Perspect Psychol Sci, "voodoo correlations"). Extends core #3 with the fMRI-specific selection patterns.

### 3. Temporal autocorrelation / inadequate prewhitening (first-level GLM)
**Failure mode:** First-level GLM treats fMRI timepoints as independent, or uses inadequate autocorrelation modeling, so serial correlation in the BOLD time series inflates effective degrees of freedom and t/z statistics. Default prewhitening in common packages is itself inaccurate, especially at short (multiband) TR.
**Check:** Is temporal autocorrelation modeled (prewhitening: FSL FILM, SPM AR(1)/FAST)? Is the method named? For fast-TR data, is prewhitening adequacy addressed?
**Quote:** the first-level model sentence describing prewhitening / autocorrelation correction (or its absence).
**Clean:** prewhitening applied and named; autocorrelation adequacy checked for the TR used (higher-order/AR modeling for short TR).
**Source:** Woolrich et al. 2001 (NeuroImage, FILM); Olszowy et al. 2019 (Nat Commun, autocorrelation-modeling inadequacy at short TR).

### 4. HRF mis-modeling and task-design/timing confounds
**Failure mode:** A canonical HRF is assumed uniform across regions, subjects, and populations (it varies with region, age, and disease), biasing activation estimates; and/or the task design is inefficient or has timing confounds (collinear or too-rapid regressors, fixed condition order, stimulus-correlated motion) that the reader cannot evaluate. A group HRF-shape difference can masquerade as an amplitude "activation" difference.
**Check:** Is HRF variability accommodated (temporal/dispersion derivatives or FIR basis) where region/group HRF differences are plausible? Are trial timing, ISI/jitter, and design efficiency reported?
**Quote:** the HRF/basis-set sentence and the task-timing/design description.
**Clean:** HRF derivatives or flexible basis where appropriate; timing/jitter and design efficiency reported; group HRF differences considered before interpreting amplitude differences.
**Source:** Handwerker et al. 2004 (NeuroImage, HRF variability across subjects/regions); Lindquist et al. 2009 (NeuroImage, HRF modeling efficiency/bias/mis-modeling).

### 5. Reverse inference
**Failure mode:** Inferring engagement of a specific cognitive/affective process from activation in a region ("the amygdala activated, so the task evoked fear") when that region activates across many processes; the inference ignores the region's base rate and non-selectivity.
**Check:** Does the paper argue backward from activation location to a mental process without independent behavioral or quantitative (meta-analytic selectivity) support? Are region→process claims stated as fact?
**Quote:** the region-to-cognition inference sentence.
**Clean:** forward-inference framing; reverse-inference claims supported by selectivity evidence (Bayesian / meta-analytic, e.g. Neurosynth) or explicitly hedged as speculative.
**Source:** Poldrack 2006 (Trends Cogn Sci, "Can cognitive processes be inferred from neuroimaging data?"). Extends core #10 with the fMRI-specific mechanism.

### 6. Head motion → distance-dependent functional-connectivity confound
**Failure mode:** Head motion produces systematic, distance-dependent bias in FC (inflates short-range, reduces long-range correlations) that survives standard 6/12-parameter motion regression; when motion differs by group or age (patients/children move more), it masquerades as a connectivity "finding."
**Check:** Is framewise displacement (FD) reported and compared between groups? Is high-motion censoring/scrubbing or a validated denoiser (aCompCor, ICA-AROMA, expanded 24-param + spike regressors) applied? Is residual motion–FC coupling checked (QC-FC)?
**Quote:** the motion-QC sentence — FD threshold, censoring/scrubbing criteria, and any group FD comparison.
**Clean:** FD reported and group-matched; censoring or robust denoising applied; QC-FC / distance-dependence residual reported; motion-matched subsamples for group contrasts.
**Source:** Power et al. 2012 (NeuroImage, "Spurious but systematic correlations…"); Power et al. 2014; Satterthwaite et al. 2012. Extends core #9 with the FC-specific artifact.

### 7. Physiological (cardiac/respiratory) noise
**Failure mode:** Cardiac and respiratory cycles — and slower respiration-volume / heart-rate variation — induce BOLD fluctuations that, at typical TR, alias into the low-frequency band used for connectivity and can mimic or obscure neural signal; uncorrected, they inflate correlations, especially near vasculature and ventricles.
**Check:** Were physiological signals recorded and corrected (RETROICOR, RVT/RVHRcor), or removed via model-based nuisance regression (aCompCor, white-matter/CSF signals)? Is the correction named?
**Quote:** the physiological-noise / nuisance-regression sentence.
**Clean:** physiological recording + RETROICOR/RVT correction, or CompCor/tissue-based removal; method and regressor count stated.
**Source:** Glover et al. 2000 (MRM, RETROICOR); Birn et al. 2006 (respiration-related fluctuations); Chang & Glover 2009.

### 8. Global signal regression and induced spurious anticorrelations
**Failure mode:** Global signal regression mathematically re-centers the whole-brain correlation distribution toward zero, mandatorily introducing negative correlations that may be artifactual; it also distorts group comparisons, so a group difference in *global* signal appears as regional FC differences after GSR.
**Check:** Is GSR used? If anticorrelations (e.g. default-mode vs task-positive) are a headline, is their dependence on GSR acknowledged? If groups are compared, could a global-signal group difference create the FC difference?
**Quote:** the preprocessing sentence stating whether the global signal was regressed, and any claim resting on anticorrelations.
**Clean:** GSR decision stated and justified; results shown with and without GSR (or GSR-free alternatives such as CompCor); anticorrelation claims interpreted cautiously; global-signal group differences checked.
**Source:** Murphy et al. 2009 (NeuroImage, GSR and anti-correlated networks); Saad et al. 2012; Murphy & Fox 2017 (review).

### 9. Nuisance-regression / bandpass order (spectral misspecification)
**Failure mode:** Temporal bandpass filtering and nuisance (motion/physio) regression are done as separate, wrongly ordered steps — filtering the data but not the regressors, or regressing after filtering — which reintroduces previously removed noise into the passband and biases connectivity.
**Check:** Are temporal filtering and nuisance regression performed simultaneously (single GLM), or are regressors filtered identically to the data? Is the order of operations stated?
**Quote:** the preprocessing-order sentence (filtering vs. regression sequence).
**Clean:** simultaneous nuisance regression + filtering in one model, or regressors band-passed identically to the data (orthogonality preserved).
**Source:** Hallquist, Hwang & Luna 2013 (NeuroImage, "The nuisance of nuisance regression").

### 10. Low resting-state FC test–retest reliability / short scans
**Failure mode:** Resting-state FC estimates from short scans (a few minutes) have low test–retest reliability (edge-level ICC typically poor-to-fair); individual-difference and clinical claims built on unreliable estimates cannot replicate. Reliability rises with usable scan length, and motion censoring shortens usable time further.
**Check:** How long is the usable (post-censoring) resting-state scan? Is reliability/ICC evidence given for the FC measures used, especially for individual-difference or biomarker claims? Very short (<5 min) acquisition?
**Quote:** the acquisition sentence (scan duration, TR, volumes) and any reliability statement.
**Clean:** adequate scan length (well beyond 5 min; ~25–30 min for reliable individual-subject estimates); reliability/ICC reported or cited for the specific measure; claims scaled to the measured reliability.
**Source:** Birn et al. 2013 (NeuroImage, scan length vs. reliability); Noble, Scheinost & Constable 2019 (systematic review/meta-analysis); Laumann et al. 2015 / Gordon et al. 2017 (individual-subject data requirements).

### 11. Analytical flexibility / pipeline variability
**Failure mode:** fMRI pipelines admit thousands of defensible parameter/software combinations; the same dataset and hypotheses analyzed by independent teams yield materially different results. A single undisclosed pipeline invites (even unintentional) selection among forking paths.
**Check:** Is the pipeline fully specified (software + versions, key parameters)? Is robustness to reasonable analytic choices shown, or the analysis preregistered? Any sign of tried-then-dropped variants?
**Quote:** the pipeline-description passage (software, versions, parameters) and any preregistration/multiverse statement.
**Clean:** complete pipeline spec + versions; preregistration or multiverse/specification-curve robustness; code and derivatives shared.
**Source:** Botvinik-Nezer et al. 2020 (Nature, NARPS — 70 teams, one dataset); Carp 2012 (NeuroImage, analytic flexibility of fMRI). A researcher-degrees-of-freedom / forking-paths problem (cf. core #3 circularity).

### 12. Reporting completeness (COBIDAS)
**Failure mode:** Omission of the details needed to evaluate or reproduce an fMRI study — acquisition parameters (TR/TE/voxel size/volumes/multiband), stimulus timing, preprocessing steps and software versions, the exact model, the correction method and threshold, coordinate space, and effect sizes — leaving rigor unassessable.
**Check:** Against the COBIDAS checklist, are acquisition, preprocessing, modeling, inference (threshold + correction), space (MNI/Talairach), and software versions all reported? Peak tables with coordinates and effect sizes?
**Quote:** the missing or present methods elements (e.g. absent correction method, unstated software version, no coordinate space, no effect sizes).
**Clean:** COBIDAS-complete methods; full acquisition + preprocessing + model + inference reporting; versions, space, thresholds, and effect sizes given; data/code shared where possible.
**Source:** Nichols et al. 2017 (Nat Neurosci, COBIDAS / OHBM best-practices report).
