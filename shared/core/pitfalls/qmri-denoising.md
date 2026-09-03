# Quantitative MRI & denoising rigor pitfalls

Failure modes specific to relaxometry, diffusion/parameter mapping, and classical/deep denoising & reconstruction — where "cleaner image" and "true quantity" diverge, and where a proxy reference or self-consistency masquerades as validation. `Extends core #N` points to the shared rigor-pitfall catalog.

---

### 1. MR-native redundancy denoisers omitted as baselines
**Failure mode:** A new (usually deep) denoiser/reconstruction is benchmarked only against generic image priors (Gaussian/NLM/BM3D, TV) or against nothing, skipping the MR-native methods that exploit acquisition redundancy — MP-PCA random-matrix denoising, NORDIC, Patch2Self — which are strong, near-parameter-free, and are the real bar to beat.
**Check:** Are MP-PCA / NORDIC / Patch2Self (as appropriate: multi-direction dMRI, multi-echo, repeated fMRI) included as baselines, at matched acquisition/scan time and with stated parameters?
**Quote:** the baseline list and the sentence claiming superiority.
**Clean:** at least one redundancy-exploiting MR denoiser as baseline; scan-time-matched comparison; baseline settings reported.
**Source:** MP-PCA — Veraart et al. 2016 (NeuroImage 142:394); NORDIC — Moeller et al. 2021 (NeuroImage 226:117539), Vizioli et al. 2021 (Nat Commun 12:5181); Patch2Self — Fadnavis et al. 2020 (NeurIPS).
<!-- source-id: veraart-2016-random-matrix-denoising -->

### 2. Rician / non-central-χ noise-floor bias on magnitude images
**Failure mode:** Magnitude MR data are Rician (single coil) or non-central-χ (multi-coil GRAPPA/SENSE); at low SNR the noise floor is a positive bias, not zero-mean. SNR-gain and low-signal quantitative metrics computed near the floor are inflated, denoisers that assume Gaussian noise are biased, and FA is spuriously elevated in low-SNR / high-b voxels.
**Check:** Is the noise model stated (Rician / non-central-χ, effective coils)? Is bias correction or complex-domain processing used? Are floor-dominated voxels flagged?
**Quote:** the noise-model / bias-correction sentence; any SNR-improvement or low-signal parameter claim.
**Clean:** noise distribution named; Koay–Basser (or equivalent) correction, or complex-valued denoising that keeps noise Gaussian; floor-affected voxels acknowledged.
**Source:** Gudbjartsson & Patz 1995 (MRM 34:910); Koay & Basser 2006 (JMR 179:317); non-central-χ under parallel imaging — Constantinides et al. 1997 (MRM 38:852), Dietrich et al. 2008 (Magn Reson Imaging 26:754); FA inflation — Jones & Basser 2004 (MRM 52:979).

### 3. Circular or proxy ground truth in denoising evaluation
**Failure mode:** With no noise-free reference, evaluation uses a self-derived proxy — the average of repeated acquisitions, or a target built from the same noisy data — as if it were truth. A method whose objective *is* that conditional mean (any Noise2Noise/self-supervised or averaging-based method) is then scored against its own target: circular, and it rewards regression-to-the-mean smoothing.
**Check:** What is the "ground truth," and is it independent of the method's training target *and* of the test noise? Are independent noise realizations kept for target vs evaluation, or a physical/high-SNR reference used?
**Quote:** the sentence defining the reference and how it was obtained.
**Clean:** reference independent of the estimator (held-out repetitions for target vs test, phantom, or true high-SNR acquisition); circularity acknowledged; a task/repeatability endpoint added.
**Source:** Extends core #3. Noise2Noise — Lehtinen et al. 2018 (ICML); Noise2Self — Batson & Royer 2019 (ICML).

### 4. Deep reconstruction/denoiser hallucination and instability
**Failure mode:** Learned reconstruction/denoising can erase true fine structure (small lesions) or fabricate plausible-but-false structure, and can be unstable to tiny perturbations. A clean-looking, high-SSIM output does not detect this — only independent evidence does.
**Check:** Is there INDEPENDENT validation beyond self-consistency — radiologist reads for added/removed features, lesion/pathology detection, a fully-sampled same-subject reference, worst-case/perturbation stability? Is the method GAN/perceptual-loss trained (hallucination-prone)?
**Quote:** the validation sentence; any "diagnostically equivalent" / "no loss of detail" claim and what supports it.
**Clean:** expert reads scoring fabricated/missed structure; pathology-detection endpoint; stability reported; not sold on SSIM alone.
**Source:** Antun et al. 2020 (PNAS 117:30088); Muckley et al. 2021 (IEEE TMI 40:2306); GAN feature hallucination — Cohen et al. 2018 (MICCAI).

### 5. PSNR/SSIM as the sole quality metric (rewards smoothing)
**Failure mode:** PSNR/SSIM track blur removal but reward oversmoothing and can misrank a method that erases texture/structure above one that preserves it; they miss hallucinations and diagnostic content. The fastMRI challenge found SSIM-optimal reconstructions were not the ones radiologists preferred.
**Check:** Are texture/perceptual/task metrics or expert reads reported alongside PSNR/SSIM? Does the winner win on those, or only on SSIM? Is SSIM computed on magnitude with stated dynamic range/mask?
**Quote:** the metric list and the ranking claim.
**Clean:** PSNR/SSIM plus a reader- or task-based endpoint; ranking robust across metrics; metric limitations stated.
**Source:** Extends core #12. Muckley et al. 2021 (IEEE TMI 40:2306); Mason et al. 2020 (IEEE TMI 39:1064).

### 6. No downstream-task endpoint ("prettier, not more useful")
**Failure mode:** Gains are shown only as image-quality numbers, never as a downstream benefit — diagnostic interchangeability, lesion detection, segmentation, or quantitative-map repeatability. "Looks better" is not "diagnoses/measures better."
**Check:** Is there a task endpoint that could change a decision (reader interchangeability, detection/segmentation performance, test–retest of derived parameters), and does the denoiser/recon actually help it rather than only PSNR?
**Quote:** the clinical/quantitative-utility claim and the evidence offered for it.
**Clean:** at least one downstream endpoint defined in advance; utility demonstrated on it, not inferred from image metrics.
**Source:** Recht et al. 2020 (AJR 215:1421, interchangeability study); Muckley et al. 2021 (IEEE TMI 40:2306).

### 7. Denoising/reconstruction biases the derived quantitative parameter
**Failure mode:** The processing alters the quantity being measured: spatial smoothing / low-rank truncation blurs boundaries and partial-volume-contaminates ROIs, variance is bought with bias, and post-denoising residuals are no longer independent/Rician so parameter fits and their uncertainties are wrong. T1/T2, FA/MD/kurtosis can shift after denoising even when images "look" better.
**Check:** Are quantitative maps compared pre/post processing against an unprocessed or high-SNR reference (bias, not just variance)? Is the estimation noise model still valid after denoising? Are rank/patch settings reported?
**Quote:** the pipeline-order sentence; any claim that denoising "improves" a quantitative metric without a bias check.
**Clean:** bias assessed against a reference (phantom / high-SNR); estimator noise model updated post-denoising; smoothing-induced partial-volume acknowledged.
**Source:** Jones & Basser 2004 (MRM 52:979); MP-PCA rank selection/validity — Veraart et al. 2016 (NeuroImage 142:394).

### 8. "Data crimes": undersampling already-processed data / inverse crime
**Failure mode:** Learned reconstruction is trained/evaluated on data already coil-combined, denoised, or otherwise cleaned (e.g. public DICOM/NIfTI), or on retrospectively undersampled k-space generated with the same forward model used to reconstruct it (inverse crime). Both give over-optimistic, non-transferable results versus true prospectively-accelerated raw k-space.
**Check:** Is the source raw multi-coil k-space, un-preprocessed? Does the forward/undersampling model differ from (and match the physics of) a real acquisition? Is retrospective vs prospective acceleration stated?
**Quote:** the data-source and undersampling-simulation sentences.
**Clean:** raw k-space; realistic forward model or prospective validation; preprocessing history of public data disclosed.
**Source:** Shimron et al. 2022 (PNAS 119:e2117203119, "implicit data crimes"); inverse crime — Kaipio & Somersalo 2007 (J Comput Appl Math 198:493).

### 9. Leakage and narrow-distribution evaluation in learned reconstruction
**Failure mode:** Training and evaluation share subjects, scanner, contrast, sampling pattern, or vendor, so the network is tested in-distribution only; performance collapses on new anatomy/pathology, sampling masks, or sites. Same-subject / same-acquisition splits inflate results.
**Check:** Are train/test subject-, scanner-, and acquisition-disjoint? Is generalization tested across sampling patterns, sites, and — crucially — pathology unseen in training?
**Quote:** the split description and the acquisition/site composition of train vs test.
**Clean:** subject- and scanner-disjoint evaluation; explicit out-of-distribution (mask/site/pathology) tests reported.
**Source:** Extends core #1, #2. Knoll et al. 2019 (MRM 81:116); Darestani et al. 2021 (ICML); Shimron et al. 2022 (PNAS 119:e2117203119).

### 10. Unmodeled B0/B1 inhomogeneity and model assumptions in parameter mapping
**Failure mode:** Quantitative fits assume a signal model whose nuisances are ignored: B1+ transmit error biases VFA/DESPOT T1, imperfect spoiling and B0 offsets bias T2*/T2, MT/exchange and single-compartment assumptions bias multi-compartment tissue. The "quantitative" map is then a systematically biased field, not a tissue property.
**Check:** Is B1+ (and B0 where relevant) measured/corrected? Are model assumptions (spoiling, single-compartment, mono-exponential) stated and justified, with a correction or sensitivity analysis?
**Quote:** the signal-model and B1/B0-correction sentences.
**Clean:** B1+ mapping/correction reported; model assumptions and their bias discussed; sensitivity to them shown.
**Source:** Stikov et al. 2015 (MRM 73:514, T1 accuracy); Weiskopf et al. 2013 (Front Neurosci 7:95, multi-parameter mapping with B1 correction).

### 11. Repeatability ≠ accuracy; vendor/sequence dependence; no phantom anchor
**Failure mode:** A qMRI method is called "accurate" from low variance / high test–retest, or its values are compared across sites/vendors/sequences as if absolute. Relaxometry values are strongly sequence-, vendor-, and field-dependent, and a repeatable bias is still a bias; without a calibrated phantom there is no accuracy claim.
**Check:** Is accuracy validated against a calibrated reference (NIST/ISMRM system phantom, gold-standard sequence), *separately* from repeatability? Are vendor/sequence/field dependence acknowledged when pooling or comparing to literature values?
**Quote:** the validation sentence and any absolute-value or cross-site comparison.
**Clean:** phantom/gold-standard accuracy reported distinct from test–retest; sequence/vendor dependence stated; literature-value comparisons caveated.
**Source:** Keenan et al. 2018 (MRM 79:48, system phantom); Stikov et al. 2015 (MRM 73:514); Bojórquez et al. 2017 (Magn Reson Imaging 35:69, relaxation-time variability).

### 12. Preprocessing order: Gibbs ringing before parameter estimation
**Failure mode:** Gibbs/truncation ringing and other artifacts (motion/eddy, drift) corrupt derived parameters — ringing especially biases diffusion kurtosis and produces spurious negative/black-voxel estimates — yet unringing/eddy correction is omitted or applied in the wrong order relative to denoising (MP-PCA must precede any step that alters noise statistics).
**Check:** Is Gibbs unringing performed, and before parameter fitting? Is the pipeline order stated (denoise → unring → eddy/motion → fit) and consistent with each method's assumptions? Are negative/implausible parameter voxels acknowledged?
**Quote:** the preprocessing-pipeline sentence(s) and their order.
**Clean:** unringing and eddy/motion correction reported in a justified order; MP-PCA denoising on raw data before unringing; implausible-voxel handling stated.
**Source:** Kellner et al. 2016 (MRM 76:1574, subvoxel-shift unringing); pipeline/order guidance — Veraart et al. 2016 (NeuroImage 142:394).
