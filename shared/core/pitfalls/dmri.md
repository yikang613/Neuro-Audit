# Diffusion MRI (dMRI) rigor pitfalls

Extends the core catalog with failure modes specific to diffusion MRI (DTI/DKI/NODDI, tractography, connectomics, TBSS); assumes the generic leakage/multiplicity/imbalance/atlas/CV entries in `rigor-pitfall-catalog.md` are already applied and does not repeat them.

---

### 1. Tractography anatomical false positives / streamline invalidity
**Failure mode:** Streamlines are treated as real axonal pathways. Diffusion tractography recovers most true bundles but simultaneously generates a comparable or larger volume of anatomically invalid connections (false-positive bundles, bottleneck/crossing errors), so a reconstructed "connection" may not exist.
**Check:** Is any anatomical constraint or false-positive control used (anatomically-constrained tractography, waypoint/exclusion ROIs, known-tract validation)? Are novel or long-range "connections" treated as real without acknowledging tractography's specificity limit?
**Quote:** the tractography-method sentence and any sentence asserting a specific pathway/connection as anatomically real.
**Clean:** false-positive risk acknowledged; anatomical priors/exclusion masks used; connectivity framed as an estimate, not proven anatomy; ideally validated against known tracts.
**Source:** Maier-Hein et al. 2017 (Nat Commun, tractography challenge); Jones, Knösche & Turner 2013 (NeuroImage).
<!-- source-id: maier-hein-2017-tractography -->

### 2. Preprocessing correction chain (eddy/motion, susceptibility, Gibbs, denoising)
**Failure mode:** Standard diffusion artefacts are left uncorrected. Eddy-current and subject motion distort/misalign volumes; EPI susceptibility warps the DWIs relative to structure; Gibbs ringing biases metrics near tissue boundaries; thermal noise inflates FA (noise floor). Each systematically corrupts derived metrics.
**Check:** Does Methods report eddy-current + motion correction (with b-vector rotation), susceptibility/EPI distortion correction (topup/fieldmap or reverse-PE), Gibbs-ringing removal, and denoising? Are b-vectors rotated after motion correction?
**Quote:** the preprocessing sentence(s) listing (or omitting) each correction step and the tool used.
**Clean:** named pipeline with eddy+motion, topup/fieldmap distortion correction, Gibbs and MP-PCA denoising, and explicit b-vector reorientation.
**Source:** Andersson, Skare & Ashburner 2003 (NeuroImage, topup); Andersson & Sotiropoulos 2016 (NeuroImage, eddy); Kellner et al. 2016 (MRM, Gibbs); Veraart et al. 2016 (NeuroImage, MP-PCA); Jones & Cercignani 2010 (NMR Biomed, pitfalls review).

### 3. Single-tensor crossing-fibre limitation and FA/MD (mis)interpretation
**Failure mode:** A single diffusion tensor is fit and FA/MD read as "integrity." But 60–90% of white-matter voxels contain crossing/fanning fibres, where FA is intrinsically low and non-monotonic — so an FA difference can reflect crossing geometry, not axonal change. FA/MD are also non-specific (myelin, axon density, dispersion, packing all move them).
**Check:** Are results in crossing-fibre regions (e.g. centrum semiovale, pons) interpreted as microstructural change from a single-tensor FA? Is FA/MD equated with "integrity," "myelination," or "fibre count"?
**Quote:** the sentence assigning biological meaning to an FA/MD change, and the model/acquisition it rests on.
**Clean:** crossing-fibre non-specificity acknowledged; "integrity"/mechanistic language avoided or hedged; higher-order model (CSD/DKI/NODDI) used where geometry matters.
**Source:** Jeurissen et al. 2013 (Hum Brain Mapp, crossing-fibre prevalence); Jones, Knösche & Turner 2013 (NeuroImage, "do's and don'ts").

### 4. Free-water / CSF partial-volume contamination
**Failure mode:** Voxels near ventricles/sulci mix tissue with CSF; the fast free-water component lowers FA and raises MD independent of tissue microstructure. Because CSF fraction rises with age/atrophy/disease, uncorrected free water masquerades as a group difference (classically in fornix, periventricular WM).
**Check:** Is free-water elimination or a CSF/free-water compartment modeled? Are periventricular/fornix findings plausibly CSF-partial-volume rather than tissue? Is CSF fraction correlated with the grouping variable?
**Quote:** the metric-computation sentence (single-tensor vs free-water-corrected) and any periventricular finding.
**Clean:** free-water-corrected metrics (or FW-fraction reported/covaried); periventricular effects checked against CSF contamination.
**Source:** Pasternak et al. 2009 (MRM, free-water elimination); Metzler-Baddeley et al. 2012 (NeuroImage, CSF-contamination correction). *(Distinct from #12: free-water compartment, not atrophy-driven registration bias.)*

### 5. Model–acquisition mismatch (b-value / shell adequacy for the model)
**Failure mode:** The fitted model exceeds what the acquisition supports. DTI fit at high b (>~1500 s/mm²) violates the Gaussian assumption; DKI requires ≥2 non-zero b-values; NODDI/multi-compartment models require multi-shell data and often rely on fixed parameters that may be invalid in pathology. Fitting a rich model to inadequate data yields unstable, biased parameters.
**Check:** Do the shells/b-values and directions match the model's requirements? Is DTI fit only within its valid b-range? Are NODDI fixed-parameter assumptions (e.g. fixed intrinsic diffusivity) stated and appropriate for the cohort?
**Quote:** the acquisition sentence (b-values, #shells, #directions) alongside the model named.
**Clean:** acquisition explicitly matched to model; DTI restricted to low-b Gaussian regime; multi-shell for DKI/NODDI; fixed assumptions justified.
**Source:** Jensen et al. 2005 (MRM, DKI); Zhang et al. 2012 (NeuroImage, NODDI); Jones & Cercignani 2010 (NMR Biomed).

### 6. Gradient nonlinearity / b-matrix accuracy
**Failure mode:** Real gradient fields deviate from ideal away from isocentre, so the effective b-value and gradient direction (the b-matrix) vary spatially. Uncorrected, this imposes a spatially-varying bias on FA/MD — a systematic confound when comparing regions, or across scanners/gradient hardware with different nonlinearity.
**Check:** Is gradient-nonlinearity correction applied (especially for high-performance/Connectom-class gradients or multi-site data)? Are the b-values/b-vectors the nominal or the corrected effective ones? Are cross-scanner comparisons made without accounting for gradient hardware?
**Quote:** the scanner/gradient description and any gradient-nonlinearity / b-matrix correction statement (or its absence).
**Clean:** gradient-nonlinearity correction applied; effective b-matrix used; hardware differences acknowledged in multi-site work.
**Source:** Bammer et al. 2003 (MRM); Sotiropoulos et al. 2013 (NeuroImage, HCP diffusion processing).

### 7. Motion → spuriously reduced-FA group difference
**Failure mode:** Head motion during diffusion encoding causes signal dropout and volume misalignment that systematically *lowers* FA (and perturbs MD). If the patient/older group moves more, this produces a spurious "FA reduction" that is a motion artefact, not biology — a diffusion-specific confound beyond generic fMRI motion.
**Check:** Is a motion summary (e.g. from eddy, mean RMS displacement, #dropout slices/outlier volumes) compared **between groups**? Is motion included as a covariate or motion-matched? Is slice/volume outlier replacement used?
**Quote:** the motion-QC sentence and any between-group motion comparison; the FA group-difference claim.
**Clean:** group motion quantified and compared, motion covaried or matched, outlier replacement applied; FA effect survives motion control.
**Source:** Yendiki et al. 2014 (NeuroImage, spurious group differences from motion); Ling et al. 2012 (Hum Brain Mapp).

### 8. Streamline count as "connection strength" and arbitrary connectome thresholds
**Failure mode:** Connectome edges are weighted by raw streamline count and interpreted as connection strength, but streamline count is biased by bundle length, curvature, seeding, and reconstruction — it is not a quantitative measure of connectivity. Edges are then thresholded/binarized at arbitrary cutoffs, and graph metrics depend on that undocumented choice.
**Check:** Is edge weight defined by raw streamline count without filtering/normalization (SIFT/SIFT2, length correction)? Is the connectome threshold (density/consistency) justified, and are graph results shown stable across thresholds?
**Quote:** the edge-weight definition sentence and the thresholding/density sentence.
**Clean:** streamline-count bias acknowledged; SIFT/SIFT2 or normalization applied; threshold justified with a sensitivity analysis across densities; specificity/false-positive trade-off discussed.
**Source:** Jones, Knösche & Turner 2013 (NeuroImage); Smith et al. 2013/2015 (NeuroImage, SIFT/SIFT2); Zalesky et al. 2016 (NeuroImage, sensitivity vs specificity); de Reus & van den Heuvel 2013 (NeuroImage).

### 9. TBSS skeleton-projection artefacts
**Failure mode:** TBSS projects each subject's FA onto a group skeleton to sidestep registration error, but the projection itself is imperfect: residual misregistration, the arbitrary FA skeleton threshold, and the tubular one-value-per-skeleton-point assumption break down in thin, crossing, or atrophic regions — producing or hiding effects depending on projection behaviour.
**Check:** Is the skeleton FA threshold reported and its sensitivity examined? Is registration quality checked? Are effects near thin/crossing structures interpreted cautiously? Is smoothing/projection distance stated?
**Quote:** the TBSS-parameters sentence (skeleton threshold, registration target, projection settings).
**Clean:** registration QC reported; skeleton threshold and projection settings stated with sensitivity check; findings not over-localized to a skeleton voxel; caveats near crossing/atrophic regions noted.
**Source:** Smith et al. 2006 (NeuroImage, TBSS); Bach et al. 2014 (NeuroImage, TBSS methodological considerations); Zalesky 2011 (Magn Reson Imaging, skeleton-projection misalignment).

### 10. Tract/ROI selection and bundle-dissection reproducibility
**Failure mode:** The tract or ROI reported is chosen after seeing where the effect is (dMRI-specific double-dipping), and/or the "virtual dissection" of that bundle is operator-dependent: independent experts segmenting the same bundle from the same data disagree substantially, so a tract-of-interest result may not reproduce under different seeding/waypoint choices.
**Check:** Was the tract/ROI pre-specified (not chosen from the group contrast)? Is the dissection protocol (seeds, inclusion/exclusion ROIs, atlas) fully specified and reproducible? Any inter-rater/automated-protocol reliability reported?
**Quote:** the tract-selection sentence and the dissection-protocol description; whether selection preceded or followed the result.
**Clean:** pre-registered/hypothesis-driven tract set or whole-brain correction; explicit, reproducible dissection protocol (ideally automated); reliability acknowledged. (See core catalog #3 for general circularity.)
**Source:** Rheault et al. 2020 (Hum Brain Mapp, Tractostorm); Schilling et al. 2021 (NeuroImage, dissection variability); Kriegeskorte et al. 2009 (Nat Neurosci, circularity).

### 11. Scan–rescan and cross-site reproducibility of diffusion metrics
**Failure mode:** Diffusion metrics vary with scanner, gradient hardware, protocol, and session; effect sizes can be smaller than measurement reliability. Multi-site data are pooled without harmonization, or a within-cohort effect is reported without evidence it exceeds scan–rescan variability.
**Check:** Is multi-site data harmonized (e.g. ComBat) and is site cross-tabulated with group? Is any reliability figure (ICC / coefficient of variation) given for the reported metric? Is the claimed effect larger than known scan–rescan variation?
**Quote:** the site/scanner + harmonization sentence and any reproducibility (ICC/CoV) statement.
**Clean:** metrics harmonized across sites (fit within training folds — see core #2), reliability reported, effect contextualized against scan–rescan variability.
**Source:** Fortin et al. 2017 (NeuroImage, ComBat for DTI); Vollmar et al. 2010 (NeuroImage, intra-/inter-site FA reproducibility).

### 12. FA group differences confounded by macrostructure (atrophy, registration)
**Failure mode:** Apparent white-matter FA/MD group differences are driven by macrostructure, not microstructure: atrophy increases CSF partial volume in a voxel, and larger anatomical differences between groups produce residual registration misalignment — both bias voxelwise metrics without any tissue change. Partial volume thus acts as a hidden covariate correlated with age/disease.
**Check:** Is partial-volume/atrophy controlled (free-water correction, CSF-fraction or TIV covariate)? Is registration quality equivalent across groups? Could the FA effect follow the atrophy pattern rather than a tract?
**Quote:** the confound-control sentence (partial volume/atrophy/registration) and the FA-difference claim near atrophic/periventricular tissue.
**Clean:** partial-volume/atrophy modeled or corrected; registration QC compared across groups; FA effect shown independent of macrostructural difference.
**Source:** Vos et al. 2011 (NeuroImage, partial volume as a hidden covariate); Bach et al. 2014 (NeuroImage, registration in voxelwise dMRI). *(Distinct from #4: atrophy/registration mechanism, not free-water compartment.)*

---

## Severity note (dMRI-specific triage)
- **Fatal:** tractography false positives sold as real anatomy (#1); motion-driven FA group difference (#7); tract selected on the contrast (#10).
- **Major:** missing preprocessing corrections (#2); crossing-fibre / "integrity" misinterpretation (#3); free-water / atrophy confound (#4, #12); model–acquisition mismatch (#5); streamline-count "strength" and arbitrary thresholds (#8).
- **Correctness / bounds a claim:** gradient nonlinearity (#6); TBSS projection settings (#9); reproducibility / harmonization gaps (#11).
