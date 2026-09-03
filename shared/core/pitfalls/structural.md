# Structural MRI / morphometry rigor pitfalls

Failure modes specific to T1-derived morphometry — VBM, cortical thickness/surface, subcortical volumetry, and longitudinal change — where the measurement pipeline (motion, segmentation, registration, software, head-size and template choices) manufactures or erases the effect; each entry deepens or complements the cross-cutting core catalog.

---

### 1. In-scanner motion biases thickness/volume downward
**Failure mode:** Subtle head motion during the (long) T1 acquisition blurs the gray/white boundary, and automated pipelines read that blur as **thinner cortex and smaller volume**. Because clinical/elderly/pediatric groups move more, a pure motion artifact is reported as "atrophy" in the patient group.
**Check:** Is a T1 motion/quality proxy (manual rating, Euler number, or a motion estimate) compared **between groups** and controlled? Are motion-flagged scans excluded or the metric used as a covariate?
**Quote:** the sentence stating T1 QC / motion handling, and any between-group QC comparison (or its absence next to a thinning/atrophy claim).
**Clean:** motion/quality proxy computed per scan, compared across groups, and either matched, covaried, or used to exclude; residual thinning survives that control.
**Source:** Reuter et al. 2015 (NeuroImage, motion reduces GM volume/thickness estimates); Alexander-Bloch et al. 2016 (Hum Brain Mapp, subtle in-scanner motion biases automated anatomy). Extends core #9.
<!-- source-id: reuter-2015-motion-morphometry -->

### 2. FreeSurfer / software version and platform effects
**Failure mode:** Cortical thickness and volume estimates shift with the **pipeline version, OS, and hardware** — differences large enough to change group statistics — so results reprocessed or pooled across versions are not comparable, and a cross-version difference can masquerade as a biological one.
**Check:** Are the exact software **version, OS/build, and platform** stated, and identical for **all** subjects (both groups, all timepoints, all sites)? Was any subset reprocessed on a different version?
**Quote:** the methods sentence naming the pipeline/version (e.g. "FreeSurfer v6.0.0"), and any statement that cohorts/timepoints were processed at different times.
**Clean:** single named version + platform for the whole sample; if versions unavoidably differ, version modeled as a covariate or shown not to confound the effect.
**Source:** Gronenschild et al. 2012 (PLoS ONE, FreeSurfer version differences up to ~8.8% volume / ~2.8% thickness; smaller workstation/OS effects).

### 3. VBM validity rests on registration accuracy
**Failure mode:** VBM interprets residual **misregistration as tissue difference**. Where nonlinear normalization systematically fails — atrophied, lesioned, or anatomically variant brains — the group "gray-matter difference" is a registration difference, not biology. This is the core of the "should VBM be used at all" critique.
**Check:** Is registration quality assessed (e.g. mean deformation, visual overlay on the template) and shown comparable **across groups**? Are focal findings sited where normalization is known to fail (ventricular margins, medial temporal lobe)?
**Quote:** the normalization-method sentence and any registration-QC statement; the location of the headline cluster.
**Clean:** high-dimensional registration (DARTEL/ANTs), registration quality QC'd and comparable across groups, findings not confined to high-deformation borders; ROI/surface confirmation of key clusters.
**Source:** Bookstein 2001 (NeuroImage, "'Voxel-based morphometry' should not be used with imperfectly registered images"); Ashburner & Friston 2000 (NeuroImage, VBM methods).

### 4. Template / normalization-target mismatch
**Failure mode:** Registering to a template that does not fit the population — an adult MNI template for children or heavily atrophied elderly — biases normalization **systematically by group**. Building a study-specific template only from controls (or asymmetrically across groups) bakes the group contrast into the target itself.
**Check:** Is the template **age/population-appropriate**? If study-specific, was it built symmetrically from **all** groups (not controls only)? Is the same target used for every subject?
**Quote:** the template sentence (which template, how built, from whom).
**Clean:** age/population-appropriate or study-specific template built from a balanced sample across all groups; a single common target for all subjects.
**Source:** Ashburner & Friston 2000 (NeuroImage, template choice must match the population); Fonov et al. 2011 (NeuroImage, unbiased age-appropriate templates).

### 5. VBM modulation: concentration vs volume
**Failure mode:** Unmodulated VBM measures gray-matter **concentration/density** after warping; modulated VBM (Jacobian-scaled) measures **volume**. Papers conflate the two, or report "volume loss" from unmodulated maps — a different quantity with a different interpretation.
**Check:** Is it stated whether analyses are **modulated** (Jacobian-adjusted)? Does the claimed quantity ("volume" vs "concentration/density") match the modulation choice?
**Quote:** the sentence specifying modulated/unmodulated, and the word used for the finding ("volume"/"density").
**Clean:** modulation status stated explicitly; the interpretive term matches it (modulated → volume; unmodulated → concentration).
**Source:** Good et al. 2001 (NeuroImage, modulation for volume); Ashburner & Friston 2000 (NeuroImage).

### 6. Smoothing-kernel dependence
**Failure mode:** VBM/surface results depend on the **FWHM smoothing kernel**; a kernel picked (implicitly or explicitly) because it makes a cluster significant is a garden-of-forking-paths choice. Kernel size also sets the spatial scale of the matched filter and the validity of the parametric random-field correction.
**Check:** Is the kernel FWHM stated and **justified** a priori (not tuned to the result)? Is sensitivity to kernel choice reported or acknowledged?
**Quote:** the smoothing sentence (kernel FWHM) and any justification.
**Clean:** kernel fixed a priori and justified by the expected effect scale; ideally robustness to kernel shown, or a scale-free method (e.g. TFCE) used.
**Source:** Ashburner & Friston 2000 (NeuroImage, smoothing, matched-filter and Gaussian-random-field assumptions).

### 7. Head-size / TIV correction method
**Failure mode:** The **method** of intracranial-volume correction changes the answer. Proportional (divide-by-TIV) correction assumes a zero-intercept proportionality that rarely holds; it over- or under-corrects and can **reverse** a group difference relative to the regression/covariate (ANCOVA/residual) approach — especially when groups differ in head size or the covariate interacts with group.
**Check:** Which adjustment (proportion vs covariate/residual) is used, and is it justified? Do groups differ in TIV such that the method matters? Was TIV estimated identically for all subjects?
**Quote:** the head-size-correction sentence and the group TIV comparison.
**Clean:** TIV entered as a covariate (or residual method) rather than a raw ratio; sensitivity to the choice noted when groups differ in head size; TIV from one consistent method.
**Source:** Barnes et al. 2010 (NeuroImage, "Head size, age and gender adjustment in MRI studies: a necessary nuisance?"). Extends core #11.

### 8. Longitudinal asymmetric-processing bias
**Failure mode:** Cross-sectional or **asymmetric** longitudinal pipelines process timepoints independently, or resample follow-up to baseline (smoothing only the follow-up). The interpolation asymmetry **inflates apparent atrophy** and adds noise; ordering effects and regression-to-the-mean further bias baseline-dependent change estimates. An asymmetric pipeline can create a change that is entirely processing.
**Check:** Is an **unbiased within-subject template** / inverse-consistent longitudinal stream used (not independent per-timepoint runs)? Is processing order symmetric across timepoints and groups?
**Quote:** the longitudinal-processing sentence (independent per-timepoint vs unbiased within-subject template).
**Clean:** symmetric, inverse-consistent registration to a within-subject template; identical treatment of all timepoints; change estimates not confounded with baseline via regression-to-the-mean.
**Source:** Reuter et al. 2012 (NeuroImage, unbiased within-subject template); Reuter & Fischl 2011 (NeuroImage, avoiding asymmetry-induced bias); Yushkevich et al. 2010 (NeuroImage, asymmetric normalization overestimates hippocampal atrophy in ADNI).

### 9. Segmentation / partial-volume errors and missing QC
**Failure mode:** Automated segmentation and surface reconstruction fail silently — skull-strip errors, pial/white surface leaks into dura or vessels, partial-volume voxels at tissue borders — and the failures are **non-random by group** (more atrophy → more failures). Papers report no QC of the derived surfaces/segmentations.
**Check:** Is there a stated **QC protocol** (manual inspection and/or a quantitative metric such as the Euler number) with pass/fail counts and exclusions? Is QC failure rate compared across groups?
**Quote:** the QC sentence (protocol, metric, N excluded), or its absence.
**Clean:** documented QC — manual review and/or Euler number — with exclusion counts reported and failure rate balanced across groups; edits (if any) applied blind to group.
**Source:** Rosen et al. 2018 (NeuroImage, Euler number as a quantitative structural-quality metric, AUC 0.98–0.99).

### 10. Scanner, field-strength, upgrade, and multi-site structural effects
**Failure mode:** Thickness and volume estimates shift with **field strength, manufacturer, sequence, and even a mid-study scanner upgrade** — the same subject measures differently. When these are confounded with group, timepoint, or site, the acquisition change is read as biology.
**Check:** Are scanner/field-strength/sequence and any **upgrade date** cross-tabulated against group and timepoint? Was harmonization (e.g. ComBat) fit inside training folds only (see core #2)?
**Quote:** the acquisition table and any statement of a scanner upgrade or protocol change mid-study.
**Clean:** acquisition balanced across groups/timepoints or modeled/harmonized; upgrades documented and controlled; test-retest or phantom stability acknowledged.
**Source:** Han et al. 2006 (NeuroImage, field strength/upgrade/manufacturer affect cortical-thickness reliability); Barnes et al. 2010 (NeuroImage, scanner-upgrade effects). Extends core #2.

### 11. Mass-univariate false positives in VBM / surface analyses
**Failure mode:** Voxel- or vertex-wise testing across the whole brain without valid correction, or reliance on **parametric** cluster inference whose assumptions (Gaussian smoothness, stationarity) are violated — inflating false positives, markedly so in single-case or unbalanced designs.
**Check:** Is correction **whole-brain and valid** (permutation / TFCE, or cluster-FWE with assumptions met), the number of tests stated, and the cluster-forming threshold pre-specified? Any single-case VBM read with parametric stats?
**Quote:** the correction sentence (method, threshold, corrected vs uncorrected p).
**Clean:** permutation-based / TFCE inference (or assumption-checked cluster-FWE); pre-specified thresholds; single-case designs use non-parametric statistics.
**Source:** Scarpazza et al. 2013 (NeuroImage 70:175–188, very high false-positive rates in *single-case* VBM); Scarpazza et al. 2015 (Neurosci Biobehav Rev 52:49–55, VBM false-positive rates — balanced designs are *not* FP-vulnerable). Extends core #6.

### 12. Conflating thickness, surface area, and volume
**Failure mode:** Cortical **volume = thickness × surface area**, but thickness and area are largely **independent** and genetically/developmentally distinct. Treating volume as interchangeable with thickness (or attributing a volume effect to "thinning") mis-assigns the biology and loses power to the measure that actually carries the effect.
**Check:** Does the chosen morphometric phenotype (thickness / area / volume) match the claim? Is a volume finding decomposed, or at least not verbally reduced to "thinning" without evidence?
**Quote:** the sentence naming the measure and the biological term applied to it.
**Clean:** phenotype chosen deliberately and named precisely; thickness and area treated as distinct; volume effects not silently re-described as thinning.
**Source:** Winkler et al. 2010 (NeuroImage, thickness and surface area are independent; volume is their product).
