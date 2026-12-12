# Scientific creativity metrics measure variation, selection and retention

![The most-cited papers in the four dimensions](../../../data/shaky_foundations/figures/landmarks_3d_v3_landmarks_3d.png)
<!-- embed: ../../../data/shaky_foundations/figures/landmarks_3d_v3_landmarks_3d_embed.html -->

*Figure 1.* **The field's most-cited papers in the four dimensions of creativity.** Each landmark paper (the
most-cited 0.01% of AI papers in its year, 1990–2019; the best known labelled) is placed by its percentile on
variation (how unusual its combination of ideas is), selection (whether the field later moved toward those
ideas) and dispersal (whether it is used apart from the work it built on), and coloured by consolidation
(whether a community formed around it; red below the median, white at it, blue above). Every landmark is
above the median on consolidation, so all are blue. Each stem runs from the paper's height down
to the selection–variation floor. Landmarks are high on selection and consolidation but spread across
variation: many were selected without being novel. Dispersal then separates tools and representations used far
from their origins (Adam, GloVe, VAE) from architectures used together with their predecessors (ResNet, Faster
R-CNN). Grey points are the other 1,153 papers in the top 1% of citations for their year. In the HTML version
the figure is interactive; hovering over a point shows its title and scores.

## Abstract

The science of science measures creativity and impact with many indicators (novelty, disruption, citations,
prescience), but it is unclear whether they measure one thing, several things, or the same thing several times.
Here we compute ten widely used indicators for 121,823 papers published 1990–2019 that develop or apply
artificial intelligence, a third of them outside computer science, in fields from engineering and physics to
medicine and neuroscience. The indicators come from three independent sources: a paper's own content, its citation structure, and what later papers did with its ideas. We show that
they reduce to four dimensions that correspond to the stages of blind variation and selective retention
(Campbell 1960; Simonton 1999). **Variation** is how unusual a paper's combination of concepts is; **selection**
is whether the field later moves toward it; and retention takes two forms, **consolidation** (a community forms
around the paper) and **dispersal** (the paper is used apart from its sources). Variation and selection are
nearly independent, and citation measures see mainly retention: they carry almost no information about
variation. Nearly half of the most-cited 0.01% of papers from 2012–2019, including Adam, ResNet and GloVe, were
selected without being novel. From 2013, citations came to track selection, by 2016–19 nearly twice as strongly as in 2000–12, and in those years the field
selected against novelty. The four factors recur in every field, but their couplings differ: in the life
sciences, citations say almost nothing about selection, and only in physics and mathematics is novelty rewarded
with citations. Dispersal marks papers whose audience leaves their sources' community, not papers
that replace their sources. True eclipses, in which one paper takes over the audience of the work it cites, are
rare (4,239 references), have become more frequent, and are made by strong successors within a community rather
than by novel originators. The rare papers high on all four dimensions open new lines of work: they come
from newer teams, carry mechanisms to far problems and gain audiences of their own. Creativity metrics therefore measure distinct stages of a selection process, and
citation-based metrics miss the first two.

## Introduction

Studies of scientific creativity rely on a growing set of indicators. Atypical combinations of prior work
(Uzzi et al. 2013) and first-time combinations (Wang, Veugelers & Stephan 2017) measure novelty at publication.
The disruption index (Funk & Owen-Smith 2017; Wu, Wang & Evans 2019) and the Foundation and Generalization shares
(Fang & Evans 2025) measure how later work uses a paper, and prescience (Lockhart et al. 2026) measures whether a
paper's new combinations later catch on. Each is read as a measure of creativity or impact, yet they correlate
only modestly, and it is unclear what space they span together, or which part of the creative process each one
sees.

Cognitive science offers a process account. In Campbell's (1960) and Simonton's (1999) theory of blind variation
and selective retention, many variants are generated without foresight, few are selected, and the selected ones
are retained and built upon. If science-of-science indicators measure stages of this process, they should
separate by stage, and the separation should follow what each indicator observes: a paper's content or its
citations, at publication or afterwards.

Here we compute ten indicators for 121,823 papers that develop or apply AI, across nine fields (Methods), and find four factors that line up with variation,
selection and two forms of retention. The structure recurs in every decade and under 30 alternative
specifications. We then use it to ask what citations see, whether landmark papers were novel, how deep learning
changed the relations between the stages, how they differ across fields, and whether dispersal, the dimension
that holds the disruption index, marks papers that replace their predecessors. It does not: dispersal marks papers that reach a
new audience, while papers that take over their sources' audience form a separate, rare group.

## Results

### Ten creativity metrics reduce to four dimensions

We ranked each indicator within its publication year and factor-analysed the ten ranks (Methods). Parallel
analysis keeps four factors (eigenvalues 2.16, 1.97, 1.40 and 1.18, against a shuffled-data threshold of about
1.01), which together explain 67% of the variance (Fig. 2).

![Varimax-rotated loadings](../../../data/shaky_foundations/figures/taxonomy_figures_v5_loadings.png)

*Figure 2.* **Ten creativity metrics load on four factors.** Varimax-rotated loadings of the ten within-year
percentile ranks on the four retained factors; bold, |loading| ≥ 0.4. Measures are grouped by the factor they
load on; the bottom row gives each factor's share of the variance. n = 121,823 AI papers, 1990–2019.


"Variance" is the share of the total variation across the ten measures that each factor accounts for. A
loading is the correlation between a measure and the factor; "vs" separates measures that load positively from
those that load negatively.

| Factor | Variance | Defining loadings | Name | What it captures |
|---|---|---|---|---|
| F1 | 22% | adoption .90, emergence .72, prescience .70 (citations .22) | **Selection** | Whether the field later moves toward the paper's ideas. A high-scoring paper's new concept combinations get taken up by later work, more often than the popularity of the individual concepts would predict, and the concepts it uses grow in share. It measures uptake of the *ideas*, not citations to the paper. |
| F2 | 20% | new concept pairs .81, DSI .80, prescience −.47, emergence .38 | **Variation** | How unusual the paper's content is when it appears. A high-scoring paper combines concepts that no earlier paper put together, and its ideas are spread far apart in meaning. Its negative loading on prescience means that papers trying many new combinations see a smaller share of them adopted. |
| F3 | 14% | Generalization .82, disruption .79 vs references −.51 | **Dispersal** | Whether the paper is used apart from its lineage. A high-scoring paper's citers do not cite the work it built on, and many come from areas unconnected to it. Long reference lists push the other way, because they make it likelier that a citer shares a reference. |
| F4 | 12% | citations .81, Foundation .80 (disruption .32, Generalization −.21) | **Consolidation** | Whether a community forms around the paper. A high-scoring paper is heavily cited, and its citers cite each other more than they cite its references: later work builds on *it*, not on what came before it. |

The names are a hypothesis; the factor structure is the finding. We call F3 dispersal because its high scorers are used by people who do not
cite the work they built on: the paper's audience spreads away from its sources (earlier versions called it
displacement; we show below that these papers rarely replace their sources). Three features of it matter for what follows.
First, variation and selection are close to independent: an oblique rotation, free to estimate their
correlation, finds −0.08. Second, the two forms of retention are also nearly independent of each other (factor
correlation 0.05), so a paper can be both consolidated and dispersed, as word2vec and VAE are. Third, citations
load 0.81 on consolidation, 0.22 on selection and at most 0.19 on variation: the main instrument of the field
sees retention, part of selection and almost nothing of variation.

The same four factors appear when each decade is fitted on its own (congruence 0.95–1.00) and in every
alternative specification we ran, including other rotations, other numbers of factors, swapped measures and
bootstrap resamples (Appendix B). Selection and variation are the most robust. The two retention factors rest on
two or three measures each, so they weaken when one of those is dropped, and with the standard disruption index
dispersal drifts toward consolidation (congruence 0.83), because that index tracks citation volume in this
corpus (Methods).

### Highly cited and landmark papers were selected, but many were not novel

Being highly cited says much about selection and nothing about variation. Of the 1,219 papers in the top 1% of
citations for their year, 68% are in the top third of selection and 9% in the bottom third, while their median
variation and dispersal percentiles are 0.53 and 0.52 (Appendix E).

Landmark papers show the same split (Fig. 3). We define landmarks by a rule: the most-cited 0.01% of corpus
papers in each publication year by total citations to 2025, at least one per year. This gives 124 papers from
1990–2019, with 9,800 to 261,000 citations each. Of these, 66 are in the factor sample; most of the rest are
books, surveys, datasets, software or papers from other fields that lack Fang & Evans records or concept atoms,
and the Transformer, LSTM, U-Net, COCO, Dropout and XGBoost are among them. Of the 42 landmarks from 2012–2019,
41 are in the top third of consolidation and 83% are in the top quarter of selection (median 92nd percentile).
Yet 20 of the 42 are in the bottom third of variation (median 35th percentile): Adam, VGG, GloVe, Faster R-CNN,
VAE, GCN and ResNet, and also AdamW, Fully Convolutional Networks, DenseNet, Feature Pyramid Networks, ELMo,
Graph Attention Networks, MobileNets, Sentence-BERT and OpenPose. The seven named first stay below the median of
variation in at least 20 of 22 alternative specifications (Appendix B). The Transformer, which enters the sample
only when the Fang & Evans measures are dropped, is in the 16th percentile of variation there. Random Forests
(2001) and BLEU (2002) fit the same pattern in earlier decades. Their consequence came from being selected, not
from recombinant surprise.


Factor-score percentiles for the best-known landmark papers in the sample (all 66 are listed in Appendix E).

| Paper | Year | Citations to 2025 | Selection (F1) | Variation (F2) | Dispersal (F3) | Consolidation (F4) |
|---|---|---|---|---|---|---|
| BLAST | 1990 | 103,474 | 0.02 | 0.36 | 0.69 | 0.99 |
| FDR | 1995 | 108,949 | 0.05 | 0.41 | 0.91 | 0.54 |
| Lasso | 1996 | 54,955 | 0.08 | 0.80 | 0.58 | 0.84 |
| LeNet | 1998 | 65,491 | 0.23 | 0.67 | 0.39 | 0.84 |
| Random Forests | 2001 | 137,509 | 0.71 | 0.18 | 0.83 | 0.86 |
| BLEU | 2002 | 31,010 | 0.88 | 0.30 | 0.92 | 0.99 |
| LDA | 2003 | 44,248 | 0.21 | 0.93 | 0.50 | 1.00 |
| scikit-learn | 2011 | 70,085 | 0.65 | 0.72 | 0.96 | 0.88 |
| AlexNet | 2012 | 136,083 | 0.97 | 0.84 | 0.60 | 0.99 |
| word2vec | 2013 | 36,937 | 0.83 | 0.71 | 0.85 | 0.99 |
| VAE | 2014 | 38,297 | 0.96 | 0.26 | 0.88 | 0.99 |
| VGG | 2014 | 125,603 | 0.97 | 0.11 | 0.62 | 1.00 |
| GANs | 2014 | 60,310 | 0.99 | 0.53 | 0.67 | 0.98 |
| GloVe | 2014 | 39,773 | 0.91 | 0.17 | 0.79 | 0.99 |
| Adam | 2015 | 187,610 | 0.98 | 0.08 | 0.94 | 0.98 |
| BatchNorm | 2015 | 41,817 | 0.95 | 0.68 | 0.81 | 0.98 |
| Faster R-CNN | 2015 | 72,464 | 0.97 | 0.20 | 0.34 | 0.98 |
| ResNet | 2016 | 260,982 | 0.96 | 0.30 | 0.35 | 1.00 |
| GCN | 2017 | 36,500 | 0.96 | 0.28 | 0.74 | 0.97 |
| Sentence-BERT | 2019 | 15,804 | 0.65 | 0.06 | 0.81 | 0.96 |
| BERT | 2019 | 130,521 | 0.80 | 0.75 | 0.60 | 1.00 |

*The Transformer, COCO and U-Net are landmarks by the rule but drop out of the factor sample: the Transformer
has no Fang & Evans record, and COCO and U-Net only small duplicate records that fail the plausibility rule
(Methods). In the robustness run without the Fang & Evans measures (Appendix B) all three are in the top
quartile of selection, and the Transformer is in the 16th percentile of variation. Adam and GANs have Fang &
Evans records only under a duplicate OpenAlex record; they enter because records are matched on all of a
paper's OpenAlex IDs (Methods).*

![Selection vs variation](../../../data/shaky_foundations/figures/taxonomy_figures_v5_selection_vs_variation.png)

*Figure 3.* **The field's landmark papers were selected, but many were not novel.** Every paper's selection
against variation percentile (grey density; the two are uncorrelated, ρ = −0.001), with landmark papers (the
most-cited 0.01% of each year) marked and the best known labelled; hollow markers, landmarks published before
2010. Varimax makes this near-zero correlation close to automatic; an
oblique rotation, which is free to find a correlation, estimates −0.08 (Appendix B).

Dispersal separates landmarks that sit together on selection and variation (Fig. 1). Embeddings, optimisers
and tools (word2vec, GloVe, VAE, Adam, BLEU, scikit-learn, NumPy) were carried widely beyond their origins, while
vision backbones and detectors (ResNet, Faster R-CNN, DenseNet, Fully Convolutional Networks, Feature Pyramid
Networks) were used mostly by citers who also cite their predecessors.

Selection can also be slow. Of the 14 landmarks from 1990–2005, only six are in the top third of selection,
against 86% of those from 2012–2019. Part of this is delayed uptake: with a 20-year instead of a five-year window, LeNet (1998) moves from the 23rd
to the 78th percentile, and the share of the 1990s' most-cited papers high on selection rises from 26% to 59%,
close to the 61–75% of later decades (Appendix C). LDA stays low with every window, so delay is not the whole
story. The statistics and biology classics among the early landmarks (BLAST, the false discovery rate, the
lasso) are also low on selection, perhaps because most of their uptake lies outside this AI corpus.

### Deep learning tied citations to selection and turned selection against novelty

The factors rank papers within their year, so to see change we fitted them separately in six periods. All four
reappear in every period (congruence ≥ 0.94; Appendix C), but their relations changed. For each period we report
the correlation of every pair of factors and the correlation of each factor with five-year citations (Fig. 4):

| Period | n | Sel.–Var. | Sel.–Disp. | Sel.–Cons. | Var.–Disp. | Var.–Cons. | Disp.–Cons. | Sel.–cit. | Var.–cit. | Disp.–cit. | Cons.–cit. |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1990–1999 | 3,523 | −0.07 | 0.00 | 0.18 | 0.17 | 0.08 | 0.04 | 0.24 | 0.09 | 0.00 | 0.82 |
| 2000–2004 | 5,102 | 0.05 | −0.01 | 0.16 | 0.22 | 0.09 | 0.07 | 0.18 | 0.11 | −0.04 | 0.84 |
| 2005–2009 | 14,261 | 0.03 | −0.20 | 0.18 | 0.02 | 0.11 | 0.07 | 0.21 | 0.11 | −0.09 | 0.84 |
| 2010–2012 | 14,087 | 0.05 | −0.11 | 0.15 | 0.11 | 0.07 | 0.17 | 0.20 | 0.08 | −0.06 | 0.83 |
| 2013–2015 | 24,058 | 0.00 | −0.03 | 0.23 | 0.13 | 0.14 | 0.14 | 0.28 | 0.10 | −0.06 | 0.83 |
| 2016–2019 | 60,792 | −0.12 | 0.01 | 0.20 | 0.11 | 0.02 | −0.04 | 0.38 | −0.03 | −0.21 | 0.81 |
| All years | 121,823 | −0.08 | −0.04 | 0.20 | 0.11 | 0.09 | 0.05 | 0.30 | 0.05 | −0.13 | 0.83 |

*Factor pairs are promax factor correlations (φ), fitted within each period. Factor–citation values are the
correlation of five-year citations with each factor (structure coefficients). Citations are one of the ten
inputs and load on consolidation, so the consolidation–citation correlation is high by construction. Bootstrap
95% intervals are ±0.01–0.04 (`factor_relations_v1/relations.csv`).*

- **Citations came to track selection.** The correlation of citations with selection held at 0.18–0.21 from
  2000 to 2012, then rose to 0.28 in 2013–15 and 0.38 in 2016–19.
- **Novelty stopped attracting citations.** Variation correlated with citations at 0.08–0.11 until 2015 and at
  −0.03 in 2016–19.
- **Selection turned against novelty only recently.** The selection–variation correlation was near zero from
  2000 to 2015 (0.00 to 0.05) and −0.12 in 2016–19. The overall trade-off of −0.08 comes from the late 2010s.
- **Dispersal came to cost citations.** Dispersal and citations were unrelated in the 1990s (0.00) and
  correlated at −0.21 in 2016–19. Over the same years dispersal and consolidation went from positively related
  (0.14–0.17 in 2010–15) to slightly opposed (−0.04).
- **Selection and consolidation stayed linked.** Their correlation was 0.15–0.23 in every period, the strongest
  and most stable relation between factors.

![Relations over time](../../../data/shaky_foundations/figures/factor_relations_v1_time.png)

*Figure 4.* **After 2013, citations came to track selection, and selection turned against novelty.**
**a**, Promax correlations between each pair of factors, fitted within each period (Sel., selection; Var.,
variation; Disp., dispersal; Cons., consolidation). **b**, Correlation of five-year citations with each factor
(structure coefficients; consolidation includes citations). Points at period midpoints; bands, bootstrap 95%
confidence intervals (200 resamples of papers within each period).

Part of the rise in the selection correlations may be measurement: before 2010 fewer corpus papers have atoms,
adoption is often zero (73% of papers in the 1990s), and coarse measures correlate more weakly. That cannot
explain the changes of sign, and the next section shows that they are concentrated in computing.

### The structure is shared across fields, but its links to citations differ

All papers come from an AI corpus, but not all are computer science. By their OpenAlex primary field, 65% are in
computer science (78,817 papers); the rest are AI papers published in engineering (8,199), physics and astronomy
(5,698), mathematics (5,054), biochemistry and molecular biology (4,892), medicine (3,776), neuroscience (3,658),
decision sciences (2,584) and the social sciences (1,884). We re-ranked every measure within field and year and
repeated the analysis in each of these nine fields and in seven computer-science subfields (Methods).

The four factors appear in every field: parallel analysis keeps four in all groups but one (computer networks,
five), and every factor is recovered with congruence of at least 0.84 (Appendix D). What differs is how the
factors relate to each other and to citations (Fig. 5), often by more than their sampling error (bootstrap 95% intervals of ±0.03–0.05 in a typical field, ±0.01 in computer science):

| Group | n | Sel.–Var. | Sel.–Disp. | Sel.–Cons. | Var.–Disp. | Var.–Cons. | Disp.–Cons. | Sel.–cit. | Var.–cit. | Disp.–cit. | Cons.–cit. |
|---|---|---|---|---|---|---|---|---|---|---|---|
| All papers | 121,823 | −0.08 | −0.04 | 0.20 | 0.11 | 0.09 | 0.05 | 0.30 | 0.05 | −0.13 | 0.83 |
| Computer science | 78,817 | −0.13 | −0.04 | 0.24 | 0.08 | 0.05 | −0.10 | 0.36 | 0.00 | −0.21 | 0.85 |
| Engineering | 8,199 | −0.07 | −0.03 | 0.12 | 0.11 | 0.02 | 0.00 | 0.21 | 0.02 | −0.15 | 0.84 |
| Physics and astronomy | 5,698 | −0.02 | 0.02 | 0.13 | 0.25 | 0.18 | 0.23 | 0.18 | 0.22 | 0.11 | 0.83 |
| Mathematics | 5,054 | −0.02 | 0.09 | 0.12 | 0.14 | 0.10 | 0.08 | 0.22 | 0.12 | 0.11 | 0.84 |
| Biochemistry, genetics, molecular biology | 4,892 | 0.00 | 0.02 | 0.02 | 0.16 | 0.09 | 0.08 | −0.06 | 0.07 | −0.04 | 0.83 |
| Medicine | 3,776 | −0.03 | 0.04 | −0.09 | 0.19 | 0.09 | 0.14 | −0.12 | −0.01 | 0.00 | 0.81 |
| Neuroscience | 3,658 | 0.01 | 0.02 | 0.11 | 0.30 | 0.10 | 0.10 | 0.06 | −0.01 | −0.04 | 0.86 |
| Decision sciences | 2,584 | −0.16 | 0.02 | 0.22 | 0.13 | 0.03 | 0.07 | 0.35 | −0.09 | −0.09 | 0.81 |
| Social sciences | 1,884 | −0.05 | −0.03 | 0.18 | 0.10 | 0.06 | −0.05 | 0.21 | −0.01 | −0.22 | 0.83 |

*As in the previous table, with factors fitted within each field. Computer-science subfields are in Fig. 5 and
`factor_relations_v1/relations.csv`.*

- **Citations track selection except in the life sciences.** Selection correlates with citations at 0.35–0.36
  in computer science and decision sciences and at 0.18–0.22 in engineering, physics, mathematics and the social
  sciences. In biochemistry, medicine and neuroscience it does not (−0.12 to 0.06): there, the citation record
  says almost nothing about whether a paper's ideas spread. Selection and consolidation are also unrelated in
  these fields (−0.09 to 0.11, against 0.24 in computer science).
- **Novelty is rewarded with citations in physics and mathematics.** Variation correlates with citations at
  0.22 in physics and 0.12 in mathematics, at about zero in computer science and the life sciences, and
  negatively in computer vision (−0.10) and graphics (−0.12).
- **The variation–selection trade-off is a computing pattern.** Selection and variation correlate at −0.21 in
  computer vision and graphics, −0.16 in decision sciences and −0.13 in computer science overall, but at about
  zero (−0.03 to 0.01) in physics and the life sciences.
- **Novel papers disperse further outside computing.** Variation and dispersal correlate at 0.19–0.30 in
  medicine, physics and neuroscience, against 0.07–0.13 in AI and computer vision.
- **Dispersal costs citations in computing, not in physics and mathematics.** Dispersal correlates with
  citations at −0.21 in computer science (−0.19 to −0.26 in AI, vision and information systems), and at +0.11 in
  physics and mathematics.

The changes over time follow the same split: selection turned against novelty in computer science (φ from
+0.02 before 2010 to −0.17 after) but not in physics or biochemistry (Appendix D). The changes that measurement
resolution cannot explain are therefore specific to computing, which fits a shift driven by deep learning rather
than by the corpus. These are AI papers in each field, not each field as a whole.

![Factor relations by field](../../../data/shaky_foundations/figures/factor_relations_v1_fields.png)

*Figure 5.* **The factors relate to each other and to citations differently across fields.** Left block,
promax correlations between each pair of factors, fitted within each OpenAlex field (middle rows) and
computer-science subfield (bottom rows), with the number of papers in brackets; top row, the full sample.
Right block, correlation of five-year citations with each factor (consolidation includes citations). Colour
scale clipped at ±0.5. Bootstrap 95% intervals are typically ±0.03–0.05 in a field.

### High-dispersal papers carry ideas to new audiences rather than replacing their sources

Dispersal holds the disruption index, which is often read as a sign that a paper overturned the work before it:
a high-dispersal paper's citers do not cite the work it built on. Does that mean the paper replaced that work? Among 44 landmark and notable
papers, it did not. The references of high-dispersal papers gained audience after them: a typical reference
ended up with 3.7 times as many later citers as expected, against 1.9 times for lower-dispersal papers, and
for the median reference 97% of the focal paper's later citers do not cite it (Appendix F). Adam is cited by
people training networks, not by people studying optimisers.

Across the whole sample, we compared papers that cite the same reference, which holds the reference's field, age
and former audience fixed (Methods). The higher a paper's dispersal, the less its later citers work in the same
topics as the reference's earlier citers (Fig. 6). The top tenth on dispersal match the reference's former
audience 0.08 less than average, and the bottom tenth 0.02–0.03 more, against a typical spread of 0.21 among
papers citing the same reference. About half of this follows from how dispersal is built, since people who
do not cite a reference are less likely to share its topics. Holding fixed the share of a paper's later citers who
also cite the reference, with the other factors, citations, field and year, moving from the bottom to the top of
dispersal still lowers the match by 0.05 (s.e. 0.002), against 0.09 without that control, and by 0.02–0.08 in
each of the nine fields with enough data.

![Audience overlap by factor](../../../data/shaky_foundations/figures/eclipse_audience_v1_deciles.png)


*Figure 6.* **High-dispersal papers reach a different audience from the work they cite.** For papers citing the same
reference, the topic match between the paper's citers in the five years after publication and the reference's
citers in the five years before, relative to the mean among that reference's citing papers, by decile of each
factor (912,315 paper–reference pairs; 48,965 references). The match falls with dispersal and variation and
rises with consolidation. Shading, 95% confidence intervals clustered by reference; dashed line, the
reference's mean.

Four further outcomes give two clearly different portraits (Fig. 7). **High-dispersal papers are insiders
whose audience leaves.** Their own concepts sit almost as close to the reference's area as other citing papers',
but their later citers come from other topics, are less often the same people, and span more topics.
**High-variation papers are outsiders from the start**: their own concepts are already far from the reference's
area, and their audience follows them. Consolidating papers keep their community. With the other factors,
citations, field, year and the shared-citer share held fixed, moving from the bottom to the top of each factor
changes each outcome by (in units of its typical spread among papers citing the same reference):

| | Selection | Variation | Dispersal | Consolidation |
|---|---|---|---|---|
| Later citers are the same people | −0.16 | −0.24 | **−0.41** | +0.03 |
| Paper's own topic match | −0.13 | **−0.64** | −0.07 | −0.26 |
| Drift of the audience away from the paper | +0.01 | −0.19 | **+0.18** | −0.05 |
| Breadth of the audience | +0.11 | +0.30 | **+0.42** | −0.25 |

What disperses is the audience, not the paper: a high-dispersal paper is built inside its
sources' area, and the people who use it are elsewhere.

![Where audiences come from](../../../data/shaky_foundations/figures/audience_outcomes_v1_deciles.png)


*Figure 7.* **High-dispersal papers are insiders whose audience leaves; high-variation papers are outsiders.** For papers
citing the same reference (927,096 paper–reference pairs; 63,746 references), each outcome relative to the mean
among that reference's citing papers, by decile of each factor. **a**, Share of the paper's later citers with an
author who cited the reference in the five years before: lowest for high dispersal. **b**, Topic match between
the paper's own concepts and the reference's earlier citers: lowest for high variation, nearly flat for
dispersal. **c**, Drift (b minus the later citers' match): rises with dispersal, falls with consolidation.
**d**, Number of topics among later citers (log effective number), compared with papers with as many citers:
broader for high dispersal and variation. Shading, 95% confidence intervals clustered by reference; dashed
lines, the reference's mean.

### Eclipses are rare, rising, and made by strong successors rather than novel originators

If dispersal is not replacement, how often does replacement happen? We call a reference **eclipsed** by a
later paper that cites it when, in the five years after that paper appears, the reference's citers fall in
number by at least 26% more than comparable references, the later paper's citers come from the same topics as the
reference's earlier citers, and that one paper holds at least half of the claim among all papers that meet these
conditions (Methods). When the credit is spread over many papers, the reference was left behind by a wave rather
than by one paper, and we do not count it. Any corpus paper can be credited except surveys, which cite everything
in a declining area without causing the decline.

Eclipses are rare for papers but common for established work. 4,239 references with at least 30 earlier citers
were eclipsed, credited to 3,804 papers: 1.4% of the factor-sample papers that cite any established work, but 17% of the references that
ever had 30 citers in five years. An eclipsed reference typically lost 63% of its citers in five years, against
an expected 30%, at a median age of seven years. The clearest cases among highly cited eclipsers are switches of
approach, mostly from hand-built or statistical pipelines to learned networks:


| Eclipsing paper | Eclipsed reference | Reference's citers after vs before (expected) |
|---|---|---|
| Part-based object detector (Felzenszwalb et al. 2010) | Statistical 3D detection of faces and cars (2000) | −74% (+19%) |
| R-CNN (2014) | Multiple kernels for object detection (2009) | −41% (+27%) |
| Two-stream networks for action recognition (2014) | Biologically inspired action recognition (2007) | −55% (−26%) |
| TensorFlow (2016) | MapReduce for machine learning on multicore (2006) | −69% (−18%) |
| ResNet (2016) | Evaluation of hand-crafted feature encodings (2011) | −72% (−13%) |
| WaveNet (2016) | Trajectory HMMs for speech synthesis (2007) | −86% (−47%) |
| Residual CNN denoiser (2016) | Non-local image denoising (2008) | −38% (−4%) |
| DeepLab (2017) | CPMC region proposals for segmentation (2012) | −53% (−26%) |
| ELMo (2018) | Multiple embeddings per word (2014) | −33% (−3%) |
| Squeeze-and-excitation networks (2018) | Fisher vector image classification (2013) | −49% (+39%) |
| BERT (2019) | Word representations for semi-supervised learning (2010) | −83% (−62%) |

Eclipses have become more frequent: from 2–4 per 1,000 references with an established audience each year in
2000–2003 and 5–8 in 2004–2013 to 10 in 2016 and 17 in 2019 (Fig. 8), a rise that matches the deep-learning transition in this
mostly computer-science corpus.

![Eclipses per year](../../../data/shaky_foundations/figures/eclipse_catalogue_v1_timeline.png)


*Figure 8.* **Eclipses have become more frequent.** Eclipses per 1,000 references with an established audience (at least
30 citers in the previous five years), by the year of the eclipsing paper; 4,239 eclipses in total. The rate
more than doubled between the 2000s and 2019, during the transition to deep learning. Shading, Poisson 95%
confidence interval; early years rest on few eclipses.

The papers that eclipse are not the novel ones (Fig. 9). Compared with papers from the same year, with a similar
number of citations and of testable references, the 1,451 eclipsers in the factor sample sit 9 percentile points
lower on selection and 7 lower on variation, 1.5 higher on consolidation and at the average on dispersal, under
every threshold we tried. The paper that takes over an audience is usually the one that delivers a new approach
to an existing community in the form it adopts (DeepLab for segmentation, squeeze-and-excitation networks for
image classification, ELMo for word representations), not the paper that originated the approach. Raw counts
make consolidating papers look like the eclipsers (36 per 1,000 in the top tenth against 2.5 in the bottom), but
that mostly reflects their citations, because credit goes to the citing paper with the most later citers from the
old audience; among comparable papers the rate is flat at 12–15 per 1,000 across the bottom nine tenths of
consolidation and 18 in the top tenth.

![Profile of eclipsing papers](../../../data/shaky_foundations/figures/eclipse_catalogue_v1_profile.png)


*Figure 9.* **Eclipsing papers are less novel and less selected than comparable papers.** Mean factor percentile of the
1,451 eclipsing papers in the factor sample minus that of papers from the same publication year, citation decile
and quintile of testable references. Coloured markers, main thresholds (credit share ≥ 0.5, earlier audience
≥ 30 citers, topic match ≥ 0.3); grey markers below each, alternative thresholds in this order: credit share ≥ 0.3,
credit share ≥ 0.8, earlier audience ≥ 10, topic match ≥ 0.5. Lines, bootstrap 95% confidence intervals (1,000
resamples); dashed line, no difference.

### Each factor has a distinct profile on properties not used to build it

Finally, we compared papers across the deciles of each factor on 35 properties that were not used to build the
factors: the team, what the paper builds on, who cites it, how its citations unfold, other novelty measures, and
its field (Fig. 10; full curves in Appendix G).

- **Variation** is confirmed by independent novelty measures: high-variation papers carry an established
  mechanism to a far problem more often (+1.46 s.d. from the bottom to the top tenth), pair concepts that rarely
  co-occur (+0.90) and use more distinct concepts (+1.05).
- **Selection** goes with building on young, growing work: younger references (−0.49) whose audiences keep
  growing (the share that later lose citers is 1.06 s.d. lower), well-cited citers (+0.56) and a slower start
  (−0.33 for the share of citations in the first two years).
- **Dispersal** goes with newcomers and outsiders: an author new to the corpus (+0.26), less self-citation
  in both directions (−0.69 and −0.68, partly built into the measure), citers from other topics (+0.33),
  fewer citations overall (−0.43), and fewer papers in physics (−0.45) and neuroscience (−0.30).
- **Consolidation** is the experienced core of computing: experienced teams (+0.48), recent references inside
  the corpus (+1.04), well-cited citers (+0.66), early citation peaks (−0.41 for the share in years 5–9) and
  computer science (+0.70). Its +2.10 on long-run citations mostly restates the factor, which is built from
  five-year citations.

In short, variation is what a paper combines, selection is whether the area it joins grows, dispersal is who
writes and uses it, and consolidation is the experienced core.

![Factor profiles overview](../../../data/shaky_foundations/figures/factor_profiles_v1_overview.png)


*Figure 10.* **Each factor has a distinct profile on properties not used to build it.** Difference between the top and bottom
tenth of each factor in 35 properties, in standard deviations of the property (year-adjusted; shares that change
with a count are compared with papers with a similar number of references or citers). Groups, top to bottom: team
and venue, references, citing papers, citation timing, content and novelty, field. Bold, |difference| ≥ 0.3 s.d.;
colour saturates at ±1 s.d. n = 121,823 papers, fewer where a property is undefined (Figs. G1–G6).

### Papers high on every stage open new lines of work

If the four factors are stages of one process, the papers that pass through all of them are the clearest
successes: an unusual combination (variation) that the field then moves toward (selection), that gathers a
community (consolidation), and whose users are not the people who cite its sources (dispersal). Such papers are
rare, and rarer than chance. 1,136 papers (0.9%) are in the top third on all four factors, against 1,445
expected if the factors were independent; 79 are in the top fifth, against 195 expected, and none is in the top
tenth, against 12. The deficit reflects the tensions among the stages seen above: selection leans slightly
against novelty, and a community that settles around a paper usually also cites what the paper built on.

The most-cited of them mostly opened a problem or provided a tool rather than improved a method. They include
adversarial examples ("Intriguing properties of neural networks", 2014), catastrophic forgetting in neural
networks (2013), the baseline for detecting out-of-distribution examples (2017), spectral graph networks (2014),
conditional and Wasserstein GANs, federated learning (2016), model interpretability (2016) and SmoothGrad (2017);
encoder–decoder translation and Bahdanau attention (2014–15), BatchNorm (2015) and word2vec (2013); the
frameworks TensorFlow, Caffe and MXNet; and AI carried into other fields, such as ConvLSTM for precipitation
forecasting (2015), CheXNet for chest X-rays (2017) and the study of racial bias in a health-care algorithm
(2019). Each of these started a line of work with its own community.

Compared with papers from the same year and with as many citations, they look like the start of something new
rather than the next step in an existing line (Fig. 11). Their teams more often include an author new to the
corpus (+0.26 s.d.) and have fewer earlier papers (−0.22). Their content carries a mechanism to a far problem
(+0.45) and combines more concepts (+0.29), confirming their variation with measures not used to build it. They
build on work whose audience is still growing (references that later lose citers, −0.22). Their citers span
more topics (+0.27, compared with papers with as many citers) and are themselves more often highly cited
(+0.24), and their citations start slowly and keep coming (share in the first two years −0.19, in years five to
nine +0.17). They are less often eclipsers (−0.13): they gain an audience of their own rather than take over an
existing one. They are more common, relative to field size, in the social sciences (19 per 1,000), medicine
(13) and engineering (11) than in computer science (10), and rare in physics, mathematics, neuroscience and
biochemistry (2–4).

![Profile of papers high on all four factors](../../../data/shaky_foundations/figures/field_starters_v1_profile.png)

*Figure 11.* **Papers high on every stage look like the start of new lines of work.** Mean difference between
the 1,136 papers in the top third on all four factors and papers from the same publication year and
within-year citation decile, in standard deviations of each property; topic breadth and the shares of
self-citations and citers from another topic are also compared with papers with a similar number of references
or citers. None of these properties is used to build the factors; reference counts are omitted because
dispersal is built partly from them. Lines, bootstrap 95% confidence intervals (1,000 resamples); dashed line,
no difference.

### Peer review rewards consolidation but not variation or selection

Do reviewers recognise these dimensions before the field does? We linked the 10,297 rated submissions to ICLR
2017–2022, accepted and rejected (ICLR Database; Zhang et al. 2022), to corpus papers by arXiv identifier or by
title and author surnames (8,319 matched). Every submission is public on OpenReview from the deadline, so each
paper is dated at its first public appearance (the autumn before the conference, or an earlier preprint), and
its measures were recomputed on that date and ranked against corpus papers of the same year. All four dimensions
need five years of later data, which limits them to papers that appeared by 2019 (2,917 submissions to ICLR
2017–2020). Variation needs none and covers 6,495 submissions through 2022. We regressed the mean review rating
(standardised within ICLR year) and acceptance on the dimensions, with ICLR year, primary keyword, team size and
the most senior author's publication record as controls (Methods).

- **Reviewers are neutral to variation.** From the bottom to the top of variation, ratings change by −0.05 s.d.
  (95% interval ±0.08) and acceptance by +0.01 (±0.05), in 2017–19 and 2020–22 alike. In 2022 reviewers also
  scored each paper's technical and empirical novelty (1–4). Those scores track the overall rating (ρ = 0.60) and
  acceptance, but not variation (ρ = 0.01 for both; 1,774 papers): what reviewers call novel is not what is
  combinatorially new (Fig. 12c).
- **Reviewers do not anticipate selection.** Without consolidation in the model, selection has no effect on
  ratings (+0.02 s.d., ±0.15) or acceptance (−0.03, ±0.09). The ideas the field later adopts were not rated
  higher at submission.
- **Ratings and acceptance track consolidation.** Holding the other three fixed, papers at the top of
  consolidation were rated 1.8 s.d. higher than papers at the bottom (±0.16), and consolidation correlates with
  ratings within accepted (ρ = 0.16) and within rejected papers (0.21), where acceptance itself cannot explain it.
  Reviewers foresee which papers will gather a community. Part of the full effect is the venue's own: an
  accepted paper is more visible and more cited.
- **Given consolidation, selection is rated lower.** With consolidation held fixed, papers high on selection
  were rated 0.30 s.d. lower (±0.15) and accepted less often (−0.20, ±0.08): among papers that reach the same
  audience, those whose ideas the field later adopts had been marked down.
- **Dispersal is penalised slightly.** Without consolidation in the model, dispersal lowers ratings by 0.31 s.d.
  (±0.11) and acceptance by 0.09 (±0.06), through both of its components (disruption and shorter reference
  lists).

The 46 papers high on all four were accepted more often than others (70% vs 56%), but their ratings sat only at
the 55th percentile. Among them, reviewers rejected FastText.zip and MS MARCO and
accepted mixup and the sparsely-gated mixture of experts with ratings of 6.3–6.7 out of 10. Review thus selects on the dimension that citations also see and is blind to the two that citations miss.
Prior work found review scores uncorrelated with later disruption at ICLR (Huang 2026) and correlated with
citations at about 0.2 within accepted or rejected papers (Tran et al. 2020); we find the same for consolidation
and add that reviewers are blind to combinatorial novelty and later adoption.

![Peer review and the four dimensions](../../../data/peer_review/figures/review_redated_v1_main.png)

*Figure 12.* **ICLR reviewers reward consolidation and are blind to variation and selection.** **a**, Change in
mean review rating (s.d. within ICLR year) from the bottom to the top of each dimension, ICLR 2017–2020 (2,917
submissions); filled, all four dimensions in one model; open, without consolidation, which is measured after the
decision and partly caused by it. **b**, The same for acceptance (linear probability). **c**, Reviewers' mean
technical (solid) and empirical (dashed) novelty scores by decile of variation, ICLR 2022 (1,774 submissions).
Lines and bands, 95% confidence intervals (standard errors clustered by paper).

## Discussion

Ten indicators that the science of science treats as measures of creativity and impact measure four distinct
things, and the four line up with the stages of blind variation and selective retention. Variation is the supply
of new combinations, and most of it goes nowhere: papers that try more new combinations see a smaller share of
them adopted, a signature of *blind* variation that holds in every period and field. Selection is the field
converging on a paper's ideas, which is not the same as citing the paper. Retention comes in two forms that are
almost independent: a community settling around the work (consolidation) and the work travelling to people
outside its community (dispersal).

The factors also differ in what they observe and when, which leaves one cell of the design empty:


| | At publication | After publication |
|---|---|---|
| **Content** (atoms) | Variation: what it combines | Selection: whether its ideas become standard |
| **Citations** | *(empty: reference-based novelty, e.g. Uzzi-style atypical journal pairs or Lockhart et al.'s context prescience)* | Consolidation and dispersal: how the paper itself is used |

Citation metrics, the field's main instruments, cover only the bottom-right cell. Whether citation-based novelty
at publication forms its own factor or joins variation is a direct test of this layout.

The results revise the usual picture of "transformational" contributions. The natural definition is high
variation that is then selected, an unusual combination the field reorganises around. Yet many of the most
consequential AI papers of the 2010s were simple combinations at the right point in the landscape, and some
selection arrives only after a decade or more. Nor does dispersal mean that a paper overturned what came
before: the work that high-dispersal papers built on usually kept growing, so dispersal is not a measure of
transformation. Replacement of a lineage, the most
literal sense of "transformational", is a separate and measurable event, and it is made mostly by strong
successors that bring a new approach to an existing community. The papers that pass through every stage are a
third kind: they start a line of work, with its own community, rather than win or end an existing one. In
Kuhn's terms, an eclipse records the end of a
shift, when a community has adopted a new exemplar, while the factors describe the papers that open one; of the
214 most-cited papers with high selection and high dispersal, 66 are in the bottom third of variation, which
fits Kuhn's view of revolutions as re-gestalts of existing elements (Appendix H).

For AI systems that generate research ideas, the implication is that novelty is cheap and mostly not selected.
Ideas should be judged by how likely the field is to select them. Two tools from this project point that way:
the shaky-foundations pipeline locates foundations whose limitations later papers keep raising, and a
retrospective test can score generated ideas by whether their content matches what the field later converged on.

We note several limitations. Selection is measured by realised uptake over five years, so it describes papers
rather than forecasting them and understates slow selection, especially before 2000. Before 2010 only 14–21% of
corpus papers have extracted ideas, so the early forward measures are coarse. Both variation measures are based on
extracted ideas, and the two retention factors rest on two or three measures each and depend on which disruption
index is used. The corpus is AI papers, including AI applied in other sciences, and citation measures count only
citers inside it. The audience and eclipse analyses are associations: they show where an audience went, not what
caused it to move, and a paper can be credited with an eclipse only if it cites the work it replaced. Despite
these limitations, the structure recurs across decades, fields and specifications, and it separates what
citations see from what they miss. Further limitations are listed in Appendix I.

## Methods

### Data


**Corpus.** Lacuna recombination package v2 (built by Alejandro Hernández Artiles, 2026-11-18):
- 2.23M AI papers, 95.9% matched to OpenAlex;
- a merged in-corpus citation graph (22.6M edges), plus each paper's references outside the corpus (39.9M);
- 17.6M LLM-extracted **idea atoms**: sentence-level claims typed as problem, mechanism, finding, limitation,
  principle, evaluation or dataset, about 15 per paper;
- atoms embedded with BAAI/bge-large-en-v1.5 and clustered into concept layers. Here we use `f20000`, 20,000
  concepts fit on atoms up to 2014 and then frozen, so concept boundaries carry no hindsight.

Version 2 fixes the OpenAlex matching for the most-cited papers. Version 1 had, for example, no citations for
*Attention Is All You Need*. All results here replicate the version-1 results to two decimals.

The corpus is AI papers in a broad sense: it includes many applications of AI published in journals across the
sciences, not only papers from AI venues (Appendices B and D).

**Sample.** Canonical (de-duplicated) papers from 1990–2019 that are matched to OpenAlex, have at least one
reference, and have atoms: 234,797 papers. The factor analysis uses the 121,823 with every measure defined:
3,523 from the 1990s, 19,363 from the 2000s and 98,937 from the 2010s. The binding constraints are the Fang &
Evans indices, which require at least 5 citations within 5 years (134,556 papers), and disruption, which needs
at least one citer inside the corpus.

**Why 1990–2019.** The window ends in 2019 because the Fang & Evans indices stop there and the five-year
citation windows need later years. It starts in 1990 because earlier years hold too few papers with atoms (1,000–2,100
per five years in the 1980s) to estimate within-year ranks. Before 2010 only 14–21% of corpus papers have
atoms, against 56% by 2025, so the early sample is a subset of the corpus and its forward measures are coarser
(Results).

**External data.**
- Foundation / Extension / Generalization indices from Fang & Evans (2025): Zenodo 10.5281/zenodo.23817258,
  joined on OpenAlex ID. OpenAlex often holds several records for one paper (preprint and proceedings, for
  example), and Fang & Evans may have scored a different one from the record Lacuna chose. We therefore match on
  all of a paper's OpenAlex IDs and keep the record with the most five-year citers. To avoid matching a stray
  record, one under a non-primary ID is used only if its five-year citers are at least 2% of the paper's total
  citations. This recovers Adam (11%) and GANs (32%) but not COCO (0.5%) or U-Net (0.1%), whose alternative
  records are fragments. It adds 1,367 papers to the sample and switches 443 to a better-cited record; no
  factor loading changes by more than 0.004.
- Gap-opener labels from Kedrick et al. (2026): Zenodo 10.5281/zenodo.15694240, joined on MAG/OpenAlex ID.
  Kedrick et al. label 289,026 gap-openers across science (27,847 in computer science); 2,202 match a corpus
  paper, 424 are in the measure table and 254 in the factor sample. Most of the loss is corpus scope (AI papers
  only) and the 1990–2019 window.
- Fields: each paper's OpenAlex primary topic, with its subfield, field and domain, fetched from the OpenAlex API
  (Appendices C and D).

### Measures


Every metric enters the analysis as a within-publication-year percentile rank. Formal definitions are in
Methods; this table gives what each measures, where it comes from, and who introduced it. "Role" is the
factor the metric defines (Results), or its use outside the main analysis.

| Metric | Role | What it measures | Data | Introduced by | Our version |
|---|---|---|---|---|---|
| New concept pairs (surprise) | Variation | Share of the paper's concept pairs that no earlier paper contains | content at publication | First-time combinations: Uzzi et al. (2013), Wang, Veugelers & Stephan (2017), both on referenced journals; on content: Shi & Evans (2023) | Pairs of LLM-extracted idea concepts, frozen concept layer |
| Divergent semantic integration (DSI) | Variation | How far apart in meaning the paper's ideas are | content at publication | Johnson et al. (2023), for words in short stories | Mean distance between the paper's idea atoms |
| New pairs later adopted | Selection | Share of the paper's new pairs used by at least 3 papers in the next 5 years | content after publication | Ours | — |
| Prescience | Selection | Whether the paper's new pairs are used later more than their concepts' own growth predicts | content after publication | Lockhart, Sourati, Shi & Evans (2026) | Concept pairs of idea atoms; 5-year window |
| Emergence | Selection | Mean growth in share of the paper's concepts over the next 5 years | content after publication | Ours; realised counterpart of emerging-topic indicators (Small, Boyack & Klavans 2014) | — |
| Disruption (CD₅ without n_k) | Dispersal | Whether the paper's citers cite it instead of its references | citations | CD index: Funk & Owen-Smith (2017), Wu, Wang & Evans (2019); variant without n_k: Wu & Yan (2019), evaluated as DI₁ⁿᵒᵏ by Bornmann et al. (2020) | Citers inside the corpus, 5-year window |
| Generalization share | Dispersal | Share of citers with no link to the paper's references or other citers | citations | Fang & Evans (2025) | Used as released |
| References | Dispersal (negative) | Length of the reference list | citations | Standard control; long lists make citers likelier to share a reference, which pulls disruption down (Leibel & Bornmann 2024) | — |
| Foundation share | Consolidation | Share of citers more linked to the paper's other citers than to its references | citations | Fang & Evans (2025) | Used as released |
| Citations | Consolidation | Citations within 5 years | citations | Garfield (1955) | Citers inside the corpus |
| Standard CD index | Robustness only | As disruption, with papers citing only the references in the denominator | citations | Funk & Owen-Smith (2017); Wu, Wang & Evans (2019) | — |
| Pair PMI, 10th percentile | Robustness only | How atypical the paper's least typical concept pairs are | content at publication | Uzzi et al. (2013), 10th-percentile z-score of journal pairs | Pointwise mutual information of concept pairs |
| Problem–mechanism distance | Robustness only | Distance between the paper's problem and mechanism atoms | content at publication | Ours | — |
| Gap-opener label | Validation | Paper opened a knowledge gap that later work addressed | classification of MAG papers | Kedrick et al. (2026) | Used as released |

"Ours" marks measures we built for this analysis from the idea atoms; they have no published precedent in this
form.

All measures enter the analysis as **within-publication-year percentile ranks**, so correlations are Spearman
correlations with year held fixed. Field-normalised indicators usually rank within field × year; ranking
within subfield × year instead gives the same factors (Appendix B). Methods lists each measure in words, with
its origin; the subsections below define them exactly, as computed in the code.

#### Notation

- $\mathcal{P}$: the corpus (canonical Lacuna papers). Paper $p$ has publication year $t_p$.
- **References.** $R_p$ is $p$'s full reference list: papers in the corpus plus works outside it.
- **Citers.** $K_p = \{q \in \mathcal{P} : p \in R_q,\ q \neq p,\ t_p \le t_q \le t_p + 5\}$, the papers in the
  corpus that cite $p$ within the window.
- **Atoms and concepts.** $A_p$ is $p$'s set of idea atoms (best extraction run). Each atom $a$ is assigned a
  concept $\kappa(a)$ in the frozen layer `f20000`. $C_p = \{\kappa(a) : a \in A_p\}$ is $p$'s concept set and
  $\Pi_p = \{\{c, c'\} \subseteq C_p : c \neq c'\}$ its set of concept pairs.
- **Windows.** For a set of years $W$:
  - $N(W)$ is the number of papers with atoms published in $W$;
  - $n_c(W)$ is the number of those whose concept set contains $c$;
  - $n_{cc'}(W)$ is the number that contain both $c$ and $c'$.

  The windows relative to $t = t_p$ are: prior $P_t = \{y : y < t\}$, future $F_t = \{t+1, \dots, t+5\}$,
  recent $Q_t = \{t-2, t-1, t\}$.

#### Citation measures

**Disruption (CD₅)** (Funk & Owen-Smith 2017; Wu, Wang & Evans 2019). Split the papers published in
$[t_p, t_p + 5]$ that cite $p$ or one of its references (excluding $p$ itself) into three groups:

$$
\begin{aligned}
I_p &= \{q : p \in R_q,\ R_q \cap R_p = \varnothing\} && \text{cite } p \text{ but none of its references} \\
J_p &= \{q : p \in R_q,\ R_q \cap R_p \neq \varnothing\} && \text{cite } p \text{ and at least one reference} \\
L_p &= \{q : p \notin R_q,\ R_q \cap R_p \neq \varnothing\} && \text{cite a reference but not } p
\end{aligned}
$$

$$
\mathrm{CD}_p = \frac{|I_p| - |J_p|}{|I_p| + |J_p| + |L_p|} \in [-1, 1],
$$

undefined when the denominator is 0. Citing papers are limited to the corpus, because only corpus papers have
reference lists here.

**Why we drop $L_p$.** $|L_p|$ counts every paper that cites any of $p$'s references, so it is huge compared
with $p$'s own citers. For the median paper in the sample, $|I_p| = 1$, $|J_p| = 7$ and $|L_p| = 2{,}888$. CD is
therefore close to zero for almost every paper (median $|\mathrm{CD}_p| = 0.0022$; 88% are negative), and its
within-year rank equals the rank of $(|I_p| - |J_p|) / |L_p|$ almost exactly (Spearman 0.99998). Because
$|J_p|$ is most of a paper's citers, more citations make CD more negative: its rank correlation with citations
is −0.27. The share of citers who also cite a reference, which is what disruption is meant to capture, falls
slightly with citations instead (−0.16). We therefore use the variant without $L_p$, as evaluated by Bornmann
and colleagues among other disruption indicators:

$$
\mathrm{CD}^{\mathrm{nok}}_p = \frac{|I_p| - |J_p|}{|I_p| + |J_p|} \in [-1, 1],
$$

defined when $p$ has at least one citer in the corpus. Its rank correlation with citations is 0.16 and with
standard CD 0.39. Standard CD enters as a robustness swap (Appendix B).

**Citations.** $\log(1 + |K_p|)$, where $|K_p| = |I_p| + |J_p|$.

**References.** $\log(1 + |R_p|)$.

**Foundation and Generalization shares** (Fang & Evans 2025; computed by them on all of OpenAlex, not just our
corpus, and matched as described in Methods). Let $K^{\mathrm{OA}}_p$ be $p$'s OpenAlex citers within 5 years of publication. For each citer $q$,
count its overlap with $p$'s neighbourhood upstream and downstream:

$$
u_q = |R_q \cap R_p|, \qquad d_q = |R_q \cap (K^{\mathrm{OA}}_p \setminus \{q\})|.
$$

$q$ counts as Foundation if $d_q > u_q$, Extension if $u_q > d_q$, and Generalization if $u_q = d_q = 0$. A tie
$u_q = d_q > 0$ counts half to Foundation and half to Extension. Then

$$
F_p = \frac{\#\{\text{Foundation citers}\}}{|K^{\mathrm{OA}}_p|}, \qquad
G_p = \frac{\#\{\text{Generalization citers}\}}{|K^{\mathrm{OA}}_p|}, \qquad E_p = 1 - F_p - G_p,
$$

defined only when $|K^{\mathrm{OA}}_p| \ge 5$. $E_p$ is left out of the analysis because it is determined by
the other two.

#### Content measures at publication

**Divergent semantic integration (DSI)** adapts Johnson et al.'s DSI from the words of a story to a paper's
idea atoms. The package has no vector for each atom, so atom $a$ is represented by $v_a$, the unit-norm centroid
of its concept in the fine layer `c200000` (about 62 atoms per concept). Over the $m = |A_p| \ge 2$ atoms:

$$
\mathrm{DSI}_p = \binom{m}{2}^{-1} \sum_{\{a, b\} \subseteq A_p} \left(1 - v_a^{\top} v_b\right).
$$

Two atoms in the same `c200000` concept are at distance 0.

**New concept pairs (surprise).** A pair is new if no earlier paper contains it:

$$
\mathcal{N}_p = \{\pi \in \Pi_p : n_\pi(P_{t_p}) = 0\}, \qquad
\mathrm{NewPairs}_p = \frac{|\mathcal{N}_p|}{|\Pi_p|}.
$$

Two alternatives are used only in the robustness checks (Appendix B):

- **Problem–mechanism distance:** the mean of $1 - v_a^{\top} v_b$ over every problem atom $a$ and
  mechanism atom $b$ of $p$.
- **Pair PMI, 10th percentile:** the 10th percentile of $\mathrm{PMI}_\pi$ over the pairs
  $\pi = \{c, c'\} \in \Pi_p$. This is Uzzi-style tail atypicality: lower means more atypical. With
  $P = P_{t_p}$:

$$
\mathrm{PMI}_\pi = \log \frac{(n_{cc'}(P) + 1)\,(N(P) + 1)}{(n_c(P) + 1)\,(n_{c'}(P) + 1)}.
$$

#### Forward content measures

These use the future window $F = F_{t_p}$ (the five years after publication) and are defined only when $p$ has at
least one new pair (prescience, adoption) or concept (emergence). Appendix C also uses 10- and 20-year versions,
with $F_t = \{t+1, \dots, t+L\}$.

**Prescience** (after Lockhart et al. 2026). For each new pair, compare how often it is used later with how
often it would be used if its two concepts co-occurred at random, given each concept's own later popularity:

$$
\mathbb{E}_\pi = \frac{n_c(F)\, n_{c'}(F)}{\max(N(F), 1)}, \qquad
\mathrm{Prescience}_p = \frac{1}{|\mathcal{N}_p|} \sum_{\pi = \{c, c'\} \in \mathcal{N}_p}
\log \frac{n_\pi(F) + 1}{\mathbb{E}_\pi + 1}.
$$

Dividing by $\mathbb{E}_\pi$ removes concept growth. A pair scores high because the combination itself caught
on, not because its parts became popular.

**New pairs later adopted.** The share of new pairs used by at least 3 papers in the future window:

$$
\mathrm{Adoption}_p = \frac{1}{|\mathcal{N}_p|} \sum_{\pi \in \mathcal{N}_p} \mathbf{1}\!\left[n_\pi(F) \ge 3\right].
$$

**Emergence.** The mean log growth of the paper's concepts' share of papers, from the recent window
$Q = Q_{t_p}$ (which includes year $t_p$) to the future window. With $r_c(W) = n_c(W) / N(W)$ and
$\varepsilon = 10^{-5}$:

$$
\mathrm{Emergence}_p = \frac{1}{|C_p|} \sum_{c \in C_p} \log \frac{r_c(F) + \varepsilon}{r_c(Q) + \varepsilon}.
$$

This is realised growth, not Lockhart et al.'s predicted coalescence.

#### From measures to analysis

Each measure $x$ is replaced by its within-year percentile. Among the $n_t$ papers of year $t$ with $x$
defined,

$$
\tilde{x}_p = \frac{\operatorname{rank}_t(x_p) - \tfrac{1}{2}}{n_t},
$$

with tied values given their average rank. The factor analysis (Methods) runs on the correlation matrix of
the $\tilde{x}$.

All forward measures count rates per paper with atoms in each window, so the changing share of papers with
atoms over time (21% in 1990, 14% in 2000, 16% in 2010, 56% in 2025) cancels out of their level. It does not
cancel out of their resolution: adoption needs at least 3 later papers, so in years with few papers with atoms
most papers score zero (73% in the 1990s, 22% in the 2010s), and within-year ranks have many ties.

**Validation checks.**
- Our CD agrees with Kedrick et al.'s CD, computed on all of MAG: Spearman 0.55, n = 59,813.
- The new-pair share equals the novelty measure from the main measures pipeline (r = 1.0).
- Prescience pair counts match an independent recount.
- Landmarks score as expected: Attention, GANs, Adam, GCN and ResNet sit in the top 5–12% on prescience and the
  top 1–21% on emergence (2010–2019 sample).
- We reproduce Lockhart et al.'s Figure S3 (2010–2019 sample). Papers in the top prescience decile are top-10%
  cited 17.3% of the time, against 7.9% for the top surprise decile and 10% by chance. Surprise alone relates slightly negatively
  to citations (Spearman −0.05); prescience positively (+0.14).

### Factor analysis


1. Within-year percentile ranks of the ten measures, then their correlation matrix.
2. **Number of factors:** Horn's parallel analysis, keeping components whose eigenvalue exceeds the 95th
   percentile of eigenvalues from 20 column-shuffled copies of the data.
3. **Rotation:** principal-component factoring with varimax rotation. With about 100K papers this differs little
   from maximum-likelihood factor analysis, and it needs no distributional assumptions.
4. **Factor scores:** regression scores, reported as percentiles across the sample.
5. **Gap-openers:** AUC of each factor score for gap-openers against Kedrick et al.'s other classes, with
   bootstrap 95% CIs.
6. **Robustness:** 30 alternative specifications, including each decade fitted separately (Appendix B). Factors are matched to the published ones by
   the assignment that maximises total absolute Tucker congruence. Promax follows R's `stats::promax`
   (power 4), with regression scores computed from its structure matrix; maximum-likelihood factor analysis
   uses scikit-learn with varimax rotation.
7. **Change over time:** the factor analysis is repeated within each of six publication periods, and each
   period's factors are matched to the published ones by congruence. We report the promax correlation of
   every pair of factors and, for each factor, its correlation with five-year citations (the structure
   coefficient, pattern × φ, of the citation measure), with bootstrap 95% intervals (200 resamples of papers
   within the period, factors refitted and rematched). Raw yearly means use the factor sample (Appendix C).
8. **Longer selection windows:** the three forward measures are recomputed over 10 and 20 years for papers
   published by 2015 and 2005, and selection is re-scored with the published factor-score weights and
   standardisation, swapping in only the long-window measures. Percentiles are taken across the papers with
   complete long windows (Appendix C).
9. **Fields:** within each OpenAlex field (and Computer Science subfield) with at least 1,500 papers,
   measures are re-ranked within field × year and the analysis is repeated (Appendix D); factor and
   factor–citation correlations are computed as for periods.

### Audience comparisons

For a paper $p$ published in year $T$ and each reference $r$ inside the corpus, $r$'s earlier audience is the set
of corpus papers citing $r$ in $[T-5, T-1]$ and $p$'s later audience the corpus papers citing $p$ in
$[T+1, T+5]$. A paper's topic is its most common concept in the frozen 2,800-concept layer `f2800`. The
**topic match** is the cosine similarity between the topic counts of the two audiences. Pairs are factor-sample
papers with at least five later citers and references with at least 10 earlier citers, cited by at least two such
papers. Further outcomes for the same pairs:

- **Same people:** the share of $p$'s later citers with an author who cited $r$ in $[T-5, T-1]$. Authors are
  matched by lower-cased name, and the authors of $p$ and of $r$ are excluded on both sides.
- **Own topic match:** the cosine similarity between $p$'s own concept counts and the topics of $r$'s earlier
  citers.
- **Drift:** own topic match minus topic match.
- **Breadth:** the effective number of topics among $p$'s later citers (exponential of the topic entropy), in
  logs, minus the mean for papers with a similar number of later citers (log₂ bins).

Each outcome is compared among papers citing the same reference by OLS with reference fixed effects, the four
factor percentiles, log five-year citations, log number of later citers, and field and year dummies, with
standard errors clustered by reference; a second model adds the share of $p$'s later citers who also cite $r$,
which removes the part of the match that follows mechanically from shared citers. Decile curves show each outcome
minus the mean among the papers citing the same reference, with 95% intervals clustered by reference.

### Eclipses

For each focal year $T$ and each corpus paper $r$ published before $T$, let pre and post be the numbers of corpus
papers citing $r$ in $[T-5, T-1]$ and $[T+1, T+5]$, and growth $= \log((\text{post} + 1) / (\text{pre} + 1))$.
The expected growth is the median growth of all corpus papers from $r$'s publication year with a similar pre
count ($\lfloor \log_2 \text{pre} \rfloor$ bins), plus the median remaining growth of papers whose earlier
audience has the same most common topic (cells of at least 20). A paper $p$ citing $r$ is an **eclipse
candidate** if $r$ had at least 10 earlier citers, post < pre, growth falls short of expected by more than 0.3
log units (26%), and the topic match is at least 0.3. Each candidate's claim is its topic match times its number
of later citers. The reference is credited to the candidate with the largest claim if that claim is at least half
of all candidates' claims and $r$ had at least 30 earlier citers (a **dominant** eclipse).

Every canonical corpus paper published 1990–2019 can be a candidate, except review-like papers: those typed as
reviews, theses or reports, those whose title contains survey, review, overview, tutorial, retrospective,
decade(s), "years of", state of the art, "past, present", current status or trends, and those with 150 or more
references. Eclipsers in the factor sample are compared with papers from the same year, citation decile and
quintile of testable references (bootstrap 95% intervals, 1,000 resamples); the alternative thresholds are a
credit share of 0.3 or 0.8, an earlier audience of 10, and a topic match of 0.5. The yearly rate has Poisson 95%
intervals.

### Factor profiles

For every paper in the factor sample we computed 35 properties not used to build the factors (Appendix G). Each is
year-adjusted (the paper's value minus its publication year's mean, plus the overall mean). Shares that change
mechanically with a count (self-citations, topic breadth, citers from another topic) are compared with papers
with a similar number of references or citers (log₂ bins) in the same year. Curves show decile means with 95%
intervals; the overview gives the top minus bottom decile in standard deviations of the property.

### Papers high on all four factors

A paper is high on all four factors if its within-year percentile is at least 0.67 on each. The expected number
under independence is $n (1 - t)^4$ for threshold $t$. Each property is compared with papers from the same
publication year and within-year decile of five-year citations, and, for shares that change mechanically with a
count (topic breadth of references and citers, self-references, self-citations, citers from another topic), also
the same $\lfloor \log_2 \rfloor$ bin of that count; the difference is the mean of each paper's value minus its cell
mean, in standard deviations of the property, with bootstrap 95% intervals (1,000 resamples).

### Peer review

Submissions, reviews and decisions for ICLR 2017–2022 come from the ICLR Database (Zhang et al. 2022; every
non-withdrawn submission, accepted and rejected; MIT licence). Its author e-mail, gender and affiliation fields
are not used. Submissions are linked to canonical corpus papers by arXiv identifier, then by normalised title and
at least one shared author surname, with corpus year within one year before to four years after the ICLR year.
The corpus dates accepted ICLR papers by their proceedings year (98%) and most rejected papers by an earlier
preprint (71% a year earlier), so a comparison in corpus years mixes dating bases; it made accepted papers look
less novel and less selected. Each linked paper is therefore dated at $\min(\text{first ICLR year} - 1,
\text{corpus year})$, since submissions are public from the autumn deadline, and every date-dependent measure is
recomputed at that date with the paper's own record moved there (validation: 2,000 corpus papers recomputed at
their own year reproduce every published value). Percentiles are taken against corpus papers of the same year
(the factor sample through 2019; 30,000 random corpus papers per year for 2020 and 2021), excluding linked papers.
The dimensions are composites of the non–Fang & Evans measures (selection: adoption, emergence, prescience;
variation: new pairs, DSI; dispersal: disruption, minus log references; consolidation: log citations), each the
mean of its measures' percentiles, re-ranked within year; they correlate with the factor scores at 0.98, 0.93,
0.81 and 0.76. The forward dimensions require papers dated by 2019. Outcomes are the mean review rating,
standardised within ICLR year, and acceptance (oral, spotlight or poster). Models are OLS with ICLR year, primary
keyword (top 20, other, missing), log team size and prominence (log of one plus the most corpus papers by any
author before the ICLR year), with standard errors clustered by corpus paper. The 2022 technical and empirical
novelty scores are averaged over a paper's reviewers.

## Appendix

### A. Pairwise correlations


Selected Spearman correlations (within-year ranks, n = 121,823). The partial correlations control for
citations, references and number of distinct concepts.

| Pair | ρ | Partial | Reading |
|---|---|---|---|
| Disruption – Generalization | 0.51 | 0.54 | citers who skip a paper's references are often from unrelated areas |
| Disruption – Foundation | 0.25 | 0.18 | both rise when citers skip the paper's references |
| Disruption – citations | 0.16 | — | the standard CD index gives −0.27 (Methods) |
| Disruption – references | −0.18 | — | a long reference list makes it likelier that a citer shares one |
| Foundation – citations | 0.37 | — | |
| Generalization – citations | −0.19 | — | |
| DSI – new concept pairs | 0.45 | 0.47 | two views of combinatorial novelty |
| Prescience – emergence | 0.18 | 0.18 | distinct, as Lockhart et al. argue |
| Adoption – prescience / emergence | 0.60 / 0.51 | 0.62 / 0.46 | |
| Prescience – new concept pairs | −0.30 | −0.30 | papers with many new pairs see a smaller share of each adopted |
| Prescience – disruption / Foundation / Generalization / citations | −0.03 / 0.08 / −0.04 / 0.08 | −0.03 / 0.05 / −0.02 / — | prescience is invisible to citation structure |
| Emergence – citations | 0.28 | — | |

*Partial correlations are not computed for pairs that include a covariate (—).*

### B. Robustness


We re-ran the factor analysis under 30 alternative specifications and matched each one's factors to the
published ones by Tucker congruence (≥ 0.95: the same factor; 0.85–0.95: fair similarity).

![Robustness congruence](../../../data/shaky_foundations/figures/factor_robustness_v4_congruence.png)

*Figure B1. Congruence of each specification's factors with the published factors. Rows are grouped into sample,
method and measure checks. Bold: below 0.85. "3 factors" has no fourth factor to match.*

| Check | Selection | Variation | Dispersal | Consolidation |
|---|---|---|---|---|
| Decades fitted separately: 1990s (n = 3,523), 2000s (n = 19,363) | 0.95–0.96 | 0.96–0.98 | 0.99 | 0.98–1.00 |
| Half-decades: 2010–14, 2015–19 | 0.97–0.98 | 0.98 | 1.00 | 0.99–1.00 |
| Subfields: CV, NLP and speech, other venues | 0.99–1.00 | 0.99–1.00 | 0.98–1.00 | 0.95–1.00 |
| Subfield: core ML venues | 0.92 | 0.98 | 0.94 | **0.67**\* |
| Maximum-likelihood factor analysis | 0.98 | 0.99 | 0.93 | 0.91 |
| Promax (oblique) rotation | 0.99 | 1.00 | 1.00 | 0.99 |
| Pooled percentiles; raw values | 0.91–0.93 | **0.83**–0.96 | 0.98–0.99 | 0.87–0.96 |
| Percentiles within subfield × year | 1.00 | 1.00 | 1.00 | 1.00 |
| 3 factors | 0.85 | 0.93 | 1.00 | — |
| 5 factors | 1.00 | 1.00 | 0.94 | 1.00 |
| Drop each measure in turn | 0.92–1.00 | 0.97–1.00 | 0.88–1.00 | 0.89–1.00 |
| Swap DSI → embedding distance; new pairs → pair PMI | 1.00 | 0.94–1.00 | 0.99–1.00 | 0.99–1.00 |
| Swap disruption → standard CD index (n = 132,521) | 0.99 | 0.99 | **0.83** | 0.93 |
| Drop Fang F/G (no ≥5-citation filter; n = 179,289) | 1.00 | 1.00 | **0.63** | **0.77** |
| Remove the effect of # distinct concepts | 1.00 | 1.00 | 1.00 | 1.00 |
| 200 bootstrap resamples (minimum) | 1.00 | 1.00 | 1.00 | 1.00 |

\* In core ML venues (n = 10,236), selection and consolidation partly merge: citations load 0.55 on selection
there, against 0.13–0.31 elsewhere.

What each claim looks like under these checks:

- **Eras.** Fitting the 1990s, the 2000s and the two halves of the 2010s separately gives the same four factors
  (congruence 0.96–1.00), with exactly four eigenvalues above 1 in each. The structure is not a feature of
  the deep-learning decade. The 1990s rest on 3,523 papers and have coarse selection scores (Methods), so
  they confirm the structure but say little about levels. Appendix C tracks the structure in finer periods.
- **Selection and variation** are stable everywhere except when selection merges with consolidation: three
  factors, and to a lesser extent core ML venues. Variation drops to 0.83 on raw values, where the skewed
  new-pair share dominates; ranks are the specification we report.
- **The two retention factors** are each defined by two or three measures, so they are fragile by
  construction. Dropping Generalization lowers dispersal to 0.88; dropping citations or Foundation lowers
  consolidation to 0.89; dropping both Fang & Evans measures leaves too little to define either. With the
  standard CD index dispersal weakens to 0.83, moving toward the single retention factor of the earlier
  version (the Discussion).
- **Independence.** The oblique (promax) rotation estimates the factor correlations rather than fixing them at
  zero: selection–variation −0.08, selection–consolidation 0.20, variation–dispersal 0.11, every other pair
  |r| ≤ 0.09. Selection and variation are close to independent, with a slight trade-off.
- **Landmarks.** Across the 22 method and measure specifications, Adam, VGG, GloVe, Faster R-CNN, ResNet, GCN,
  VAE, Random Forests and BLEU are below the median of variation in 20–22. These checks used an earlier,
  hand-picked list of landmarks. On it, every landmark from 2012 on except
  seq2seq, word2vec and BERT is in the top quartile of selection in all 22; those three are in it in 8, 20 and 20.
  LeNet and LDA are below the median of selection in 21 and 20.
- **What citations see.** Citations load 0.65–0.94 on consolidation in most specifications (0.54 with raw
  values or without the Fang & Evans measures). Their loading on variation is at most 0.31 (raw values) and
  otherwise at most 0.19. Their loading on selection is 0.13–0.38, except 0.55 in core ML venues and 0.67 with
  three factors, where selection and consolidation merge. It has risen over time: 0.13–0.18 in the 1990s, 2000s
  and 2010–14, and 0.31 in 2015–19 (Appendix C). Citations therefore carry little information about variation and some about
  selection, more so recently.
- **Corpus.** 84,402 of the 121,823 papers appear outside the main CV, NLP, speech and ML venues: arXiv-only,
  AAAI and IJCAI, and journals across the sciences (PLOS, physics, biology). The structure in that group is
  identical (all congruences 1.00). Appendix D breaks the sample down by field.

**Gap-openers.** Gap-openers (Kedrick et al.) differ from ordinary papers ("neither" class) on Variation, AUC 0.57
[0.54, 0.61], and slightly on Dispersal, 0.54 [0.51, 0.57]. Against papers that also introduced a new concept
pair, no factor separates them (all AUCs 0.50–0.53, every interval includes 0.5). Starting in 1990 raises the
number of gap-openers in the factor sample from 95 to 254. With the 95 from 2010–2019 alone, the Variation AUC
was 0.61; with all 254 it is 0.57, a smaller but better-estimated effect.

### C. Change over time: structure, raw levels and longer selection windows


The factors rank papers within their publication year, so they say nothing about trends by themselves. Here we
fit them separately in six periods (each with at least 3,500 papers) and follow three things: whether the same
factors appear, how the measures and factors relate, and how the raw citation-structure measures moved.

![Structure over time](../../../data/shaky_foundations/figures/factor_trends_v1_structure.png)

*Figure C1. Congruence of the factors fitted within each period with the published factors. The dashed line is
the conventional threshold for "the same factor".*

**The structure is stable.** All four factors reappear in every period (Figure C1). Dispersal and
consolidation stay at 0.98–1.00. Selection and variation dip to 0.94–0.96 in 2000–2009 and to 0.96–0.98 in
2016–19, at or above the threshold for the same factor.

![Raw citation measures by year](../../../data/shaky_foundations/figures/factor_trends_v1_raw.png)

*Figure C2. Yearly mean of the raw citation-structure measures in the factor sample, with 95% intervals.*

**Raw levels** (Figure C2) need more care, because they move with the corpus as well as with science.
Generalization fell from 0.29 of citers in 1990 to 0.16 in 2013, then rose to 0.21 by 2018: the recent rise
matches Fang & Evans's finding that generalization is increasing across science. Foundation fell from about
0.19 to 0.12, most steeply in 2018–19, which may partly reflect citations to recent papers still accumulating.
Disruption (without n_k) fell from about −0.4 to −0.67 by 2010 and has been flat since. Because it counts only citers
inside the corpus, and the corpus fills in over time, more of a paper's citers share its references in later
years; this trend is the least interpretable. Standard CD rises toward zero only because the term n_k grows
with the corpus (Methods).

**Longer selection windows.** Selection is measured over the five years after publication. For papers up to
2015 we recomputed the three selection measures over 10 years, and for papers up to 2005 over 20 years, keeping
the factor-score weights fixed:

| | 5-year window | 10-year window | 20-year window |
|---|---|---|---|
| Rank agreement with the 5-year score (Spearman) | — | 0.84 (1990–2015) | 0.44 (1990–2005) |
| Notable papers of the 1990s high on selection | 26% | 35% | 59% |
| Notable papers of the 2000s high on selection | 61% (2000–05: 56%) | 68% | 62% (2000–05) |
| Notable papers of 2010–15 high on selection | 75% | 73% | — |
| LeNet (1998) | 0.22–0.24 | 0.11 | 0.78 |
| Neural probabilistic language model (2000) | 0.81–0.82 | 0.89 | 0.99 |
| LDA (2003) | 0.19–0.21 | 0.40 | 0.20 |
| HOG (2005) | 0.45–0.46 | 0.64 | 0.67 |

*Percentiles are within the papers that have the longer window (1990–2015 or 1990–2005), so the 5-year column
shows the range across the two samples. "Notable" is the top 1% of 2025 citations in the publication year.*

![Selection with a 20-year window](../../../data/shaky_foundations/figures/selection_window_20y_v1_landmarks.png)

*Figure C3. Selection percentile of the pre-2006 papers on an earlier, hand-picked list of landmarks, with a 5-year (hollow) and a 20-year (filled)
window, among papers published 1990–2005.*

The longer windows close most of the gap between eras. With 20 years, 59% of the notable papers of the 1990s are
high on selection, against 26% with five years, close to the 61–75% of later decades. LeNet is the clearest
case: its ideas were not taken up within 10 years, during the decline of neural-network research, and are in the
top quarter once the window reaches the revival after 2012. Bengio's neural language model rises to the 99th
percentile. Not every paper rises: Random Forests (0.73 → 0.57), SIFT and Bagging fall with the longer window;
their ideas were taken up early, and less than others' over the longer run. LDA rises only to the 40th
percentile with 10 years and is back at the 20th with 20, so its low selection is not delayed uptake. Selection over five years therefore describes early uptake; for the earliest
papers in particular, a longer window changes who counts as selected.

### D. Differences between fields


We labelled each paper with its OpenAlex primary-topic field (99.5% coverage) and repeated the analysis
within every field, and every Computer Science subfield, with at least 1,500 papers: 9 fields and 7 subfields.
Measures were re-ranked within field × year. Computer Science holds 65% of the sample (78,817 papers); the
other fields hold 1,884–8,199 each, so a correlation there has a sampling error of about ±0.02.

**The structure is shared.** Parallel analysis keeps four factors in every group except computer networks
(five), and every factor reappears with congruence of at least 0.84 (Figure D1). The weakest recoveries are
selection and variation in physics and the life sciences (0.93–0.97) and consolidation in the more mathematical
groups (0.84 in computational theory, 0.91–0.92 in signal processing and mathematics).

![Recovery by field](../../../data/shaky_foundations/figures/factor_heterogeneity_v2_recovery.png)

*Figure D1. Congruence of each global factor with its best match inside each field (top block) and Computer
Science subfield (bottom block); n and the number of factors parallel analysis keeps (k) are on the left.*

**How the factors relate differs.** The same four dimensions are present everywhere, but their relations to each
other and to citations vary (table and Fig. 5 in the main text). Four differences stand out:

1. **Citations track selection except in the life sciences.** Selection correlates with citations at
   0.35–0.36 in computer science and decision sciences and 0.18–0.22 in engineering, physics, mathematics and
   the social sciences, but at −0.12 to 0.06 in biochemistry, medicine and neuroscience. There, the citation
   record tells you almost nothing about whether a paper's ideas spread.
2. **Novelty is rewarded with citations in physics and mathematics.** Variation correlates with citations at
   0.22 in physics and 0.12 in mathematics, about zero in computer science and the life sciences, and
   negatively in computer vision (−0.10) and graphics (−0.12).
3. **The variation–selection trade-off is a computing pattern.** Selection and variation correlate at −0.21 in
   computer vision and graphics, −0.16 in decision sciences and −0.10 to −0.13 in AI and computer science
   overall, but at about zero (−0.03 to 0.01) in physics and the life sciences. In computer vision, the papers the
   field converges on tend to be the less unusual ones.
4. **Novel papers travel further outside computing.** Variation and dispersal correlate at 0.19–0.30 in
   medicine, physics and neuroscience, against 0.07–0.13 in AI and computer vision: in those fields an unusual
   paper tends to be used away from its lineage.

One relation holds everywhere: the blind-variation signature. Papers with more new concept pairs see a smaller
share of them adopted (new pairs vs prescience −0.25 to −0.42), most strongly in medicine.

**Change within fields.** Five fields have at least 800 papers both before and after 2010, which lets us ask
whether the changes of Appendix C happened everywhere or only in computing (Figure D2):

- The **blind-variation signature strengthened in every field**, from −0.09 to −0.20 before 2010 to −0.31 to
  −0.42 after. Because it is universal, part of it may come from the measures gaining resolution as more
  papers have atoms (Appendix C) rather than from a change in science.
- **Citations came to track selection in computing and engineering only**: citations ~ adoption rose from
  0.19 to 0.35 in Computer Science and from 0.15 to 0.24 in engineering, stayed flat in mathematics (0.24) and
  physics (0.17 → 0.19), and fell from 0.13 to −0.03 in biochemistry.
- **Selection turned against novelty in computing and mathematics**: the selection–variation factor
  correlation moved from +0.02 to −0.17 in Computer Science and from +0.11 to −0.04 in mathematics, and stayed
  near zero in physics and biochemistry.

The changes that resolution cannot explain (Appendix C) are therefore specific to computing and its
neighbours, which fits a shift driven by deep learning rather than by the corpus.

![Fields across eras](../../../data/shaky_foundations/figures/factor_trends_v1_fields_eras.png)

*Figure D2. Four relations in each field with at least 800 papers in both eras, before 2010 (hollow) and from
2010 (filled). Fields are re-ranked within field × year and the factors refitted within each field and era.*

**Levels.** On the global factors, fields also differ in their average position (Figure D3): for example,
computer vision is above average on selection (0.61) and below on dispersal (0.44); medicine is above
average on selection and variation (0.61, 0.62) but low on consolidation (0.35). These levels need care. The
concept space was fit mostly on computer-science atoms, and every citation measure counts only citers inside an
AI corpus, so a medical paper's citations here are citations from AI-for-medicine work. The within-field
structure above does not depend on these levels, because each field is re-ranked on its own.

![Levels by field](../../../data/shaky_foundations/figures/factor_heterogeneity_v2_levels.png)

*Figure D3. Mean percentile of each field's papers on the global factors (0.5 = sample average), with bootstrap
95% intervals.*

**Caveat.** These are AI-related papers in each field, not each field as a whole. The comparison says how the
structure of creativity measures differs among AI papers published in, say, medicine versus computer vision.
Replicating with full-field corpora is the natural next step (Appendix I).

### E. Case studies: notable papers across the factor space


To see what each region of the space holds, we took the 1,219 papers in the top 1% of 2025 citations for their
publication year (OpenAlex counts) and placed each by its percentile on variation, selection and dispersal:
high (≥ 0.67), low (≤ 0.33) or middle. Consolidation is left out because 94% of these papers are high on it;
citation volume is one of its two measures.

Being highly cited says a lot about selection and nothing about variation or dispersal: 68% of these papers
are high on selection and only 9% low, while their median variation and dispersal percentiles are 0.53 and
0.52. The share high on selection is lower before 2010 (56% of 227) than after (70% of 992; Results and Appendix C). The
table lists the most-cited papers in each of the eight regions where all three factors are high or low
(n = number of notable papers in the region).

| Variation | Selection | Dispersal | n | Most-cited examples | Reading |
|---|---|---|---|---|---|
| high | high | high | 69 | BatchNorm; word2vec; Bahdanau attention; TensorFlow; CNNs for sentence classification; Caffe | new combinations, adopted, and carried away from their origins |
| high | high | low | 58 | ImageNet Large Scale Visual Recognition Challenge; R-CNN; T5; CycleGAN; SegNet; Cityscapes | new combinations, adopted, and used together with the work they built on |
| low | high | high | 66 | Adam; Random Forests; GloVe; VAE; GCN; BLEU | simple combinations the field converged on and carried widely |
| low | high | low | 64 | DenseNet; Fully Convolutional Networks; Feature Pyramid Networks; PSPNet; ResNeXt; C3D | refinements inside a line of work that the field adopted: exemplars of normal science |
| high | low | high | 19 | Kohavi's cross-validation study (1995); Optuna; Stanford CoreNLP; NLTK; ReLU for classification (2018); ViennaRNA 2.0 | software, tools and methods studies, cited for use in unrelated work, whose concept combinations did not spread |
| high | low | low | 8 | Stereotype content model (2002); graph cuts for energy minimization (1999); iterative thresholding for sparse inverse problems (2003); min-cut/max-flow comparison (2004); RELION-3 | specialised methods used inside their own communities; the pre-2010 ones are among the papers whose selection the five-year window may miss |
| low | low | high | 10 | I-TASSER; Gene Ontology resource; RAST; Ruder's overview of multi-task learning; unlexicalized parsing (2003); GENCODE | reference resources and surveys, cited widely as background |
| low | low | low | 7 | Schaefer cortical parcellation; SiamRPN tracking; Planck 2015 results; OQMD; GrimAge | resources and results used within one community |

Three patterns stand out. The four high-selection regions are almost equally full, so among the most-cited
papers, variation and dispersal vary independently of each other and of selection. The low-selection
regions hold few papers, and almost all of them are tools, resources and surveys. These are cited because
people use them, not because the field takes up their ideas, which is the distinction between citations and
selection that the factors draw. The exceptions are a handful of pre-2010 methods papers (graph cuts, iterative
thresholding), the same group as LeNet and LDA in Results. Finally, papers differ sharply on dispersal
within deep learning: the detection and segmentation architectures (R-CNN, DenseNet, FPN) are used together with
their predecessors, while training methods and representations (Adam, GloVe, VAE, BatchNorm) travel without
them. Adam, matched to its Fang & Evans record only after the all-ID join (Methods), is the most-cited paper of
the low-variation, high-selection, high-dispersal region: a simple combination of existing ideas that the field
adopted and used far from its lineage.

**All landmark papers in the factor sample** (the most-cited 0.01% of corpus papers in each year, 1990–2019):

| Paper | Year | Citations to 2025 | Selection (F1) | Variation (F2) | Dispersal (F3) | Consolidation (F4) |
|---|---|---|---|---|---|---|
| Basic local alignment search tool | 1990 | 103,474 | 0.02 | 0.36 | 0.69 | 0.99 |
| Technical Note Q-Learning | 1992 | 16,491 | 0.96 | 0.54 | 0.60 | 0.83 |
| Controlling the False Discovery Rate: A Practical and Powerful Approach… | 1995 | 108,949 | 0.05 | 0.41 | 0.91 | 0.54 |
| Regression Shrinkage and Selection Via the Lasso | 1996 | 54,955 | 0.08 | 0.80 | 0.58 | 0.84 |
| Gradient-based learning applied to document recognition | 1998 | 65,491 | 0.23 | 0.67 | 0.39 | 0.84 |
| Nonlinear Dimensionality Reduction by Locally Linear Embedding | 2000 | 15,885 | 0.97 | 0.50 | 0.84 | 0.97 |
| Greedy function approximation: A gradient boosting machine. | 2001 | 31,184 | 0.23 | 0.58 | 0.42 | 0.91 |
| Random Forests | 2001 | 137,509 | 0.71 | 0.18 | 0.83 | 0.86 |
| Bleu: a Method for Automatic Evaluation of Machine Translation | 2002 | 31,010 | 0.88 | 0.30 | 0.92 | 0.99 |
| SMOTE: Synthetic Minority Over-sampling Technique | 2002 | 33,611 | 0.91 | 0.52 | 0.40 | 0.92 |
| A fast and elitist multiobjective genetic algorithm: NSGA-II | 2002 | 49,722 | 0.93 | 0.32 | 0.57 | 0.91 |
| Latent Dirichlet Allocation | 2003 | 44,248 | 0.21 | 0.93 | 0.50 | 1.00 |
| Distinctive Image Features from Scale-Invariant Keypoints | 2004 | 59,095 | 0.54 | 0.37 | 0.58 | 1.00 |
| Histograms of Oriented Gradients for Human Detection | 2005 | 36,927 | 0.44 | 0.58 | 0.66 | 1.00 |
| Robust uncertainty principles: exact signal reconstruction from highly i… | 2006 | 16,291 | 0.94 | 0.36 | 0.43 | 1.00 |
| A Tutorial on Spectral Clustering | 2007 | 11,586 | 0.48 | 0.19 | 0.57 | 0.91 |
| Canonical sampling through velocity-rescaling | 2008 | 16,670 | 0.10 | 0.20 | 0.63 | 0.90 |
| Speeded-Up Robust Features (SURF) | 2008 | 15,064 | 0.90 | 0.38 | 0.53 | 0.78 |
| A Fast Iterative Shrinkage-Thresholding Algorithm for Linear Inverse Pro… | 2009 | 12,830 | 0.98 | 0.58 | 0.66 | 0.98 |
| The Pascal Visual Object Classes (VOC) Challenge | 2010 | 20,821 | 0.82 | 0.84 | 0.49 | 0.98 |
| Understanding the difficulty of training deep feedforward neural networks | 2010 | 22,189 | 0.96 | 0.25 | 0.83 | 0.94 |
| Rectified Linear Units Improve Restricted Boltzmann Machines | 2010 | 19,735 | 0.52 | 0.87 | 0.75 | 1.00 |
| The NumPy array: a structure for efficient numerical computation | 2011 | 11,432 | 0.62 | 0.18 | 0.99 | 0.92 |
| Scikit-learn: Machine Learning in Python | 2011 | 70,085 | 0.65 | 0.72 | 0.96 | 0.88 |
| ImageNet Classification with Deep Convolutional Neural Networks | 2012 | 136,083 | 0.97 | 0.84 | 0.60 | 0.99 |
| Signatures of mutational processes in human cancer | 2013 | 9,803 | 0.24 | 0.14 | 0.48 | 1.00 |
| Playing Atari with Deep Reinforcement Learning | 2013 | 15,858 | 0.91 | 0.65 | 0.84 | 0.97 |
| Speech Recognition with Deep Recurrent Neural Networks | 2013 | 10,471 | 0.98 | 0.28 | 0.77 | 0.97 |
| Distributed Representations of Words and Phrases and their Compositionality | 2013 | 36,937 | 0.83 | 0.71 | 0.85 | 0.99 |
| The global distribution and burden of dengue | 2013 | 10,620 | 0.93 | 0.29 | 0.80 | 0.92 |
| Auto-Encoding Variational Bayes | 2014 | 38,297 | 0.96 | 0.26 | 0.88 | 0.99 |
| Very Deep Convolutional Networks for Large-Scale Image Recognition | 2014 | 125,603 | 0.97 | 0.11 | 0.62 | 1.00 |
| Generative Adversarial Nets | 2014 | 60,310 | 0.99 | 0.53 | 0.67 | 0.98 |
| ImageNet Large Scale Visual Recognition Challenge | 2014 | 45,077 | 0.95 | 0.76 | 0.25 | 0.99 |
| Glove: Global Vectors for Word Representation | 2014 | 39,773 | 0.91 | 0.17 | 0.79 | 0.99 |
| Fast R-CNN | 2015 | 34,152 | 0.73 | 0.72 | 0.34 | 1.00 |
| Adam: A Method for Stochastic Optimization | 2015 | 187,610 | 0.98 | 0.08 | 0.94 | 0.98 |
| Batch Normalization: Accelerating Deep Network Training by Reducing Inte… | 2015 | 41,817 | 0.95 | 0.68 | 0.81 | 0.98 |
| Faster R-CNN: Towards Real-Time Object Detection with Region Proposal Ne… | 2015 | 72,464 | 0.97 | 0.20 | 0.34 | 0.98 |
| Going deeper with convolutions | 2015 | 55,268 | 0.97 | 0.78 | 0.64 | 0.99 |
| Why Should I Trust You?: Explaining the Predictions of Any Classifier | 2016 | 25,729 | 0.96 | 0.61 | 0.53 | 0.95 |
| TensorFlow: A system for large-scale machine learning | 2016 | 21,564 | 0.88 | 0.76 | 0.69 | 0.80 |
| Rethinking the Inception Architecture for Computer Vision | 2016 | 36,261 | 0.96 | 0.63 | 0.73 | 0.98 |
| Deep Residual Learning for Image Recognition | 2016 | 260,982 | 0.96 | 0.30 | 0.35 | 1.00 |
| You Only Look Once: Unified, Real-Time Object Detection | 2016 | 56,471 | 0.75 | 0.34 | 0.62 | 0.66 |
| Fully Convolutional Networks for Semantic Segmentation | 2017 | 49,769 | 0.95 | 0.12 | 0.13 | 0.98 |
| Feature Pyramid Networks for Object Detection | 2017 | 31,684 | 0.85 | 0.15 | 0.20 | 0.99 |
| Fixing Weight Decay Regularization in Adam | 2017 | 27,144 | 0.97 | 0.10 | 0.89 | 0.82 |
| Semi-Supervised Classification with Graph Convolutional Networks | 2017 | 36,500 | 0.96 | 0.28 | 0.74 | 0.97 |
| A Unified Approach to Interpreting Model Predictions | 2017 | 34,317 | 0.91 | 0.52 | 0.93 | 0.83 |
| Focal Loss for Dense Object Detection | 2017 | 38,551 | 0.91 | 0.53 | 0.49 | 0.96 |
| MobileNets: Efficient Convolutional Neural Networks for Mobile Vision Ap… | 2017 | 29,913 | 0.88 | 0.27 | 0.49 | 0.97 |
| Densely Connected Convolutional Networks | 2017 | 52,088 | 0.95 | 0.19 | 0.30 | 0.98 |
| YOLOv3: An Incremental Improvement | 2018 | 31,980 | 0.57 | 0.63 | 0.91 | 0.95 |
| Squeeze-and-Excitation Networks | 2018 | 42,867 | 0.84 | 0.36 | 0.24 | 0.99 |
| OpenPose: Realtime Multi-Person 2D Pose Estimation using Part Affinity F… | 2018 | 13,350 | 0.78 | 0.20 | 0.51 | 0.99 |
| Graph Attention Networks | 2018 | 22,967 | 0.99 | 0.22 | 0.55 | 0.85 |
| MobileNetV2: Inverted Residuals and Linear Bottlenecks | 2018 | 30,279 | 0.49 | 0.54 | 0.36 | 0.98 |
| The Unreasonable Effectiveness of Deep Features as a Perceptual Metric | 2018 | 16,940 | 0.79 | 0.13 | 0.34 | 1.00 |
| Deep Contextualized Word Representations | 2018 | 14,867 | 0.66 | 0.20 | 0.52 | 0.95 |
| DistilBERT, a distilled version of BERT: smaller, faster, cheaper and li… | 2019 | 10,883 | 0.96 | 0.47 | 0.87 | 0.92 |
| Exploring the limits of transfer learning with a unified text-to-text tr… | 2019 | 26,109 | 0.94 | 0.96 | 0.10 | 0.80 |
| RoBERTa: A Robustly Optimized BERT Pretraining Approach | 2019 | 34,406 | 0.63 | 0.79 | 0.51 | 1.00 |
| Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks | 2019 | 15,804 | 0.65 | 0.06 | 0.81 | 0.96 |
| BERT: Pre-training of Deep Bidirectional Transformers for Language Under… | 2019 | 130,521 | 0.80 | 0.75 | 0.60 | 1.00 |
| EfficientNet: Rethinking Model Scaling for Convolutional Neural Networks | 2019 | 25,969 | 0.82 | 0.46 | 0.33 | 0.70 |

### F. What highly cited high-dispersal papers displaced


The disruption index, part of dispersal, is often read as a sign that a paper overturned its predecessors, so we
asked what each high-dispersal paper displaced: which of its references lost their audience once it appeared. For each focal paper (year $T$) and
each of its references inside the corpus, we counted the papers citing the reference in the five years before
$T$ and the five years after, and compared that change with the median change, over the same years, for all
corpus papers published in the same year as the reference with a similar earlier citation count. That
comparison removes ageing and corpus growth. A reference counts as **displaced** if it had at least 10 citers
before, shared at least 3 citers with the focal paper after, and grew at least 26% less than expected (0.3 log
units). We ran this for the 24 papers on an earlier, hand-picked list of landmarks and the 20 most-cited other notable
papers high on dispersal
(44 papers; 476 references with an established audience).

**Mostly, nothing was displaced.** The references of high-dispersal papers *gained* audience after them:
for the median high-dispersal paper, a typical reference ended up with 3.7 times as many later citers as
expected (+1.31 log units), against 1.9 times (+0.62) for the lower-dispersal papers. Only 5 of the 32 high-dispersal papers have any displaced reference, against 4 of the
12 others. Adam, word2vec, GloVe, BatchNorm, GCN, VAE, Random Forests, PPO and Glorot & Bengio have none: the
work they built on (AdaGrad for Adam, for example) kept growing after them, faster than comparable papers.

What these papers' scores reflect is that their users cite them *without* their lineage. For the median
reference, 97% of the focal paper's later citers do not cite it, at every level of dispersal. Adam is cited by
people training networks, not by people studying optimisers. So the factor measures **detachment** from a
lineage (a paper used as a self-contained tool or idea, far from its origins), not the **replacement** of that
lineage.

**Where replacement does show, it marks a change of approach, and it is not specific to high dispersal.**
The clearest cases (Figure F1):

| Paper | Dispersal | Reference it eclipsed | Reference's citations after vs expected |
|---|---|---|---|
| Bahdanau attention (2015) | 0.81 | Statistical phrase-based translation (Koehn et al. 2003) | −35% vs +10% |
| TensorFlow (2016) | 0.84 | Large-scale unsupervised feature learning on DistBelief (Le et al. 2012) | −6% vs +258% |
| TensorFlow (2016) | 0.69 | MapReduce for machine learning on multicore (2006) | −69% vs −24% |
| Sentence-BERT (2019) | 0.81 | Skip-Thought vectors (2015); sentence representations from unlabelled data (2016) | +6% vs +70%; +19% vs +95% |
| BERT (2019) | 0.60 | Word representations for semi-supervised learning (Turian et al. 2010) | −83% vs −42% |
| HOG (2005) | 0.66 | Shape contexts ("Matching shapes", 2002) | −11% vs +124% |
| ResNet (2016) | 0.35 | Evaluation of hand-crafted feature encodings ("The devil is in the details", 2011) | −72% vs +43% |

Each is a field switching approach: neural for phrase-based translation, a general framework for its
in-house predecessor, contextual for static word representations, gradient histograms for shape contexts, deep
features for hand-crafted encodings. ResNet is low on dispersal and BERT in the middle, yet both eclipsed a
predecessor. In this sample, replacing a lineage and being used apart from it are different things, and the
dispersal factor measures the second.

![Eclipsed references](../../../data/shaky_foundations/figures/displaced_references_v1_eclipse.png)

*Figure F1. The six clearest eclipses: yearly citations (per corpus paper) of the focal paper (blue) and the
reference whose audience fell furthest short of expected (orange), each scaled to its own peak. The grey line
marks the focal paper's year.*

**Caveats.** Only references inside the corpus have a citation history here, so papers whose sources lie mostly
outside it (BLEU, LLE, Bagging, the neural language model, and statistics and biology papers) cannot be
examined. The expected growth is corpus-wide, not field-specific, so references in fast-growing areas such as
deep learning look better than they should; this inflates the growth of all references, but it would not on its
own make high-dispersal papers' references grow *more* than others'. A decline after the focal paper is an
association: other papers may have drawn the reference's audience away too. Taken together, this suggests
that F3 means what the Discussion says, a paper retained *without* its lineage, and not the stronger reading of a
paper that *replaces* its lineage. Earlier versions called this factor "displacement", which invited that
stronger reading; we now call it dispersal. Replacement needs a direct measure, like the one here (the
Discussion).

### G. Factor profiles in full


![Team and venue](../../../data/shaky_foundations/figures/factor_profiles_v1_team.png)

*Figure G1.* **Dispersal goes with newcomers and consolidation with experienced teams.** Year-adjusted mean of each
property by decile of each factor: **a**, number of authors (log); **b**, authors' mean years since their first
corpus paper; **c**, authors' mean number of earlier corpus papers (log 1+); **d**, share of papers with an author
new to the corpus; **e**, share of conference papers; **f**, share with an arXiv preprint. n = 121,823 papers.
Shading, 95% confidence intervals.

![References](../../../data/shaky_foundations/figures/factor_profiles_v1_references.png)

*Figure G2.* **Selection goes with building on young, growing work.** Properties of each paper's in-corpus references:
**a**, median age; **b**, share at least ten years old; **c**, median number of earlier citers (log 1+); **d**,
number of topics, compared with papers with as many references; **e**, share sharing an author with the paper;
**f**, share of the paper's references that are in the corpus; **g**, share of established references whose
citers fell in the following five years. n = 117,458 papers with an in-corpus reference (d, 107,167 with topics; g, 103,209
with a testable reference). Shading, 95% confidence intervals.

![Citing papers](../../../data/shaky_foundations/figures/factor_profiles_v1_citers.png)

*Figure G3.* **Dispersal draws citers from other topics and fewer self-citations.** Properties of the papers citing each
paper in the five years after publication: **a**, median long-run citations (log 1+); **b**, share in the top 10%
of their year; **c**, share sharing an author with the paper; **d**, share whose main topic differs from the
paper's; **e**, number of topics, compared with papers with as many citers (c–e are compared within bins of the
number of citers). n = 120,725 papers with a citer (d, e: 106,706 with topics). Shading, 95% confidence
intervals.

![Citation timing](../../../data/shaky_foundations/figures/factor_profiles_v1_dynamics.png)

*Figure G4.* **Consolidating papers peak early; the others later.** Citation timing over the first ten years after
publication, for papers published by 2015 with at least five citations in that period: **a**, share of
citations in years 0–2; **b**, share in years 5–9; **c**, year of peak citations; **d**, citations by 2025 as a
within-year percentile (all papers; largely built into consolidation, which loads on five-year citations).
n = 45,605 papers (d, 121,823). Shading, 95% confidence intervals.

![Content and novelty](../../../data/shaky_foundations/figures/factor_profiles_v1_content.png)

*Figure G5.* **Independent novelty measures confirm variation.** **a**, Atypicality of the paper's concept pairs (minus the
10th-percentile pointwise mutual information); **b**, number of distinct concepts (log); **c**, strongest
transfer of an established mechanism to a far problem; **d**, share of the paper's mechanisms new to the corpus;
**e**, share of papers that eclipsed a reference (Results). n = 121,823 papers (c, 96,759 and d, 97,113 with scored
mechanisms). Shading, 95% confidence intervals.

![Fields](../../../data/shaky_foundations/figures/factor_profiles_v1_fields.png)

*Figure G6.* **Dispersal is rarer in physics and neuroscience; consolidation is concentrated in computer science.** Share
of papers in each OpenAlex field by decile of each factor: **a**, computer science; **b**, engineering; **c**,
physics and astronomy; **d**, mathematics; **e**, biochemistry, genetics and molecular biology; **f**,
neuroscience; **g**, medicine; **h**, social sciences. n = 121,219 papers with a field. Shading, 95% confidence

### H. Relation to Kuhn's phases and to the plasticity–stability analogy


Schapiro, Black & Varshney (2025) frame transformational creativity with Kuhn's three phases: **normal science**
(puzzle-solving inside a paradigm, "not to produce major novelties"), **anomaly and extraordinary science** (a
"loosening of existing rules" once anomalies accumulate) and **revolution** (a reconfiguration of the
constraints that governed inquiry). Their account is theoretical and graph-based; it defines no bibliometric
measures. The mapping below is therefore our own operationalisation, as paper-level signatures:

| Kuhn phase | Factor signature | Reading | Examples among the most-cited papers (Appendix E) |
|---|---|---|---|
| Normal science | low variation, low dispersal | familiar combinations, used together with the work they build on | if selected, an *exemplar* in Kuhn's sense: DenseNet, FPN, PSPNet, ResNeXt |
| Extraordinary science | high variation, low selection | many new combinations tried, few adopted | rare among highly cited papers (51 of 1,219): mostly software and tools (Optuna, CoreNLP, NLTK, BEAST) whose concept combinations did not spread, and a few pre-2010 methods (graph cuts, iterative thresholding) |
| Revolution | high selection, high dispersal | the field converges on the paper's ideas and stops citing what came before it | Adam, word2vec, GloVe, VAE, GCN, PPO; earlier, Random Forests, BLEU, Bagging, LLE |

The revolution row is the weakest of the three. It was drawn before the replacement analysis (Appendix F),
which found that dispersal marks a paper used apart from its lineage, not one that replaced it; a direct
measure of replacement, such as the eclipses in Results, may fit a revolution better. Two observations follow.
First, revolutions in this sense need not be novel combinations. Of the 214
most-cited papers with the revolution signature, 66 are in the bottom third of variation and 69 in the top
third. That fits Kuhn's view of revolutions as re-gestalts of existing elements as much as new parts. Second, Kuhn's phases describe fields over time, while our factors
describe papers ranked within their year, which removes time trends. Testing the phases as phases needs
field-year series of the raw measures: extraordinary science should show rising variation with falling
selection, and a revolution a burst of dispersal concentrated on a few highly selected papers. Appendix C
takes a first step, tracking how the factors' relations changed across three decades of AI.

At the 11/20 meeting we discussed whether creativity metrics hide a higher-order structure like the plasticity
and stability meta-traits above the Big Five. The factors suggest a process structure instead of two traits:
- Variation resembles plasticity, or exploration.
- Consolidation resembles stability: a community settles around the work.
- Selection is the link between them. It is the step that existing citation metrics miss, and that only
  forward-looking content measures reveal.
- Dispersal has no counterpart in the two-trait picture. It is retention by travel rather than by
  settlement: the idea is used away from where it came from.

### I. Detailed limitations and next steps


- **Hindsight.** Selection measures are realised outcomes (5-year windows), not predictions, so they describe
  papers rather than forecast them. A predicted-emergence variant, using only pre-publication concept trends,
  would match Lockhart et al.'s definition. The frozen concept layer was fit on atoms up to 2014, so for papers
  before 2015 its boundaries also reflect later work.
- **Five-year windows.** Ideas taken up more than five years after publication count as not selected. A 20-year
  window moves LeNet from the 22nd to the 78th percentile and raises the share of 1990s notable papers high on
  selection from 26% to 59% (Appendix C), so the five-year scores understate slow selection, mostly for older
  papers. Longer windows cannot be computed for recent papers, so selection is not fully comparable across eras.
- **Thin early corpus.** Before 2010 only 14–21% of corpus papers have atoms, and the 1990s contribute 3,523
  papers. The factors recur there, but forward measures are coarse and the early sample over-represents papers
  whose text was available.
- **Measure choice shapes the factors.** The two variation measures are both atom-based, and prescience and
  adoption share part of their definition. Dropping or swapping any one measure leaves the structure intact
  (Appendix B), but every variation measure we have is atom-based, so a citation-based novelty measure is
  still the real test.
- **Atoms are the papers' own vocabulary.** Influential papers help define the concepts their successors use,
  which can inflate their selection scores.
- **Sample.** One corpus (AI papers, including AI applied in other sciences); papers with atoms, which
  over-represents open-access work. Dropping the ≥ 5-citation requirement of the Fang & Evans
  measures does not change selection or variation. Disruption counts only citers in the corpus, so papers with
  no citers in the corpus (8% of those with Fang & Evans indices) drop out.
- **Thin retention factors.** Consolidation and dispersal rest on two or three measures each, so they are
  less stable than selection and variation, and they depend on which disruption index is used (Appendix B).
- **Missing dimension.** Gap closing (Luo & Evans) awaits data. Gap opening rests on 254 papers in the
  factor sample, out of Kedrick et al.'s 289,026 across science.
- **Interpretation.** The variation / selection / retention reading is ours and exploratory. The factor
  structure is the finding; the names are a hypothesis.

**Next steps.**

1. Add a citation-based novelty-at-publication measure, to fill the empty cell and test the layout.
2. Replicate in other disciplines, with corpora built the same way.
3. Build predicted (pre-publication) versions of selection, to turn the taxonomy into a forecasting tool.
4. Add gap closing when Luo & Evans's labels arrive.
5. Test Kuhn's phases as phases (the Discussion): field-year series of the raw measures, looking for rising
   variation with falling selection before bursts of dispersal. Appendix C gives the corpus-wide series
   and Appendix D two eras per field; finer field-year series are the next step.
6. Measure replacement directly (Appendix F) with a field-matched baseline, and test it against Kuhn's
   revolutions (Appendix H).
7. Recover COCO and U-Net, whose Fang & Evans records sit under OpenAlex IDs that hold almost none of their
   citations; this needs a merge of OpenAlex records, not a looser join.

### J. Version history

Shaky-foundations track, exploratory analysis for the cross-lab project "Alien space of science meets
combinatorial/transformational creativity" (Paper 1, empirical taxonomy). Earlier title: "Bridging Cognitive
Science and the Science of Science: Blind Variation and Selective Retention Explains Scientific Creativity
Metrics".

First version 21 November 2026. Updated 4 December 2026: disruption measured without the term that made it track
citation counts, robustness checks, field differences, Kuhn's phases and case studies. Updated 5 December 2026:
window starts in 1990 instead of 2010; Fang & Evans indices matched on all of a paper's OpenAlex records (121,823
papers instead of 97,779); change over time and 10- and 20-year selection windows; table of metrics and their
origins; fields on 1990–2019, with change within fields; 3-D view of the landmarks; what high-dispersal papers
displace; audience comparisons, eclipses and factor profiles; restructured with the core results in the main text; fields promoted to the
main text; the displacement factor renamed dispersal. Updated 6 December 2026: papers high on all four factors; pairwise relations reported as factor and factor–citation correlations only; peer review at ICLR; landmarks defined by rule (the most-cited 0.01% of each year) instead of by hand; dispersal no longer described as the transformational dimension. The 3-D landmark figure, coloured by consolidation, now opens the report as Figure 1.

## Reproduction

Each step reads the previous step's outputs. All are in the shaky-foundations track (`docs/tracks/shaky_foundations/`).

```bash
bash scripts/shaky_foundations/build_measures_v4.sh          # 1990-2019: CD, atom DSI / novelty, Fang F/E/G (all-ID join), Kedrick labels
bash scripts/shaky_foundations/build_prescience_v2.sh        # prescience, adoption, emergence (5-year)
bash scripts/shaky_foundations/build_prescience_10y.sh       # 10-year forward measures (Appendix C)
bash scripts/shaky_foundations/build_prescience_20y.sh       # 20-year forward measures (Appendix C)
bash scripts/shaky_foundations/analyze_relationships_v4.sh   # Appendix A correlations
bash scripts/shaky_foundations/analyze_factors_v6.sh         # parallel analysis, varimax loadings, gap-opener AUCs
bash scripts/shaky_foundations/taxonomy_figures_v5.sh        # Figures 2-3, landmarks (top 0.01% cited per year)
bash scripts/shaky_foundations/factor_robustness_v4.sh       # Appendix B, Figure B1
bash scripts/shaky_foundations/fetch_openalex_fields_v2.sh   # OpenAlex fields, 1990-2019 (resumable)
bash scripts/shaky_foundations/factor_relations.sh           # Figures 4 and 5 (factor and citation correlations)
bash scripts/shaky_foundations/factor_trends.sh              # Figures C1, C2, D2 (needs fields)
bash scripts/shaky_foundations/selection_window.sh           # Appendix C, 10-year window
bash scripts/shaky_foundations/selection_window_20y.sh       # Appendix C, 20-year window, Figure C3
bash scripts/shaky_foundations/factor_case_studies_v3.sh     # Appendix E
bash scripts/shaky_foundations/landmarks_3d_v3.sh            # Figure 1 (static + interactive); needs the two runs above
bash scripts/shaky_foundations/displaced_references.sh       # Appendix F, Figure F1
bash scripts/shaky_foundations/eclipse_scan.sh               # audience and eclipse scans (v2 and v3)
bash scripts/shaky_foundations/eclipse_catalogue.sh          # Figures 8-9, eclipse table
bash scripts/shaky_foundations/eclipse_audience.sh           # Figure 6
bash scripts/shaky_foundations/audience_outcomes.sh          # Figure 7
bash scripts/shaky_foundations/factor_profiles.sh            # Figure 10, Figures G1-G6
bash scripts/shaky_foundations/field_starters.sh             # Figure 11, papers high on all four
bash scripts/shaky_foundations/factor_heterogeneity_v2.sh    # Appendix D, Figures D1, D3

# Peer review track (docs/tracks/peer_review/), Figure 12; needs the ICLR Database in data/peer_review/iclr_database_raw/
bash scripts/peer_review/link_iclr.sh                        # link ICLR 2017-2022 submissions to corpus papers
bash scripts/peer_review/redate_measures.sh                  # recompute measures at first public appearance
bash scripts/peer_review/review_redated.sh                   # regressions, 2022 novelty scores, Figure 12
```

Figures in `data/shaky_foundations/figures/`.


## References

- Boden, M. A. (2004). *The Creative Mind: Myths and Mechanisms*.
- Bornmann, L., Devarakonda, S., Tekles, A. & Chacko, G. (2020). Are disruption index indicators convergently
  valid? The comparison of several indicator variants with assessments by peers. *Quantitative Science Studies*
  1(3). arXiv:1911.08775.
- Campbell, D. T. (1960). Blind variation and selective retention in creative thought as in other knowledge
  processes. *Psychological Review* 67, 380–400.
- Fang, H. & Evans, J. (2025). Generalization and the rise of system-level creativity in science.
  arXiv:2510.03240.
- Funk, R. J. & Owen-Smith, J. (2017). A dynamic network measure of technological change. *Management Science*
  63, 791–817.
- Garfield, E. (1955). Citation indexes for science. *Science* 122, 108–111.
- Huang (2026). Preprint on peer review and disruption at ICLR 2017–2025. arXiv:2607.05401.
- Johnson, D. R. et al. (2023). Divergent semantic integration (DSI): Extracting creativity from narratives with
  distributional semantic modeling. *Behavior Research Methods* 55(7). doi:10.3758/s13428-022-01986-2.
- Kedrick, K. et al. (2026). Opening knowledge gaps drives scientific progress. arXiv:2509.21899.
- Leibel, C. & Bornmann, L. (2024). What do we know about the disruption index in scientometrics? An overview of
  the literature. arXiv:2308.02383.
- Lockhart, J. W., Sourati, J., Shi, F. & Evans, J. (2026). China leads scientific trends; the West launches
  new ones. arXiv:2603.01117.
- Schapiro, S., Black, J. & Varshney, L. R. (2025). Transformational creativity in science: A graphical
  theory. *ICCC 2025*. arXiv:2504.18687.
- Shi, F. & Evans, J. (2023). Surprising combinations of research contents and contexts are related to impact
  and emerge with scientific outsiders from distant disciplines. *Nature Communications* 14.
- Simonton, D. K. (1999). Creativity as blind variation and selective retention: Is the creative process
  Darwinian? *Psychological Inquiry* 10, 309–328.
- Small, H., Boyack, K. W. & Klavans, R. (2014). Identifying emerging topics in science and technology.
  *Research Policy* 43(8).
- Tran, D., Valtchanov, A., Ganapathy, K., Feng, R., Slud, E., Goldblum, M. & Goldstein, T. (2020). An open
  review of OpenReview: A critical analysis of the machine learning conference review process. arXiv:2010.05137.
- Uzzi, B., Mukherjee, S., Stringer, M. & Jones, B. (2013). Atypical combinations and scientific impact.
  *Science* 342, 468–472.
- Wang, J., Veugelers, R. & Stephan, P. (2017). Bias against novelty in science: A cautionary tale for users of
  bibliometric indicators. *Research Policy* 46(8), 1416–1436.
- Wu, L., Wang, D. & Evans, J. A. (2019). Large teams develop and small teams disrupt science and technology.
  *Nature* 566, 378–382.
- Wu, Q. & Yan, Z. (2019). Solo citations, duet citations, and prelude citations: New measures of the disruption
  of academic papers. arXiv:1905.03461.
- Zhang, J., Zhang, H., Deng, Z. & Roth, D. (2022). Investigating fairness disparities in peer review: A language
  model enhanced approach. arXiv:2211.06398. (ICLR Database.)
