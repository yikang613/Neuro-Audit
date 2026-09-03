# Brain-network / connectomics rigor pitfalls

Failure modes specific to graph-theoretic and network analysis of functional and structural connectomes — node definition, edge thresholding, null models, and how upstream fMRI/dMRI QC propagates into graph metrics. Extends the core catalog; use alongside `fmri.md` and `dmri.md`.

---

### 1. Node definition / parcellation scale changes the topology
**Failure mode:** Graph metrics (degree, efficiency, clustering, small-worldness) are reported as biological findings, but they depend strongly on the parcellation and the number of nodes. The same subject yields different topology at 90 vs 250 vs 1000 nodes, and random vs anatomical vs functional parcellations disagree. A single atlas is picked without justification or a resolution check.
**Check:** Is the choice of atlas and node count justified? Is any result shown to survive an alternative parcellation or a range of node scales? Are between-group comparisons run at matched node count and definition?
**Quote:** the sentence naming the atlas/node count and any topological-property claim, plus any (absent) robustness-to-parcellation statement.
**Clean:** parcellation choice justified; key result replicated across ≥2 atlases or a node-scale sweep; node count matched across groups.
**Source:** Zalesky et al. 2010 ("Whole-brain anatomical networks: does the choice of nodes matter?", NeuroImage); Arslan et al. 2018 (NeuroImage); de Reus & van den Heuvel 2013 (NeuroImage). Extends core #8 (which covers cross-cohort mismatch; this is choice/scale driving the result within one study).

### 2. Arbitrary edge threshold / binarization, reported at a single value
**Failure mode:** A weighted connectome is thresholded and/or binarized at one arbitrary cutoff (e.g. "edges with r>0.3", "top 10% density"), and graph metrics are reported at that single threshold. Metric values — and group differences — are unstable across the threshold range, so a single-threshold result may not exist a few percent away.
**Check:** Is the threshold justified? Are metrics reported across a **range** of thresholds (or via threshold-integrated / AUC, or weighted networks with no threshold)? Is binarization discarding weight information the claim relies on?
**Quote:** the thresholding/binarization sentence and the single threshold reported with the headline metric.
**Clean:** metrics swept over a threshold range or integrated (AUC); or fully weighted analysis; stability of the effect across thresholds shown.
**Source:** van Wijk, Stam & Daffertshofer 2010 (PLoS ONE); Garrison et al. 2015 ("The (in)stability of functional brain network measures across thresholds", NeuroImage).

### 3. Connection-density / overall-strength confound read as topology
**Failure mode:** Groups differ in **overall** connectivity (mean edge weight or number of surviving edges), and this global difference re-appears as an apparent *topological* difference, because most graph metrics are functions of density. Proportional (density-matched) thresholding, meant to fix this, itself introduces spurious differences when group connectivity differs — it forces low-strength edges into the patient graph.
**Check:** Is overall connectivity strength / density compared between groups first? Are topological findings shown to hold **after** matching or covarying for density? If proportional thresholding is used, is its known artifact acknowledged and checked?
**Quote:** any between-group topology claim, the thresholding scheme, and any (absent) density-matched / mean-strength comparison statement.
**Clean:** mean strength/density reported and compared per group; topology tested at matched density and/or with density as covariate; both absolute and proportional thresholding examined for consistency.
**Source:** van den Heuvel et al. 2017 ("Proportional thresholding … issues and recommendations", NeuroImage); van Wijk, Stam & Daffertshofer 2010 (PLoS ONE).

### 4. Graph-metric definition is ambiguous / library-dependent
**Failure mode:** Weighted metrics (clustering coefficient, small-worldness, efficiency, participation) have several non-equivalent definitions (Onnela vs Barrat vs Zhang clustering, etc.), and different toolboxes compute them differently or normalize edge weights differently. The paper names a metric ("weighted clustering") without the exact definition or software+version, so the number is not reproducible and cross-study comparisons are invalid.
**Check:** Is the exact metric definition, weight normalization, and software+version stated? Are weights scaled to [0,1] where the metric requires it? Would another common definition change the result?
**Quote:** the metric-definition/methods sentence and any software citation (or absence).
**Clean:** metric variant named with citation, weight-normalization stated, toolbox+version reported; definition consistent across all compared conditions.
**Source:** Rubinov & Sporns 2010 ("Complex network measures of brain connectivity: uses and interpretations", NeuroImage).
<!-- source-id: rubinov-sporns-2010-network-measures -->

### 5. Mass-edge testing without network-appropriate multiple-comparison control
**Failure mode:** Every edge (thousands) is tested for a group difference or correlation at "p<0.05" with no correction, or with generic voxelwise FDR that ignores the network structure and has low power for distributed effects. Surviving edges are then narrated as a "subnetwork."
**Check:** Is a connectome-appropriate correction used — Network-Based Statistic (NBS), spatial-pairwise clustering, or permutation-based FWE — with the number of edges tested stated and permutations reported? Is the "subnetwork" a statistically controlled component, not a hand-picked set of edges?
**Quote:** the edgewise-test/correction sentence, the number of edges, and the permutation count.
**Clean:** NBS or equivalent with a stated primary threshold, permutation null, and the component-level corrected p; edge count reported.
**Source:** Zalesky, Fornito & Bullmore 2010 ("Network-based statistic: identifying differences in brain networks", NeuroImage). Extends core #6.

### 6. Small-world / rich-club / modularity claimed without a proper null model
**Failure mode:** "Small-world," "rich-club," or "modular" organization is asserted from a raw metric value without comparison to an appropriate null ensemble. Small-worldness (σ) is inflated by any density/degree difference; rich-club and modularity coefficients must be normalized against **degree-preserving** random graphs (Maslov–Sneppen rewiring), and even then "small-world" is nearly universal and weakly diagnostic.
**Check:** Is each topological claim normalized against a matched null ensemble (degree- and, ideally, weight-preserving randomization, multiple realizations)? Is the null construction described? Is "small-world" over-interpreted given it holds for almost any sparse network?
**Quote:** the small-world/rich-club/modularity claim and the null-model sentence (or absence).
**Clean:** normalized coefficients against ≥100 degree-preserving nulls; null method named; small-world claims stated with appropriate caution.
**Source:** Hilgetag & Goulas 2016 ("Is the brain really a small-world network?", Brain Struct Funct); van den Heuvel & Sporns 2011 ("Rich-club organization of the human connectome", J Neurosci); Papo et al. 2016 ("Beware of the Small-World Neuroscientist!", Front Hum Neurosci).

### 7. FC estimator choice (Pearson vs partial) unmotivated
**Failure mode:** Functional edges are defined by full (Pearson) correlation, which mixes direct and indirect connections, or by partial correlation without regularization at short scan lengths (unstable inverse), and the choice is not justified. Direct-vs-indirect connectivity claims rest on an estimator that cannot support them.
**Check:** Is the FC estimator named and justified for the claim (direct connectivity → partial/regularized inverse covariance; overall coupling → full correlation)? For partial correlation, is regularization used given the timepoints-vs-nodes ratio? Is Fisher-z / stationarity handled?
**Quote:** the connectivity-estimation sentence and any "direct connection" wording.
**Clean:** estimator matched to the claim; partial correlation regularized (e.g. graphical lasso) when node count approaches timepoints; rationale stated. See `fmri.md` for upstream denoising.
**Source:** Smith et al. 2011 ("Network modelling methods for FMRI", NeuroImage).

### 8. Sliding-window "dynamic FC" fluctuations mistaken for real state switching
**Failure mode:** Sliding-window correlations are computed and their fluctuations interpreted as neural "dynamic connectivity states," but windowed correlations of even stationary noise fluctuate, and window length below ~1/f_min produces spurious variability. No null test distinguishes real non-stationarity from sampling variability.
**Check:** Is window length ≥ 1/(lowest retained frequency)? Is observed dynamic-FC variability tested against a stationary/phase-randomized null (or multivariate surrogate)? Are "states" from clustering validated beyond within-sample k-means?
**Quote:** the sliding-window parameters (length, step) and any "dynamic state" claim, plus the null-comparison sentence (or absence).
**Clean:** window length justified against the high-pass cutoff; dynamics tested against stationary surrogates; state findings replicated out-of-sample.
**Source:** Leonardi & Van De Ville 2015 ("On spurious and real fluctuations of dynamic functional connectivity during rest", NeuroImage); Hindriks et al. 2016 ("Can sliding-window correlations reveal dynamic functional connectivity in resting-state fMRI?", NeuroImage).

### 9. Hub definition is metric-sensitive and unvalidated
**Failure mode:** "Hubs" are declared from one centrality measure (usually degree/strength at one threshold), but degree, betweenness, eigenvector, closeness, and participation coefficient identify **different** nodes and often disagree; high-degree nodes can be an artifact of ROI size or parcellation. Disease "hub disruption" claims inherit all of this.
**Check:** Is the hub criterion defined and justified? Do multiple centrality measures agree, or is a consensus/composite used? Is degree confounded with ROI size or intra-module connectivity? Are hubs stable across thresholds/parcellations?
**Quote:** the hub-definition sentence and the hub list, plus any cross-measure agreement statement.
**Clean:** hubs from a stated criterion, corroborated across ≥2 centrality measures and thresholds; ROI-size confound addressed; connector vs provincial hubs distinguished via participation coefficient.
**Source:** Power et al. 2013 ("Evidence for hubs in human functional brain networks", Neuron); van den Heuvel & Sporns 2013 ("Network hubs in the human brain", Trends Cogn Sci).

### 10. Negative / signed weights dropped or mishandled
**Failure mode:** FC matrices contain negative correlations (amplified by global-signal regression), but graph metrics assuming non-negative weights are applied by taking absolute values, discarding negatives, or shifting all weights positive — each of which changes the topology and the interpretation. Whether/how anti-correlations were handled is unstated.
**Check:** Is the treatment of negative edges stated (absolute value vs removal vs signed/weight-conserving metrics)? Is it consistent with the preprocessing (was GSR applied, which manufactures negatives)? Do conclusions depend on the arbitrary sign choice?
**Quote:** the sentence describing negative-edge handling and the GSR decision (cross-check `fmri.md`).
**Clean:** negative-weight handling stated and justified; signed / weight-conserving metrics used where anti-correlations are meaningful; sensitivity to the choice reported.
**Source:** Rubinov & Sporns 2011 ("Weight-conserving characterization of complex functional brain networks", NeuroImage).

### 11. Upstream QC (motion, tractography false positives) propagates into graph metrics
**Failure mode:** Connectome-level results inherit un-QC'd fMRI/dMRI errors. Subject motion adds distance-dependent spurious FC (inflating short-range, deflating long-range edges) that differs by group; tractography generates large numbers of **false-positive** streamlines, and graph metrics are more damaged by false positives than false negatives. Group graph differences may be group motion/reconstruction differences.
**Check:** Is framewise displacement (fMRI) or motion/eddy + false-positive control (dMRI) compared **between groups** and controlled? For tractography, is specificity addressed (SIFT/COMMIT, anatomical constraints, consensus thresholding)? Is edge-count/density confounded with motion or streamline yield?
**Quote:** the motion-QC and tractography-QC sentences, and any between-group QC comparison (or absence).
**Clean:** group motion/reconstruction-quality compared and controlled; tractography filtered for false positives; connectome findings robust to QC covariates. Extends core #9; see `fmri.md` and `dmri.md`.
**Source:** Power et al. 2012 ("Spurious but systematic correlations … from subject motion", NeuroImage); Maier-Hein et al. 2017 (Nat Commun); Zalesky et al. 2016 ("Connectome sensitivity or specificity: which is more important?", NeuroImage).

### 12. Streamline count used as connection "strength"; distance/length bias
**Failure mode:** Structural edge weights are raw streamline counts treated as a quantitative measure of connection strength or "integrity," but streamline count is not a biophysical strength measure and is strongly biased by tract length, curvature, and seeding — long connections are systematically under-counted, distorting topology and hub location.
**Check:** Is the structural edge weight defined and its limitations acknowledged (streamline count ≠ strength)? Is a distance/length or SIFT-type correction applied? Are hub/rich-club claims checked against the known length bias?
**Quote:** the edge-weighting sentence and any "connection strength / white-matter integrity" wording.
**Clean:** edge weight defined with caveats; SIFT/COMMIT or explicit distance normalization applied; results robust to the length bias. See `dmri.md`.
**Source:** Jones, Knösche & Turner 2013 (NeuroImage, "the do's and don'ts of diffusion MRI"); Smith et al. 2013 (NeuroImage, SIFT); Roberts et al. 2016 (NeuroImage 124:379–393, "The contribution of geometry to the human connectome").
