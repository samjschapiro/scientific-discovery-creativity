# Scientific creativity metrics measure surprise, convergence, disruption and impact

![The most-cited computer science papers on four dimensions of creativity](../../../data/shaky_foundations/figures/landmarks_3d_v6_landmarks_3d.png)
<!-- embed: ../../../data/shaky_foundations/figures/landmarks_3d_v6_landmarks_3d_embed.html -->

*Figure 1.* **The best-known computer science papers of 2010–2019 on four dimensions of creativity.** Each named
landmark is placed by its percentile on surprise (how unexpected its combination of concepts was to the field a
year before), convergence (whether it closed a gap or loop in the field's concept space) and disruption (height:
whether later work cites it without citing the work it built on), and coloured by impact (citations and a
community building on it). Every named landmark is between the 98.8th and 100th percentile on impact, so the colour
scale covers only the 98th to 100th percentile; darker is higher. Each stem runs down to the surprise–convergence
floor. Grey points are the other 30,338 papers in the top 1% of citations for their year. In the HTML version the
figure is interactive; hovering over a named landmark shows its scores.

## Abstract

The science of science measures creativity with many indicators, such as novelty, disruption, citations and
prescience, but it is unclear whether they measure one thing, several things or the same thing several times.
Here we compute eleven published indicators for 3.26 million computer science papers from 2010–2019 and find that
they measure four distinct things, which we name in terms both the cognitive science of creativity and the
science of science use. **Disruption** is whether later work cites the paper without citing the work it built
on. **Surprise** is how unexpected a paper's combination of concepts was to the field the year before.
**Impact** is whether it is cited and built on. **Convergence** is whether the paper resolved a gap or loop in the
field's concept space, a field-level counterpart of remote-associates problem solving. The four are nearly
independent. Counting first-time concept pairs, the most common novelty measure, adds no dimension of its own; it
is part of surprise. Papers labelled as opening a knowledge gap score low on convergence, the opposite of closing
one. The most-cited papers all have high impact and are mostly surprising, but split on convergence: ResNet, VGG
and Faster R-CNN resolved gaps in the concept space, while batch normalisation, word2vec and Adam did not. Surprise
predicts citations only modestly: papers in the top tenth of surprise are 1.8 times as likely as those in the
bottom tenth to be among the year's most-cited. Read through Evans, Petroff and King's account of science as the
delivery of surprise, these results separate how far a paper moved a field's expectations from whether the field
then took it up.

## Introduction

Studies of scientific creativity use a growing set of indicators. Some read a paper's content at publication,
such as first-time combinations of prior work (Uzzi et al. 2013; Wang, Veugelers & Stephan 2017) or how
unexpected those combinations are to a model of the field (Shi & Evans 2023; Lockhart et al. 2026). Some read
the field's structure, such as whether a paper fills a hole between existing areas (Luo & Evans 2026). Others read
what later work did with the paper, such as the disruption index (Funk & Owen-Smith 2017; Wu, Wang & Evans 2019)
and the Foundation and Generalization shares (Fang & Evans 2025). Each is read as a measure of creativity or
impact, yet they correlate only weakly, and it is unclear what they measure together.

Evans, Petroff and King (2026) give one reason this matters. They argue that a paper's value lies in how far it
moves a field's expectations: only surprises carry information, surprise is always relative to some audience's
prior, and a surprise changes a field only when the field goes along with it. Testing that account needs
measures that separate a paper's surprise from its later uptake, and from citation.

The cognitive science of creativity offers a second frame. It distinguishes divergent thinking, producing ideas
that depart from the expected, scored for originality as statistical rarity (Guilford 1967; Torrance 1974), from
convergent thinking, finding the one idea that resolves a set of constraints, as in the Remote Associates Test
(Mednick 1962). It defines a creative product as both original and valuable (Runco & Jaeger 2012).

Here we compute eleven published indicators for all computer science papers of 2010–2019 in OpenAlex and ask how
many distinct things they measure. We restrict the analysis to established indicators so
that the dimensions do not depend on measures of our own making.

## Results

### Eleven creativity metrics reduce to four dimensions

We ranked each indicator within its publication year and factor-analysed the eleven ranks (Methods). Parallel
analysis keeps four factors (eigenvalues 2.13, 2.02, 1.24 and 1.15, against a shuffled-data threshold of 1.00),
which together explain 59% of the variance (Fig. 2).

![Varimax-rotated loadings](../../../data/shaky_foundations/figures/taxonomy_figures_v8_loadings.png)

*Figure 2.* **Eleven creativity metrics load on four factors.** Varimax-rotated loadings of the eleven
within-year percentile ranks on the four retained factors; bold, |loading| ≥ 0.4. The bottom row gives each
factor's share of the variance. n = 3,256,886 computer science papers, 2010–2019.

A loading is the correlation between a measure and the factor.

| Factor | Variance | Defining loadings | Name | What it captures | Cognitive science | Science of science |
|---|---|---|---|---|---|---|
| F1 | 18% | CD₅ disruption .84, Generalization share .83 vs references −.63, citations −.38 | **Disruption** | Whether later work cites the paper without citing the work it built on, treating it as a starting point rather than one step in a lineage. Long reference lists and many citations push the other way, because they make it likelier that a citer shares a reference. | No direct counterpart; closest is breaking from prior solutions | Disruption (Funk & Owen-Smith 2017; Wu, Wang & Evans 2019) |
| F2 | 18% | surprise .79, prescience .76, new concept pairs .59, emergence .56 | **Surprise** | How unexpected the paper's set of concepts was to a model of the field trained on the year before, and how much less unexpected it was two years later. | Surprise as a criterion of creativity (Boden 2004); originality as rarity in divergent thinking | Surprise under a model of the field (Shi & Evans 2023; Lockhart et al. 2026) |
| F3 | 12% | Foundation share .89, citations .71 | **Impact** | Whether the paper is heavily cited and its citers cite each other more than its sources: later work builds on it, not on what came before. | Value or usefulness, the second half of the standard definition of creativity (Runco & Jaeger 2012) | Citation impact |
| F4 | 11% | loop closing .75, gap closing .70 | **Convergence** | Whether the paper resolved a hole in the field's concept space: a loop of linked concepts with an empty middle, or a gap between clusters. | Convergent thinking; remote association (Mednick 1962) | Convergence of previously separate areas (National Research Council 2014) |

The four are nearly independent. An oblique rotation, which is free to estimate correlations between factors,
finds none larger than 0.17 in size (disruption with impact, −0.17, and with convergence, 0.17); surprise is
uncorrelated with the other three (at most 0.05).

**Divergent and convergent.** Surprise and convergence correspond to the two modes of creative thinking. Surprise
has no target: it scores how far a paper's combination departs from what the field expected, as originality
scores do in divergent-thinking tests. Convergence has a target set by the field before the paper appears. A loop
is a ring of concepts already linked in pairs around an empty middle, and closing it needs one combination that
fits all those links at once, as a remote-associates item needs one word that fits every cue (*cottage, Swiss,
cake → cheese*). Loop closing loads only on convergence (0.75) and not at all on surprise (0.02). Closing a gap
leans toward the divergent mode. A gap is two clusters with nothing between them, and closing it needs only one
link across the distance, which is closer to Mednick's original idea of combining remote elements. It loads
mainly on convergence (0.70) but also on surprise (0.27). New concept pairs load the other way: on surprise (0.59)
and against convergence (−0.28).

The surprise factor combines three measures from one research programme (Lockhart et al. 2026), and two of them
are linked by construction. Prescience is defined as surprise under the model of the year before publication
minus surprise under the model of two years after, so it shares a term with surprise (ρ = 0.57 in this
sample). The factor therefore measures how unexpected a paper was, more than whether the field later followed it.

The disruption factor joins two measures of one idea: the standard disruption index, and Fang and Evans's
Generalization share, which counts citers with no tie to the paper's sources. Neither measures how far the citers
are from the paper's field, so the factor shows that a paper was used apart from its lineage, not that it
travelled far. Part of it is mechanical: a paper with few references and few citers scores high almost by
default.

### Counting new concept pairs adds no dimension

The share of a paper's concept pairs that no earlier paper contains is the most widely used novelty measure. It
forms no factor of its own: it loads on surprise (0.59), and it stays there when five factors are forced (the fifth
factor separates references and citations from the rest). Counting which pairs are new captures part of what
surprise captures, how unexpected the whole combination is given how common each concept is, but not all of it.

### The most-cited papers had high impact and were mostly surprising, but split on convergence

We define landmarks by a rule: the most-cited 0.01% of computer science papers in each publication year by
citations to 2025. This gives 3,151 papers from 2010–2019, of which 2,262 are in the sample; the rest lack one of
the measures.

All 2,262 are above the median on impact (median 98th percentile), and two-thirds are above the median on surprise
(median 67th percentile). They are spread on convergence (median 42nd percentile; 668 in the top third and 939 in
the bottom third), and most are below the median on disruption (median 27th percentile). Among the 32,600
papers in the top 1% of citations for their year, the pattern is the same: median impact 96th percentile, surprise
61st, convergence 42nd, disruption 20th.

![Surprise vs convergence](../../../data/shaky_foundations/figures/taxonomy_figures_v8_surprise_vs_convergence.png)

*Figure 3.* **The most-cited papers were mostly surprising, but only some were convergent.** Every paper's
surprise against convergence percentile (grey density), with landmark papers marked (blue) and the best known
labelled (black).

The split on convergence follows the kind of contribution (Fig. 3). The vision architectures that joined
separate lines of work, AlexNet, VGG, ResNet and Faster R-CNN, are high on both surprise and convergence, as is
the variational autoencoder, and the graph convolutional network is above the median on both. Batch normalisation,
word2vec and Adam were surprising but resolved no hole: they introduced a new combination without joining existing
areas. GloVe was neither surprising nor convergent; its impact came without either.

Factor-score percentiles for the best-known landmark papers. Where OpenAlex holds several records of a paper (for
example a conference and a journal version), the most-cited record is shown.

| Paper | Year | Citations to 2025 | Surprise (F2) | Disruption (F1) | Impact (F3) | Convergence (F4) |
|---|---|---|---|---|---|---|
| word2vec | 2013 | 8,427 | 0.90 | 0.71 | 1.00 | 0.04 |
| VAE | 2014 | 5,154 | 0.77 | 0.75 | 1.00 | 0.97 |
| VGG | 2014 | 14,478 | 0.80 | 0.60 | 1.00 | 0.92 |
| GloVe | 2014 | 23,071 | 0.02 | 0.63 | 1.00 | 0.31 |
| Adam | 2014 | 12,950 | 0.71 | 0.78 | 0.99 | 0.02 |
| BatchNorm | 2015 | 7,274 | 0.98 | 0.75 | 1.00 | 0.16 |
| ResNet | 2016 | 107,753 | 1.00 | 0.62 | 1.00 | 0.89 |
| GCN | 2016 | 2,269 | 0.65 | 0.31 | 0.99 | 0.71 |
| Faster R-CNN | 2017 | 17,831 | 0.84 | 0.14 | 0.99 | 0.96 |
| AlexNet | 2017 | 17,466 | 0.93 | 0.80 | 0.99 | 0.95 |

Disruption then separates papers used without their predecessors (Adam, AlexNet, batch normalisation, the VAE,
word2vec) from papers used mostly by people who also cite their predecessors (Faster R-CNN, the graph
convolutional network). Landmarks as a whole sit low on disruption because heavily cited papers attract citers
who share their references.

### Surprise predicts citations only modestly

Being among the most-cited tenth of papers in a year becomes more likely with surprise, rising steadily from 7.5%
in the bottom tenth of surprise to 13.8% in the top tenth (1.8 times). Closing a gap makes no difference (10.0%
for papers that close one and for those that do not), and papers that close a loop are slightly less likely to be
highly cited (8.8%). Disruption runs the other way, from 25% in its bottom tenth to 2.3% in its top tenth,
because many citations make it likelier that some citers share the paper's references.

### Gap-opening papers score low on convergence

Kedrick et al. (2026) label papers that opened a gap later work addressed. 4,320 of them are in this sample. They
score lower on convergence than other papers that introduced a new combination (AUC 0.42, 95% interval
0.41–0.43) and than papers that introduced none (AUC 0.34, 0.34–0.35). An AUC is the chance that a randomly chosen
gap-opener scores higher than a randomly chosen other paper; 0.5 means no difference. On the other three factors
they barely differ (AUCs 0.50–0.53). Opening a gap and closing one are opposite acts, and the two sets of labels,
built independently, agree on that.

## Discussion

The four dimensions read the same way in both frames. In the cognitive science of creativity, surprise and
convergence are the divergent and convergent modes of producing an idea and impact is its value; disruption has no
direct counterpart. In Evans, Petroff and King's (2026) account, surprise is the gap between what
the field expected and what the paper did, convergence is one way of producing it (joining parts of the field
that had been apart), impact is how many people took the work up and built on it, and disruption is whether they
took it up without its sources. Disruption measures how the audience used the paper, not how much its beliefs
changed.

Three results bear on their account. First, surprise is its own dimension, nearly independent of impact and of
disruption: most surprising papers are not widely taken up. That fits their point that surprise moves a
field only when the field goes along. Second, the payoff of surprise is real but modest here. They cite roughly
five times the chance of becoming a major hit for the most surprising papers; we find 1.8 times for the top tenth
of computer science papers against the bottom tenth, a difference that may reflect the field, the cut-off or the
version of the scores. Third, the most-cited papers combine surprise with impact, while convergence separates
two kinds of landmark: those that resolved a hole between existing lines of work and those that introduced a new
combination outside them.

What these metrics cannot yet separate is surprise from the field's later acceptance of it. In this set, the
only measure of later uptake of a paper's ideas, prescience, is built from surprise itself. A measure of whether
the field later moved toward a paper's ideas that does not reuse its surprise score would be needed to test
whether surprise is followed by uptake.

## Limitations

- **Surprise and prescience share a term**, so the surprise factor mixes being unexpected with becoming
  expected. It is not known whether the model from two years after publication was trained on the paper itself;
  if so, part of the drop in surprise is mechanical.
- **One field and one decade.** Gap and loop closing are computed only for computer science papers from 2010–2019,
  so the results may not hold in other fields or periods.
- **Convergence rests on a minority of papers.** 12% of papers close a gap and 0.8% close a loop; the rest score
  zero on both measures.
- **The hole-filling labels cover a slightly different set of papers.** They were computed on a computer science
  corpus that our definition (any OpenAlex Computer Science tag) reproduces only in part: it contains 86% of the
  papers labelled as closing a hole. Papers outside the labelled corpus score zero even if they would close one.
- **A broad definition of computer science.** OpenAlex tags many software and methods papers from other fields as
  computer science, so the most-cited papers include sequence-alignment and crystallography software alongside
  machine-learning papers.
- **The names are interpretations.** The factors are defined by their measures; the names map them onto
  constructs from cognitive science that were defined for individuals solving tasks, not for papers.
- **Sample.** Papers need the Foundation and Generalization shares (at least five citations within five years),
  a disruption score and Lockhart scores, so the sample (3.26 of 31.4 million papers) leans toward cited papers.

## Methods

### Data

**Sample.** OpenAlex works tagged with the top-level concept Computer Science (at any score) and published in
2010–2019: 31.4 million. Of these, 3,256,886 have every measure defined. The binding constraints are the
Foundation and Generalization shares, which need at least five citations within five years (3.47 million papers),
and Lockhart's scores (8.6 million).

**External data.**
- Disruption, citations and references: computed on the full OpenAlex citation graph.
- Foundation and Generalization shares: Fang & Evans (2025), Zenodo 10.5281/zenodo.23817258, matched on OpenAlex
  ID.
- Surprise, prescience and emergence: the OpenAlex scores computed for Lockhart et al. (2026), shared by the
  authors, matched on OpenAlex ID.
- Gap and loop closing: the hole-filling labels of Luo & Evans (2026) for OpenAlex computer science, 2010–2019,
  shared by the authors.
- Gap-opener labels: Kedrick et al. (2026), Zenodo 10.5281/zenodo.15694240, matched on OpenAlex ID.

### Measures

Every measure enters the analysis as a within-publication-year percentile rank, so correlations are Spearman
correlations with year held fixed.

| Measure | What it measures | Introduced by |
|---|---|---|
| Surprise | How unexpected the paper's set of OpenAlex concepts is to a model of the field trained on the year before publication | Shi & Evans (2023); Lockhart et al. (2026) |
| Prescience | Surprise under the model of the year before publication minus surprise under the model of two years after | Lockhart et al. (2026) |
| Emergence | How close the paper's topic lies to emerging topic clusters | Lockhart et al. (2026) |
| Gap closing | Size of the largest gap between concept clusters that the paper's concepts join | Luo & Evans (2026) |
| Loop closing | Size of the largest loop of concepts that the paper's concepts close | Luo & Evans (2026) |
| New concept pairs | Share of the paper's pairs of OpenAlex concepts that no earlier paper contains | Uzzi et al. (2013); Wang, Veugelers & Stephan (2017) |
| Disruption (CD₅) | Whether the paper's citers cite it instead of its references | Funk & Owen-Smith (2017); Wu, Wang & Evans (2019) |
| Generalization share | Share of citers with no link to the paper's references or other citers | Fang & Evans (2025) |
| Foundation share | Share of citers more linked to the paper's other citers than to its references | Fang & Evans (2025) |
| Citations | log(1 + citations within five years) | Garfield (1955) |
| References | log(1 + length of the reference list) | — |

**Surprise.** A hypergraph embedding model is trained on each year of OpenAlex, treating each paper's set of
concepts as one group. A paper's surprise is minus the log of how much more likely its concept set is under the
model of the year before publication than the popularity of its concepts alone would predict. We use the
concept-based version; a journal-based version tracks reference counts.

**Emergence.** The distance from the paper's keyword to emerging topic clusters, as a reversed percent rank
within year and subject.

**Gap and loop closing.** For each year, the concepts of OpenAlex computer science are embedded and their
persistent homology computed. A gap (H0) is a separation between concept clusters, closed by an edge between two
concepts; a loop (H1) is a ring of concepts around an empty region, closed by a triangle of three. A paper closes
a gap or loop if it is published in that year and its concepts include every concept of the closing edge or
triangle. Its score is the size of the largest gap or loop it closes (the persistence of the class, as a
within-year percentile among all gaps or loops), and 0 if it closes none.

**New concept pairs.** A paper's concept pairs are all pairs of its OpenAlex concepts below the top two levels
(levels 2–5). A pair is new if no OpenAlex paper from an earlier year contains it; the measure is the share of the
paper's pairs that are new.

**Disruption.** Of the papers within five years that cite the paper or its references, $I$ cite the paper but
none of its references, $J$ cite both, and $K$ cite only the references; disruption is $(I - J)/(I + J + K)$.

**Foundation and Generalization shares.** For each of the paper's OpenAlex citers within five years, count the
references it shares with the paper ($u$) and the paper's other citers it cites ($d$). A citer is Foundation if
$d > u$ and Generalization if $u = d = 0$. The shares are the fractions of citers in each class.

### Factor analysis

1. Within-year percentile ranks of the eleven measures, then their correlation matrix.
2. **Number of factors:** Horn's parallel analysis, keeping components whose eigenvalue exceeds the 95th
   percentile of eigenvalues from 20 column-shuffled copies of the data.
3. **Rotation:** principal-component factoring with varimax rotation. Each factor's share of variance is the sum
   of its squared rotated loadings divided by the number of measures.
4. **Factor correlations:** a promax rotation (power 4) aligned to the varimax factors.
5. **Factor scores:** regression scores, reported as percentiles across the sample.

**Landmarks.** The most-cited 0.01% of computer science papers (all 31.4 million) in each publication year,
2010–2019, by citations to 2025.

**Citation check.** Highly cited means the top tenth of citations to 2025 within publication year, among the
papers of the sample. Deciles of each factor are taken within year.

**Gap-openers.** AUCs compare factor scores of gap-openers with each other class, with 95% intervals from 300
bootstrap resamples.

## Reproduction

```
sbatch scripts/shaky_foundations/midway/build_oa_cs.sbatch   # on Midway3: OpenAlex CS 2010-2019 measures, new concept pairs
bash scripts/shaky_foundations/build_openalex_cs.sh         # adds hole closing and gap-opener labels
bash scripts/shaky_foundations/analyze_factors_v9.sh        # parallel analysis, loadings, gap-opener AUCs
bash scripts/shaky_foundations/taxonomy_figures_v8.sh       # Figures 2-3, landmarks
bash scripts/shaky_foundations/factor_case_studies_v6.sh    # Figure 1 context papers
bash scripts/shaky_foundations/landmarks_3d_v6.sh           # Figure 1 (static + interactive)
bash scripts/shaky_foundations/report_numbers.sh            # factor correlations, forced five factors, citation checks
bash scripts/shaky_foundations/render_report.sh docs/reports/2026-12-12_creativity_taxonomy_lockhart/report.md
```

## References

- Boden, M. A. (2004). *The Creative Mind: Myths and Mechanisms* (2nd ed.). Routledge.
- Bornmann, L., Devarakonda, S., Tekles, A. & Chacko, G. (2020). Are disruption index indicators convergently
  valid? The comparison of several indicator variants with assessments by peers. *Quantitative Science Studies*
  1(3). arXiv:1911.08775.
- Evans, J., Petroff, C. & King, G. (2026). Advancing science by designing for surprise. *Science* 393(6808).
  doi:10.1126/science.aej4257.
- Fang, H. & Evans, J. (2025). Generalization and the rise of system-level creativity in science.
  arXiv:2510.03240.
- Funk, R. J. & Owen-Smith, J. (2017). A dynamic network measure of technological change. *Management Science*
  63, 791–817.
- Garfield, E. (1955). Citation indexes for science. *Science* 122, 108–111.
- Guilford, J. P. (1967). *The Nature of Human Intelligence*. McGraw-Hill.
- Kedrick, K. et al. (2026). Opening knowledge gaps drives scientific progress. arXiv:2509.21899.
- Lockhart, J. W., Sourati, J., Shi, F. & Evans, J. (2026). China leads scientific trends; the West launches
  new ones. arXiv:2603.01117.
- Luo, J. & Evans, J. (2026). Hole-filling labels for OpenAlex computer science, 2010–2019.
- Mednick, S. A. (1962). The associative basis of the creative process. *Psychological Review* 69, 220–232.
- National Research Council (2014). *Convergence: Facilitating Transdisciplinary Integration of Life Sciences,
  Physical Sciences, Engineering, and Beyond*. National Academies Press.
- Runco, M. A. & Jaeger, G. J. (2012). The standard definition of creativity. *Creativity Research Journal* 24,
  92–96.
- Shi, F. & Evans, J. (2023). Surprising combinations of research contents and contexts are related to impact
  and emerge with scientific outsiders from distant disciplines. *Nature Communications* 14.
- Torrance, E. P. (1974). *Torrance Tests of Creative Thinking*. Scholastic Testing Service.
- Uzzi, B., Mukherjee, S., Stringer, M. & Jones, B. (2013). Atypical combinations and scientific impact.
  *Science* 342, 468–472.
- Wang, J., Veugelers, R. & Stephan, P. (2017). Bias against novelty in science: A cautionary tale for users of
  bibliometric indicators. *Research Policy* 46(8), 1416–1436.
- Wu, L., Wang, D. & Evans, J. A. (2019). Large teams develop and small teams disrupt science and technology.
  *Nature* 566, 378–382.
