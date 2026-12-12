# Scientific creativity metrics measure variation, selection and retention

*Draft results for the planned review "Variation, Selection, and Retention: Unifying the Metrics of Scientific
Creativity". December 2026.*

## What this is

The science of science has many metrics of creativity and impact: novelty, disruption, Foundation and
Generalization shares, prescience, citations. They were built separately, and nobody knows whether they measure
one thing, several things, or the same thing several times. The review we are planning proposes a single
taxonomy that consolidates them. This draft is the empirical test behind it.

**The answer: ten widely used metrics reduce to four dimensions, and the four match the stages of blind variation
and selective retention** (Campbell 1960; Simonton 1999):

- **Variation**: how unusual a paper's combination of ideas is when it appears.
- **Selection**: whether the field later moves toward those ideas.
- **Consolidation**: whether a community forms around the paper and builds on it.
- **Dispersal**: whether the paper is used by people who do not cite the work it built on.

Consolidation and dispersal are two forms of retention. The rest of this draft shows what the taxonomy reveals
that the separate metrics do not: citations see retention and some selection but almost none of variation;
disruption marks papers that reach new audiences, not papers that replace their predecessors; the rare papers
high on all four dimensions start new lines of work; and peer review rewards consolidation but not variation or
selection.

## Ten metrics, four dimensions

We scored 121,823 papers published 1990–2019 that develop or apply artificial intelligence. A third are outside
computer science, in fields from engineering and physics to medicine and neuroscience. For each paper we computed
ten metrics from three independent sources (Table 1): its own content (its ideas, extracted by a language model
and grouped into concepts), its citations, and what later papers did with its ideas. Each metric was ranked
within the paper's publication year, so a score of 0.9 means the paper is ahead of 90% of papers from its year.
A factor analysis of the ten ranks keeps four dimensions, which together account for 67% of the variation among
the metrics (Fig. 1).

*Table 1. The ten metrics and the dimension each one defines.*

| Metric | What it measures | Source | Introduced by | Dimension |
|---|---|---|---|---|
| New concept pairs | Share of the paper's concept pairs that no earlier paper contains | content at publication | Uzzi et al. 2013; Wang, Veugelers & Stephan 2017; Shi & Evans 2023 | Variation |
| Semantic spread (DSI) | How far apart in meaning the paper's ideas are | content at publication | Johnson et al. 2023 | Variation |
| New pairs later adopted | Share of the paper's new pairs used by at least 3 papers in the next 5 years | content after publication | this work | Selection |
| Prescience | Whether the paper's new pairs are later used more than their concepts' growth predicts | content after publication | Lockhart, Sourati, Shi & Evans 2026 | Selection |
| Emergence | Growth in the share of the paper's concepts over the next 5 years | content after publication | this work | Selection |
| Disruption (CD index) | Whether citers cite the paper instead of its references | citations | Funk & Owen-Smith 2017; Wu, Wang & Evans 2019 | Dispersal |
| Generalization share | Share of citers with no link to the paper's references or other citers | citations | Fang & Evans 2025 | Dispersal |
| Reference count | Length of the reference list (loads negatively) | citations | standard control | Dispersal |
| Foundation share | Share of citers more linked to the paper's other citers than to its references | citations | Fang & Evans 2025 | Consolidation |
| Citations | Citations within 5 years | citations | Garfield 1955 | Consolidation |

![Loadings of the ten metrics on four dimensions](../../../data/shaky_foundations/figures/taxonomy_figures_v5_loadings.png)

*Figure 1.* **Ten creativity metrics fall into four dimensions.** Each cell is the correlation between a metric
(row) and a dimension (column); bold, at least 0.4 in size. Bottom row, the share of variation each dimension
accounts for. n = 121,823 papers, 1990–2019.

Each metric loads mainly on one dimension, and the dimensions follow what a metric observes and when. Content
at publication measures variation; content afterwards measures selection; citations measure the two kinds of
retention. Variation and selection are close to independent (correlation −0.08), and so are the two kinds of
retention (0.05): a paper can be both consolidated and dispersed, as word2vec is. The same four dimensions appear
in every decade, in every field, and under 30 alternative choices of method, measures and sample.

## Citations see retention, not variation

Citations correlate 0.83 with consolidation, which they help define, 0.30 with selection and 0.05 with
variation. The field's main instrument therefore sees whether a community formed and partly whether the field
moved toward a paper's ideas, but almost nothing of how unusual the paper was.

Landmark papers show this directly (Fig. 2). We take as landmarks the most-cited 0.01% of papers in each year;
66 of them are in the sample. Of the 42 from 2012–2019, 83% are in the top quarter of selection and all but one
in the top third of consolidation. Yet nearly half (20) are in the bottom third of variation, among them Adam,
VGG, GloVe, Faster R-CNN, VAE, GCN, ResNet and DenseNet. Their consequence came from being taken up, not from an
unusual combination of ideas.

![Selection against variation, with landmark papers](../../../data/shaky_foundations/figures/taxonomy_figures_v5_selection_vs_variation.png)

*Figure 2.* **Landmark papers were selected, but many were not novel.** Every paper's selection score against its
variation score (grey density; the two are uncorrelated), with landmark papers (the most-cited 0.01% of each
year) marked and the best known labelled; hollow markers, landmarks published before 2010.

## Deep learning tied citations to selection and turned selection against novelty

Because each paper is ranked within its year, we can fit the taxonomy separately in six periods and watch how
the dimensions relate (Fig. 3). Three relations changed after 2013:

- **Citations came to track selection.** The correlation held at 0.18–0.21 from 2000 to 2012 and rose to 0.38
  in 2016–19.
- **Selection turned against novelty.** Selection and variation were unrelated until 2015 and correlated at
  −0.12 in 2016–19.
- **Novel and dispersed papers stopped attracting citations.** Variation's correlation with citations fell from
  about 0.10 to −0.03, and dispersal's from 0.00 in the 1990s to −0.21.

These changes are concentrated in computer science. In biochemistry, medicine and neuroscience, citations say
almost nothing about selection (correlation −0.12 to 0.06, against 0.36 in computer science), and only in
physics (0.22) and mathematics (0.12) are novel papers more cited.

![Relations among the dimensions over time](../../../data/shaky_foundations/figures/factor_relations_v1_time.png)

*Figure 3.* **After 2013, citations came to track selection, and selection turned against novelty.** **a**,
Correlation between each pair of dimensions, fitted within each period (Sel., selection; Var., variation; Disp.,
dispersal; Cons., consolidation). **b**, Correlation of each dimension with five-year citations. Bands, 95%
confidence intervals.

## Disruption marks new audiences, not replacement

Disruption is often read as a measure of papers that overturn what came before. In the taxonomy it belongs to
dispersal, and dispersal does not mean replacement. The work that high-dispersal papers cite usually kept
growing: among 44 highly cited papers, a typical reference of a high-dispersal paper ended up with 3.7
times as many later citers as expected, against 1.9 times for the others. Adam is cited by people training
networks, not by people studying optimisers. Across all papers that cite the same earlier work, the higher a
paper's dispersal, the less its audience overlaps with that work's audience (Fig. 4). What disperses is the
audience: the people who use the paper come from elsewhere.

![Audience overlap by decile of each dimension](../../../data/shaky_foundations/figures/eclipse_audience_v1_deciles.png)

*Figure 4.* **High-dispersal papers reach a different audience from the work they cite.** For papers citing the
same earlier work, how closely the paper's later citers match that work's earlier citers in topic, by tenth of
each dimension, relative to the average for that earlier work. The match falls with dispersal and variation and
rises with consolidation. Shading, 95% confidence intervals.

True replacement, where one paper takes over the audience of a work it cites, can be measured directly, and it
is rare: 4,239 established works lost a typical 63% of their citers within five years of one citing paper,
against an expected 30%. Such replacements have become more frequent, from 2–4 per 1,000 established works a
year in 2000–03 to 17 in 2019. The papers that replace are not the novel ones: compared with papers of the same
year and citations, they sit 9 percentile points lower on selection and 7 lower on variation. They are strong
successors that bring a new approach to an existing community in the form it adopts, such as DeepLab for image
segmentation or ELMo for word representations.

## Papers high on all four dimensions start new lines of work

If the four dimensions are stages of one process, the papers that pass through all of them are its clearest
successes. They are rare: 1,136 papers (0.9%) are in the top third on all four, fewer than the 1,445 expected if
the dimensions were independent. The most cited of them opened a problem or supplied a tool rather than improved
a method: adversarial examples, catastrophic forgetting, federated learning, conditional and Wasserstein GANs,
word2vec, attention for translation, TensorFlow, and AI carried into other sciences, such as CheXNet for chest
X-rays.

Compared with papers of the same year and citations, they look like the start of something new (Fig. 5). Their
teams more often include an author new to the corpus, their content more often carries a mechanism to a distant
problem, their citers span more topics, and their citations start slowly and keep coming. They rarely replace
earlier work: they gain an audience of their own.

![Profile of papers high on all four dimensions](../../../data/shaky_foundations/figures/field_starters_v1_profile.png)

*Figure 5.* **Papers high on every dimension look like the start of new lines of work.** Difference between the
1,136 papers in the top third on all four dimensions and papers of the same year and citation level, in standard
deviations of each property. None of these properties is used to build the dimensions. Lines, 95% confidence
intervals.

## Peer review rewards consolidation but not variation or selection

The taxonomy also tests evaluators. We linked 8,319 of the 10,297 rated submissions to ICLR 2017–2022, accepted
and rejected, to our papers, dated each at its first public appearance, and asked which dimensions predict the
reviewers' scores and decisions (Fig. 6).

- **Reviewers are neutral to variation.** From the least to the most novel papers, ratings change by −0.05
  standard deviations (±0.08). In 2022 reviewers also scored each paper's novelty directly, and those scores are
  unrelated to our variation measure (correlation 0.01, 1,774 papers): what reviewers call novel is not what is
  combinatorially new.
- **Reviewers do not anticipate selection.** The ideas the field later adopted were not rated higher (+0.02
  standard deviations, ±0.15).
- **Reviewers foresee consolidation.** Papers that later gathered a community were rated much higher, and the
  relation holds within accepted and within rejected papers, so it is not only the effect of acceptance.

Review thus rewards the dimension that citations also see and misses the two that citations miss.

![Peer review and the four dimensions](../../../data/peer_review/figures/review_redated_v1_main.png)

*Figure 6.* **ICLR reviewers reward consolidation and miss variation and selection.** **a**, Change in mean review
rating, in standard deviations, from the bottom to the top of each dimension (2,917 submissions to ICLR
2017–2020); filled, all four dimensions together; open, without consolidation, which is measured after the
decision and partly caused by it. **b**, The same for acceptance. **c**, Reviewers' own novelty scores by tenth of
variation (ICLR 2022). Lines and bands, 95% confidence intervals.

## What this means for the review

The taxonomy replaces a list of metrics with a process, and the process shows where measurement is blind. Sorting
the metrics by what they observe and when leaves one cell empty:

| | At publication | After publication |
|---|---|---|
| **Content** | Variation | Selection |
| **Citations** | *(empty)* | Consolidation and dispersal |

Citation metrics, the field's main instruments, fill only the bottom-right cell; citation-based novelty at
publication, such as atypical combinations of cited journals, would fill the empty one, and whether it joins
variation is a direct test of the taxonomy. For AI systems that generate research ideas, the result is that
novelty is cheap and mostly not selected, and that neither citations nor reviewers see it: ideas should be judged
by how likely the field is to select them, which these measures make it possible to test.

The main limitations: selection is measured by uptake over five years, so it describes papers after the fact and
understates slow uptake; the corpus is AI papers (including AI applied in other sciences), and citations are
counted inside it; and the two retention dimensions rest on two or three metrics each.

## Methods in brief

**Data.** A corpus of 2.23 million AI papers matched to OpenAlex, with an in-corpus citation graph and about 15
language-model-extracted ideas per paper, grouped into 20,000 concepts fixed on papers up to 2014. The analysis
uses the 121,823 papers from 1990–2019 with all ten metrics defined; the binding constraint is the Fang & Evans
indices, which need at least five citations in five years.

**Dimensions.** Each metric is ranked within publication year; the ten ranks are factor-analysed (four factors by
parallel analysis, varimax rotation) and each paper gets a score on each dimension, again ranked within year.
Correlations between dimensions use an oblique rotation fitted within each period or field. Disruption omits
papers that cite only the references, because the standard index tracks citation volume in this corpus.

**Robustness.** The structure holds in each decade fitted alone, in nine fields and seven computer-science
subfields, and across other rotations, numbers of factors, swapped metrics and bootstrap resamples.

**Peer review.** ICLR submissions, reviews and decisions come from the ICLR Database (Zhang et al. 2022). Each
paper's metrics are recomputed at its first public appearance and compared with papers of the same year.
Ratings and acceptance are regressed on the dimensions with year, topic, team size and author seniority as
controls.

## References

- Campbell, D. T. (1960). Blind variation and selective retention in creative thought as in other knowledge
  processes. *Psychological Review* 67, 380–400.
- Fang, H. & Evans, J. (2025). Generalization and the rise of system-level creativity in science.
  arXiv:2510.03240.
- Funk, R. J. & Owen-Smith, J. (2017). A dynamic network measure of technological change. *Management Science*
  63, 791–817.
- Garfield, E. (1955). Citation indexes for science. *Science* 122, 108–111.
- Johnson, D. R. et al. (2023). Divergent semantic integration (DSI): Extracting creativity from narratives with
  distributional semantic modeling. *Behavior Research Methods* 55(7).
- Lockhart, J. W., Sourati, J., Shi, F. & Evans, J. (2026). China leads scientific trends; the West launches
  new ones. arXiv:2603.01117.
- Shi, F. & Evans, J. (2023). Surprising combinations of research contents and contexts are related to impact
  and emerge with scientific outsiders from distant disciplines. *Nature Communications* 14.
- Simonton, D. K. (1999). Creativity as blind variation and selective retention: Is the creative process
  Darwinian? *Psychological Inquiry* 10, 309–328.
- Uzzi, B., Mukherjee, S., Stringer, M. & Jones, B. (2013). Atypical combinations and scientific impact.
  *Science* 342, 468–472.
- Wang, J., Veugelers, R. & Stephan, P. (2017). Bias against novelty in science: A cautionary tale for users of
  bibliometric indicators. *Research Policy* 46(8), 1416–1436.
- Wu, L., Wang, D. & Evans, J. A. (2019). Large teams develop and small teams disrupt science and technology.
  *Nature* 566, 378–382.
- Zhang, J., Zhang, H., Deng, Z. & Roth, D. (2022). Investigating fairness disparities in peer review: A language
  model enhanced approach. arXiv:2211.06398.
