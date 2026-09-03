# Machine-learning / predictive-modeling rigor pitfalls

Failure modes specific to supervised prediction on neuroimaging (classification, regression, brain-age, connectome-predictive modeling); this module overlaps the core catalog heavily, so each entry names the exact mechanism it **adds** to a core entry rather than repeating it.

---

### 1. Preprocessing fit outside the CV loop (scaling, feature selection, PCA)
**Failure mode:** Any data-dependent transform — z-scoring/normalization, univariate feature ranking, PCA/ICA dimensionality reduction, recursive feature elimination, ComBat, autoencoder pretraining — estimated on the *full* dataset (or once, before splitting) and then reused inside CV. The transform has already seen the test folds, so "test" performance is optimistic. Even *unsupervised* steps (PCA, scaling) leak because their parameters depend on the held-out samples.
**Check:** Is *every* fitted transform placed inside a pipeline that is `fit` on training folds only and `transform`-applied to the test fold? Is feature selection re-run per fold? Watch for "features were z-scored / reduced to k PCs / top-N ranked, then classified with k-fold CV" — order implies the transform preceded the split.
**Quote:** the preprocessing/feature-selection sentence and its position relative to the CV split; any single global "we reduced to N components" statement.
**Clean:** whole pipeline (scaler → selector → reducer → model) refit inside each training fold; nested CV; explicit "no test data entered any fitting step."
**Source:** Kriegeskorte et al. 2009 (Nat Neurosci); Poldrack, Huckins & Varoquaux 2020 (JAMA Psychiatry); Varoquaux et al. 2017 (NeuroImage). Extends core #1 and #3 (adds the unsupervised/preprocessing leakage mechanism, not just label-based selection).

### 2. Harmonization leakage and site-confounded targets
**Failure mode:** ComBat (or scaling/normalization) estimated on the whole sample before splitting — its empirical-Bayes location/scale parameters pool information across held-out subjects, so test data leaks even without labels. ComBat variants that *preserve* the biological covariate re-inject the outcome into every feature, and models cannot be evaluated on genuinely unseen sites (no estimated parameters exist for a new scanner). Orthogonally: if site is confounded with the label, "prediction" is site classification.
**Check:** Was harmonization fit on training folds only and applied forward to test/new sites? Is site cross-tabulated against the target? Is there any held-out-*site* evaluation, not just held-out-subject?
**Quote:** the harmonization sentence (what data it was fit on) and the site×label table (or its absence).
**Clean:** ComBat/scaler fit on train, applied to test; leave-one-site-out reported; label balanced across sites or site residualized within folds.
**Source:** Nygaard, Rødland & Hovig 2016 (Biostatistics, batch-correction-while-retaining-group-differences inflates confidence); Pomponio et al. 2020 (NeuroImage). Extends core #2.

### 3. Underpowered individual prediction / brain-wide association
**Failure mode:** Claiming a reproducible brain–behavior or brain–disease predictor from tens-to-low-hundreds of subjects. Univariate brain-wide associations have true effect sizes so small (|r|≈0.01–0.2) that estimates at n<1000 are dominated by sampling error; the largest in-sample effects are the most inflated and flip sign out of sample.
**Check:** Is n (total and per class) reported against the claimed effect size and feature count? Do the authors acknowledge the power ceiling? Is the "discovered" region/edge stable across subsamples or in an independent cohort?
**Quote:** n per group, the headline r/AUROC, and any claim of a specific reproducible region/edge.
**Clean:** thousands of subjects for brain-wide association, or explicit framing as exploratory/underpowered; out-of-sample replication of the effect, not just the accuracy.
**Source:** Marek et al. 2022 (Nature). Extends core #7.

### 4. Cross-validation instability at small n
**Failure mode:** Treating a single k-fold/LOO accuracy as a precise point estimate when n is small. At small n, CV error bars are large (tens of accuracy points), LOO is high-variance, nested CV is skipped, and mean±SD across folds understates uncertainty (folds share training data). Model-vs-model rankings then reflect CV noise.
**Check:** Is uncertainty quantified by repeated CV or a proper bootstrap/permutation interval, not fold-SD? Is n small enough (<~200) that the CV interval spans the claimed gap? Is tuning in an inner loop (nested CV)?
**Quote:** the CV scheme, n, and the "±" attached to the headline metric; any close model comparison.
**Clean:** repeated/nested CV; interval width acknowledged; no claim inside the CV noise band; large-sample validation preferred over LOO at small n.
**Source:** Varoquaux 2018 (NeuroImage, "Cross-validation failure: small sample sizes lead to large error bars"). Extends core #5.
<!-- source-id: varoquaux-2018-cross-validation -->

### 5. Missing permutation null / wrong chance level
**Failure mode:** Accuracy reported without a null model, or compared to a *theoretical* chance level (1/n_classes) that is wrong at small n and under imbalance. With small test sets the empirical chance distribution has heavy tails — 70% can be non-significant — and a majority classifier "beats" theoretical chance on imbalanced data.
**Check:** Is significance established by a permutation test that shuffles labels and re-runs the *entire* pipeline many times? Is the empirical (not theoretical) chance level used? Under imbalance, is the null on balanced accuracy / AUROC?
**Quote:** the significance sentence — permutation count and what was permuted — or the bare "above chance (50%)" claim.
**Clean:** ≥1000-permutation null over the full pipeline; empirical chance band; imbalance-aware null metric.
**Source:** Combrisson & Jerbi 2015 (J Neurosci Methods); Ojala & Garriga 2010 (JMLR, permutation tests for classifier performance). Extends core #4 and #5.

### 6. Confounds not removed — or "predicted out" incorrectly
**Failure mode:** Age, sex, motion, site, or head size drives the prediction and is either uncontrolled or "handled" by a method that fails in the multivariate setting. Regressing the confound out of features before CV leaks and can *remove* signal or *create* spurious signal; a model can still recover a confound from residuals; adjusting only features, not the target, leaves the leak. A confound that predicts the label as well as the imaging does means the imaging claim is unsupported.
**Check:** Is a confound-only baseline (age+sex+motion → label) reported and beaten beyond the CI? Is any confound regression fit inside training folds? Is a proper method used (conditional-permutation confound test) rather than naive residualization?
**Quote:** the confound-handling sentence, the confound-only baseline (or absence), and the group comparison of confounds.
**Clean:** confound-only baseline reported; within-fold adjustment; conditional-permutation confound test; imaging beats confounds beyond CI.
**Source:** Chyzhyk, Varoquaux, Milham & Thirion 2022 (Patterns); Dinga et al. 2020 (bioRxiv); Snoek, Miletić & Scholte 2019 (NeuroImage). Extends core #9 and #11.

### 7. No external / out-of-distribution validation
**Failure mode:** The predictor is only ever evaluated by internal CV on one cohort/scanner/protocol and then framed as a generalizable biomarker. Internal CV estimates in-distribution performance; it says nothing about a new site, scanner, or population, where neuroimaging models routinely collapse. "Validated by cross-validation" is not external validation.
**Check:** Is there a held-out *independent* dataset (different site/scanner/cohort)? Is the drop from internal to external performance reported? Are the model and threshold locked before external testing?
**Quote:** the validation-design sentence; any "biomarker / clinically useful / generalizable" claim and the cohort count behind it.
**Clean:** prospective or independent-cohort validation with a pre-registered locked model; internal→external gap reported; generalization claims scoped to tested distributions.
**Source:** Woo, Chang, Lindquist & Wager 2017 (Nat Neurosci, "Building better biomarkers"); Poldrack, Huckins & Varoquaux 2020 (JAMA Psychiatry). Relates to core #10.

### 8. Feature importance / saliency read as mechanism
**Failure mode:** Model weights, feature-importance rankings, or saliency/attention maps are interpreted as "the model discovered that region X drives the disease." Weight vectors of discriminative models reflect noise-suppression and correlated features, not sources — a large weight can fall on a region with zero univariate effect. Many saliency methods also fail basic sanity checks (they look the same for a trained and a randomized model).
**Check:** For linear models, are weights converted to the interpretable forward/activation pattern (Haufe transform) before anatomical claims? For deep nets, are saliency maps sanity-checked (model/label randomization) and stable across seeds? Is importance cross-validated?
**Quote:** the sentence mapping a weight/saliency map to a brain region and any mechanistic/biological claim drawn from it.
**Clean:** activation patterns not raw weights; saliency sanity-checked and stability-tested; importance framed as model-internal, mechanism deferred to independent evidence.
**Source:** Haufe et al. 2014 (NeuroImage, interpretation of linear-model weight vectors); Adebayo et al. 2018 (NeurIPS, sanity checks for saliency maps). Feeds core #10 from the ML side.

### 9. Best-of-many-models reporting and test-set peeking
**Failure mode:** Trying many architectures, feature sets, atlases, preprocessing choices, or seeds and reporting the best — without holding out the selection cost. Using the test set (even glimpsing it) to choose the model, threshold, or "final" configuration; re-running until CV looks good. Each turn of the crank overfits the evaluation set.
**Check:** How many model/pipeline variants were tried, and was the winner chosen on the test set or an inner loop? Is the selection procedure itself inside CV? Any "we also tried… and selected the best-performing"?
**Quote:** the model-selection sentence, the count of configurations tried, and where the choice was made relative to the test set.
**Clean:** selection nested inside CV or on a separate validation split; number of variants disclosed; a single locked model evaluated once on a truly held-out set; pre-registration where possible.
**Source:** Hosseini et al. 2020 (Neurosci Biobehav Rev, "I tried a bunch of things: the dangers of unexpected overfitting"); Poldrack, Huckins & Varoquaux 2020 (JAMA Psychiatry). Extends core #5 and #12.

### 10. Analytic flexibility across the pipeline (vibration of results)
**Failure mode:** The result depends on defensible-but-arbitrary pipeline choices (parcellation, connectivity metric, edge threshold, smoothing, GSR, confound set, classifier), and only one path is reported. Different analysts analyzing the *same* data reach materially different conclusions; a single reported pipeline hides this variance.
**Check:** Is the headline shown stable across reasonable pipeline alternatives (multiverse/specification-curve or key sensitivity analyses)? Or is a single pipeline presented as if canonical?
**Quote:** the pipeline-choice sentences (atlas, metric, threshold, denoising) and any sensitivity/robustness analysis (or absence).
**Clean:** multiverse/specification-curve or targeted robustness checks; pre-specified pipeline; result survives plausible alternatives.
**Source:** Botvinik-Nezer et al. 2020 (Nature, 70 teams / one dataset); Carp 2012 (Front Neurosci 6:149, "On the plurality of (methodological) worlds"). Distinct from core #6's statistical multiplicity — this is pipeline-level flexibility.

### 11. Brain-age gap not bias-corrected (regression to the mean)
**Failure mode:** Brain-age models regress predictions toward the sample mean, so predicted age overestimates the young and underestimates the old. The brain-age gap (predicted − chronological) is therefore *negatively correlated with chronological age* by construction. Uncorrected, group differences in the gap can be pure age-distribution artifacts, and "the gap predicts outcome X" can be re-expressing chronological age. Applying the correction using *test* subjects' true ages also leaks.
**Check:** Is the age-dependence of the gap corrected (regressing chronological age out of predictions), estimated on training data only and applied forward? Is residual gap–age correlation reported (should be ≈0)? Are group comparisons age-matched or age-adjusted?
**Quote:** the brain-age-gap definition, the bias-correction sentence (what data estimated it), and any gap-vs-outcome claim.
**Clean:** documented bias correction fit on train and applied to test; near-zero residual gap–age correlation; associations survive chronological-age adjustment.
**Source:** Smith et al. 2019 (NeuroImage, estimation of brain-age delta); Beheshti et al. 2019 (NeuroImage: Clinical); de Lange & Cole 2020 (NeuroImage: Clinical).

### 12. Benchmark overfitting and dataset decay
**Failure mode:** A method is tuned and reported on the *same* public benchmark (ADNI, ABIDE, one fixed split) that the whole field iterates on; accumulated community tuning leaks the test set at the field level, and reported gains reflect leaderboard-chasing, not generalization. Metric mis-choice (accuracy on imbalanced data, no clinically meaningful operating point) compounds it.
**Check:** Is the same fixed public split reused for both development and reporting? Is the gain larger than the benchmark's known CV noise? Is at least one *fresh* or private dataset used for the headline? Is the metric appropriate to prevalence and use-case?
**Quote:** the dataset/split sentence, the size of the claimed improvement vs prior work, and the metric.
**Clean:** a held-out or newly collected dataset for the final claim; improvement shown to exceed benchmark noise; prevalence-appropriate, decision-relevant metrics.
**Source:** Varoquaux & Cheplygina 2022 (npj Digital Medicine, methodological failures in medical-imaging ML). Field-level benchmark-decay leakage, beyond a single paper's split.
