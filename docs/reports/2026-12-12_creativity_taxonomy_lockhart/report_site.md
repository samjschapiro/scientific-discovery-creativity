# The Big Four: scientific creativity metrics measure disruption, surprise, impact and convergence

## Abstract

The science of science scores creativity with many metrics, such as novelty, disruption and citations, and it
is unclear whether they measure one thing or several. Across 18.5 million papers in 19 fields, from art to
medicine, published 1993–2019, fourteen published metrics measure the same four nearly independent dimensions,
plus a fifth that only reflects how long a paper's reference list is. We call them the Big Four, by analogy to the
Big Five of personality psychology. **Surprise** is how unexpected a paper's
combination of concepts was to the field when it appeared. **Convergence** is whether the paper closed a gap or
loop in the field's map of concepts. **Disruption** is whether later work cites the paper without citing the work
it built on. **Impact** is whether the paper is cited quickly and widely and built on. The four dimensions recur in
every field and in every decade, with nearly the same weights. Disruption tracks the kind of paper more than its
novelty: papers presenting software, tools and tutorials score highest on it, papers testing hypotheses or
reporting observations lowest. The most-cited papers are high on impact and mostly surprising, but split evenly on
convergence: ResNet and AlexNet closed gaps in the field, while batch normalisation, word2vec and Adam did not.
Award-winning papers in computer science and in other sciences are high on impact, above the median on surprise
and below it on disruption; against other papers at the same venue, only the low disruption and high impact
remain. Surprise predicts
citations only weakly.

![Award-winning papers on three of the four dimensions](../../../data/shaky_foundations/figures/camera_ready/award_3d_v1_award_3d.png)
<!-- embed: ../../../data/shaky_foundations/figures/camera_ready/award_3d_v1_award_3d_embed.html -->

*Figure 1.* **Award-winning papers on convergence, surprise and disruption (height).** Computer science best-paper
and test-of-time winners, PNAS Cozzarelli Prize papers and Nobel Prize papers, each scored against papers of its own
field and year; grey points are a sample of all papers. Award winners spread across convergence and sit mostly in the
upper half of surprise and the lower half of disruption. In the HTML version, hovering over a point shows the paper,
its award and its four percentiles.

![Overview](../../../data/shaky_foundations/figures/camera_ready/evans_fig1_overview_v2_overview.png)

*Figure 2.* **Fourteen metrics, four dimensions, nineteen fields.** **a**, One award-winning paper that scores high
on each dimension. **b**, Correlations between the fourteen metrics, averaged over 19 fields; boxes mark the metrics
that define each dimension, and the dashed box the reference-list factor. **c**, For each field, how closely its
own dimensions match those of all fields pooled (congruence; 1 means identical, the red ring 0.95 is the usual bar
for calling two dimensions the same).

## Main findings

1. **Fourteen metrics measure four things.** Published metrics of novelty, disruption, convergence and impact reduce
   to four nearly independent dimensions (no two correlate by more than 0.07). A fifth dimension collects reference
   count and the improbability of a paper's cited-journal mix, which rises with reference count; it reflects how
   long reference lists are, not anything about creativity, and we set it aside.
2. **The four dimensions are the same in every field and every decade.** Refitted in each of 19 fields, every
   dimension matches the pooled one at 0.90 or more, and at 0.94 or more for all but convergence. Refitted in
   1993–2001, 2002–2010 and 2011–2019, they match at 0.99 or more.
3. **Bridging is not the same as novelty.** Joining parts of a field that were apart (convergence) and being
   unexpected (surprise) are independent. Bridging is one route to creative work, not what makes work novel.
4. **Disruption tracks the kind of paper, not its novelty.** Papers whose titles present software, tools or
   tutorials sit 10–14 percentile points above the median on disruption; papers presenting hypotheses or
   observations sit 13–17 points below. Disruption shares nothing with surprise (correlation 0.00). A decline in
   disruption cannot be read as a decline in novelty.
5. **The most-cited papers split on convergence.** Of the most-cited 0.01% of each field and year, a third are in
   the top third of convergence and a third in the bottom third. In computer science, AlexNet, ResNet, VGG and the
   variational autoencoder joined separate lines of work; batch normalisation, word2vec and Adam started new ones.
6. **Peers reward impact and surprise, and not disruption.** Computer science best-paper and test-of-time winners,
   PNAS Cozzarelli Prize papers and Nobel Prize papers are all high on impact and below the median on disruption,
   and all four are above the median on surprise. Among papers at the same venue, best papers are
   still less disruptive and more cited, but no more surprising.
7. **Opening a problem is the opposite of closing one.** Papers that independent work labels as opening a problem
   later research took up are low on convergence (32nd percentile) and high on surprise (71st).
8. **Novelty is a modest bet.** Papers in the top tenth of surprise are only 1.13 times as likely as those in the
   bottom tenth to reach the top tenth of citations.

## Introduction

Studies of scientific creativity use a growing set of metrics. Some read a paper's content when it appears: how
many of its topic pairs are new (Wang, Veugelers & Stephan 2017), how unexpected its combination of topics is to a
model of the field (Shi & Evans 2023; Lockhart et al. 2026), or how few earlier researchers had worked across its
topics (Sourati & Evans 2023). Some read the journals it cites, such as atypical pairings of cited journals (Uzzi et
al. 2013). Some read where the paper sits in the field, such as whether it closes a gap between existing areas (Luo
& Evans 2026). Others read what later work did with it: the disruption index (Funk & Owen-Smith 2017; Wu, Wang &
Evans 2019), the Foundation and Generalization shares (Fang & Evans 2025), and how late its citations arrived (Ke et
al. 2015). Each is read as a measure of creativity, yet they correlate only weakly.

The question matters for two reasons. If the metrics measure different things, a study's choice of metric decides
its conclusion. And if the dimensions match how cognitive science describes creative thinking, the two fields can
share findings. Cognitive science distinguishes divergent thinking, producing ideas that depart from the expected
(Guilford 1967; Torrance 1974), from convergent thinking, finding the one idea that resolves a set of constraints,
as in the Remote Associates Test (Mednick 1962), and defines a creative product as both original and valuable
(Runco & Jaeger 2012).

We compute fourteen published metrics for every paper in the 19 top-level fields of OpenAlex, an open database of
scholarly papers, published 1993–2019, and ask how many distinct things they measure. We use only published
metrics, so the answer does not depend on measures of our own making.

## Results

### Fourteen metrics measure four dimensions

A factor analysis of the fourteen metrics, each ranked within its field and year, finds five dimensions that
together account for 54% of the variation between papers (Fig. 3; Methods). Four are substantive. The fifth groups
reference count with the improbability of the cited-journal mix, which rises almost mechanically with the number of
journals cited; we treat it as a method factor, keep it in the model so it absorbs that variation, and do not
interpret it.

![Loadings of the fourteen metrics](../../../data/shaky_foundations/figures/camera_ready/evans_fig3_loadings_v2_loadings.png)

*Figure 3.* **Fourteen creativity metrics load on four dimensions and a reference-list factor.** Each bar is the
correlation between a metric and a dimension, from a fit to 200,000 papers from each of 19 fields, pooled.

| Dimension | Defining metrics | What it captures | Cognitive science |
|---|---|---|---|
| **Disruption** | CD index, Standalone-citation share; against reference count and citations | Whether later work cites the paper without citing the work it built on | No direct counterpart |
| **Surprise** | First-time topic pairs, Closeness to emerging topics, Improbable topic mix; against Expert coverage of topic pairs | How unexpected the paper's combination of topics was when it appeared | Originality in divergent thinking (Boden 2004) |
| **Impact** | Lineage-citation share, 5-year citations, Atypical journal pairings; against Delayed recognition | Whether the paper is cited quickly and widely, and later work builds on it | Value, the second half of the standard definition of creativity |
| **Convergence** | Joins separate topic clusters, Fills a hole in topic space | Whether the paper closed a gap or loop in the field's map of topics | Convergent thinking; remote association (Mednick 1962) |

The four are nearly independent: scored for every paper, no two correlate by more than 0.07.

**Surprise is divergent, convergence is convergent.** Surprise has no target: it scores how far a paper's
combination departs from what the field expected, as originality scores do in divergent-thinking tests. It now
includes a fourth metric, expert coverage, which loads against it (−0.72): a paper is more surprising when few
earlier researchers had worked on both topics of its pairs. Convergence has a target the field set before the paper
appeared. In the field's map of topics, a loop is a ring of topics already linked in pairs around an empty middle,
and closing it takes one combination that fits all those links at once, as a remote-associates item takes one word
that fits every cue (*cottage, Swiss, cake → cheese*). A gap is a space between two clusters of topics, closed by a
single link across it.

**Impact now has a speed component.** Delayed recognition, how far a paper's citations arrived late rather than
building up steadily, loads against impact (−0.49): high-impact papers are cited early. Atypical journal pairings
load on impact (0.46) rather than on surprise, so in these data an unusual mix of cited journals goes with being
cited, not with an unusual mix of topics.

### The same four dimensions appear in every field and decade

We refitted the five-dimension model in each field and compared each field's dimensions with those of all fields
pooled, using congruence (1 means identical; 0.95 is the usual bar for calling two dimensions the same).
Surprise matches at 0.99 or more in every field; disruption and impact at 0.94 or more, with the lowest values in
sociology; convergence at 0.95 or more in 16 fields and at 0.90 in economics and political science (Fig. 2c). The
reference-list factor is the least stable, as expected of a method factor (0.37 in sociology).

The structure is also stable over time. Fitted separately in 1993–2001, 2002–2010 and 2011–2019, the four
dimensions match the pooled ones at 0.99 or more. Fitted in each field and period, none falls below 0.85; the
lowest values are again convergence in economics and political science (0.87–0.91).

### Disruption tracks the kind of paper, not its novelty

Disruption counts later papers that cite a paper without its sources. Papers that are used as stand-alone tools
collect such citations whatever their novelty. Classifying papers by keywords in their titles (Fang & Evans 2025),
those presenting software, tutorials and tools score highest on disruption, and those presenting hypotheses,
theories and observations lowest.

Median percentile minus 50, all 19 fields.

| Title keyword | Papers | Disruption | Surprise | Impact | Convergence |
|---|---|---|---|---|---|
| software | 168,015 | +14 | +10 | −1 | −1 |
| tutorial | 11,106 | +11 | +6 | +1 | −8 |
| tool | 426,629 | +10 | +6 | −1 | −8 |
| guideline | 104,901 | +10 | −7 | +4 | −5 |
| review | 262,178 | +6 | +1 | −9 | −7 |
| theory | 634,100 | −10 | +7 | −5 | −2 |
| hypothesis | 59,101 | −13 | +8 | −9 | −7 |
| observation | 402,800 | −17 | −3 | +4 | +6 |

Theory and hypothesis papers are more surprising than average yet among the least disruptive, and software papers
are the most disruptive while being about average on impact. Disruption measures how a paper is used, not how new
it is.

### The most-cited papers were mostly surprising, but split on convergence

We call a paper a landmark if it is among the most-cited 0.01% of its field and year; 8,689 are in the sample. Their
median impact is the 95th percentile, and 58% are above the median on surprise, but they split evenly on
convergence: 34% in its top third and 34% in its bottom third. They are below the median on disruption (34th
percentile).

Percentiles of the best-known computer science landmarks.

| Paper | Surprise | Convergence | Disruption | Impact |
|---|---|---|---|---|
| AlexNet | 81 | 94 | 75 | 90 |
| ResNet | 93 | 91 | 41 | 92 |
| VGG | 46 | 91 | 41 | 83 |
| Variational autoencoder | 52 | 94 | 79 | 93 |
| Batch normalisation | 97 | 12 | 76 | 98 |
| word2vec | 90 | 7 | 87 | 98 |
| Adam | 83 | 4 | 85 | 96 |
| Graph convolutional network | 55 | 15 | 8 | 74 |

The vision architectures that joined separate lines of work are high on convergence. Batch normalisation, word2vec
and Adam were as surprising or more but closed no gap or loop: they introduced a new combination without joining
existing areas.

### Award-winning papers are high on impact and low on disruption

Papers chosen by peers give a second view of what science rewards. We scored four sets of award-winning papers
against papers of their own field and year: computer science best-paper awards (1996–2019), computer science
test-of-time awards (papers from 2010–2016), the PNAS Cozzarelli Prize, given each year to papers in six areas of
science (2006–2019), and papers behind Nobel Prizes in physics, chemistry and medicine (1993–2007).

![Award-winning papers on the four dimensions](../../../data/shaky_foundations/figures/camera_ready/evans_fig2_awards_v2_awards.png)

*Figure 4.* **Award-winning papers against papers of their own field and year.** Median percentile minus 50 on each
dimension, and the share of papers that close a gap relative to the field-year average, with 95% bootstrap
intervals.

Median percentiles, and the share of papers that close a gap.

| | CS best paper | CS test of time | Cozzarelli Prize | Nobel Prize |
|---|---|---|---|---|
| Papers | 681 | 73 | 75 | 31 |
| Impact | 80 | 92 | 95 | 99 |
| Surprise | 72 | 70 | 60 | 80 |
| Disruption | 21 | 16 | 35 | 24 |
| Close a gap | 33% | 36% | 28% | 32% |
| Average paper, same field and year | 11% | 11% | 18% | 19% |
| Most-cited 0.01%, same fields | 18% | 18% | 19% | 16% |

In computer science, winners of both awards are high on impact and surprise and low on disruption, and close a gap
about three times as often as the average paper, all holding after correcting for the number of tests. The prize
sets in other sciences are small: both are high on impact, Nobel papers also on surprise, and both lean low on
disruption, though that falls short of significance after correction.

The comparison with the average paper mixes what awards reward with where winners are published. Against other
papers at the same venue and year, computer science best papers remain less disruptive (odds 0.71 per standard
deviation) and more cited (2.27), but are no more surprising (1.03) and no more likely to close a gap (1.11). The
gap-closing premium belongs to the venues, not to the awards.

![Award-winning papers on surprise and convergence](../../../data/shaky_foundations/figures/camera_ready/evans_fig4_surprise_convergence_v2_surprise_convergence.png)

*Figure 5.* **Award-winning papers on surprise and convergence.** **a**, Each award-winning paper's surprise against
its convergence, over the density of all papers (grey). **b**, Share of award papers in each tenth of convergence and
of surprise; the grey line is the 10% expected for the average paper.

Over 1996–2019, computer science best papers became less disruptive: their median fell from the 53rd percentile in
1996–2001 to the 16th in 2014–2019, a decline of about one percentile point a year within venues (significant after
correction). Surprise and gap closing show no trend.

### Surprise predicts citations only weakly

The chance of being among the most-cited tenth of papers in a field and year rises with surprise, but only from
9.8% in the bottom tenth of surprise to 11.1% in the top tenth (1.13 times). Papers that close a gap are slightly
more often highly cited (10.7% against 9.9%).

### Opening a problem is the opposite of closing one

Kedrick et al. (2026) label papers that opened a problem later work took up; 158,220 are in the sample. They sit
at the 32nd percentile on convergence and the 71st on surprise, and are about average on disruption (54th) and
impact (49th). Papers that close a gap sit at the 93rd percentile on convergence, by construction, and are close to
average on everything else.

![Opening and closing problems](../../../data/shaky_foundations/figures/camera_ready/evans_fig5_open_close_v2_open_close.png)

*Figure 6.* **Opening a problem and closing one leave opposite signatures.** **a**, Median percentile minus 50 for
papers that open a problem (Kedrick et al.), papers with a new topic pair that did not open a problem, papers that
close a gap, and all others. **b**, Distribution of each group's percentiles; the dashed line is the uniform
distribution of all papers.

Openers close a gap less often than the average paper (9.7% against 13.7%) and contain a first-time topic pair
far more often (55% against 32%); by Kedrick et al.'s definition every opener contains a new pair, so some of the
latter is built in. Opening a problem means making a combination the field had not seen and leaving its gaps open.

## Discussion

For cognitive science, surprise and convergence are the divergent and convergent modes of producing an idea, and
impact is its value. For the science of science, surprise is how far a paper moved the field's expectations,
convergence is one way of doing so (joining parts of the field that had been apart), impact is how many took the
work up and how fast, and disruption is whether they took it up without its sources, which is what happens to
tools and software.

For a researcher, the results say two things. Aiming for surprise is reasonable but far from sufficient, since
most surprises are never highly cited. And there are two routes to the most-cited papers: starting something new,
or joining lines of work that had been apart.

For anyone scoring science, including scientific work generated by AI, the choice of metric is a choice of
dimension. Disruption in particular rewards a kind of paper rather than a kind of discovery, and peers who give
awards do not reward it.

## Limitations

- **Scores are field-relative.** Each metric is ranked within its field and year, so a score says how a paper
  compares with its own field.
- **Convergence reads coarse topic tags.** It captures joining broad areas of a field, not combining methods
  within one area, which is why tools such as Adam score low on it.
- **Convergence rests on a minority of papers.** About one paper in eight closes a gap, and gap labels are missing
  for biology and medicine before 2005.
- **The sample leans toward cited papers.** Papers need at least five citations within five years for the
  citation-based shares.
- **Paper types come from title keywords**, a coarse proxy for what a paper contributes.
- **The names are interpretations** of constructs defined for people solving tasks, not for papers.

## Methods

**Sample.** OpenAlex papers in the 19 top-level fields published 1993–2019 that have all fourteen metrics:
18.5 million papers. A paper tagged with several fields enters each. The binding constraints are the
Foundation and Generalization shares, which need at least five citations within five years, and the topic-based
metrics.

**Metrics.** Each enters the analysis as a percentile rank within its field and year.

| Metric | What it measures | Source |
|---|---|---|
| First-time topic pairs | Share of the paper's topic pairs never combined in any earlier paper | Wang, Veugelers & Stephan (2017) |
| Improbable topic mix | How unlikely the paper's whole set of topics is, given how topics co-occur in earlier papers | Shi & Evans (2023); Lockhart et al. (2026) |
| Closeness to emerging topics | How near the paper's topics are to topic clusters that are just taking off | Lockhart et al. (2026) |
| Expert coverage of topic pairs | How many earlier researchers had worked on both topics in each of the paper's topic pairs (median over pairs) | Sourati & Evans (2023) |
| CD index | Whether later papers cite this paper instead of the work it cites | Funk & Owen-Smith (2017) |
| Standalone-citation share | Share of citers with no link to the paper's references or its other citers | Fang & Evans (2025) |
| Lineage-citation share | Share of citers more linked to the paper's other citers than to its references | Fang & Evans (2025) |
| 5-year citations | Citations within five years (log) | Garfield (1955) |
| Delayed recognition | How far the paper's citations arrived late rather than building up steadily | Ke et al. (2015) |
| Atypical journal pairings | How often the paper's pairs of cited journals appear together, against a shuffled baseline; compared among papers with similar reference counts | Uzzi et al. (2013) |
| Improbable cited-journal mix | The improbable-mix model applied to the journals the paper cites; compared among papers with similar reference counts | Shi & Evans (2023) |
| Reference count | Length of the reference list (log) | — |
| Joins separate topic clusters | Whether the paper closes a gap between topic clusters, weighted by how long it stayed open | Luo & Evans (2026) |
| Fills a hole in topic space | Whether the paper closes a loop of already-linked topics | Luo & Evans (2026) |

**Improbable topic mix.** A model of which topics appear together is trained on each year of OpenAlex. A paper's
score is how much less likely its set of topics is under the model of the year before publication than the
popularity of each topic alone would predict.

**Gap and loop closing.** For each field and year, topics are placed in a map by similarity, and the map's gaps
(spaces between clusters) and loops (rings of topics around an empty middle) are found with persistent homology, a
method that measures how long each gap or loop survives as more links are added. A paper closes one if its topics
include every topic of the link that closes it.

**CD index.** Of the papers within five years that cite the paper or its references, $I$ cite the paper but none of
its references, $J$ cite both and $K$ cite only the references; the index is $(I - J)/(I + J + K)$.

**Foundation and Generalization shares.** For each citer within five years, count the references it shares with
the paper ($u$) and the paper's other citers it cites ($d$). A citer is Foundation if $d > u$ and Generalization if
$u = d = 0$.

**Factor analysis.** Principal-component factoring of the correlations between the fourteen ranks, with varimax
rotation, fitted to 200,000 random papers from each field, pooled. The first eigenvalues of the field-averaged
correlation matrix are 2.07, 1.84, 1.31, 1.17 and 1.15 (sixth 1.04); with four dimensions, convergence is unstable
across fields because reference count and the cited-journal mix are forced into it, and a fifth dimension absorbs
them. Four dimensions are matched to those of the earlier ten-metric model (congruence 0.98–0.99). Each paper's score
on a dimension is a regression score computed with its own field's correlations and the pooled loadings, including
the reference-list factor, and reported as a percentile within field and year.

**Fields and periods.** Each field is fitted on 300,000 random papers and matched one to one to the pooled
dimensions by congruence (Lorenzo-Seva & ten Berge 2006); intervals come from 50 bootstrap resamples. Period fits
use up to 150,000 papers per field and period.

**Paper types.** Lowercase title keywords from Fang & Evans (2025): device, tool, software, review, guideline,
tutorial, discovery, dataset, observation, theory, metric and hypothesis.

**Award-winning papers.** Computer science best-paper awards from a public compilation (1,061 awards, 1996–2019),
and test-of-time awards from NeurIPS, ICML, ICLR, CVPR, ICCV, ECCV, ACL, KDD, SIGIR, the Web Conference, SIGMOD,
VLDB and SIGCOMM (98 awards), taken from the award pages. PNAS Cozzarelli Prize papers (79) from the yearly
announcements. Nobel Prize papers in physics, chemistry and medicine published 1993–2007 (34), as identified in
public replication data (Kedrick et al. 2026). Papers are found in OpenAlex by title, DOI or Microsoft Academic
Graph identifier. Each is scored within its field and year. Medians are tested against the 50th percentile with sign
tests and gap shares against the expected share given each paper's field and year; p-values are Holm-adjusted
within each award set. Same-venue comparisons are logistic regressions of winning on the four dimensions among all
papers at the winners' venues and years. Trends are least-squares slopes on publication year with venue fixed
effects and venue-clustered standard errors.

**Citations and problem-openers.** Highly cited means the top tenth by citations to 2025 within field and year.
Problem-opener labels are from Kedrick et al. (2026), matched to OpenAlex.

**Data.** Disruption, citations, references, cited journals and delayed recognition come from the full OpenAlex
citation graph. Expert coverage is computed from OpenAlex authorship records. The Foundation and Generalization
shares (Fang & Evans 2025), the improbable topic mix and emergence (Lockhart et al. 2026) and gap and loop closing
(Luo & Evans 2026) were shared by their authors. Problem-opener labels are from Kedrick et al. (2026).

## References

- Boden, M. A. (2004). *The Creative Mind: Myths and Mechanisms* (2nd ed.). Routledge.
- Fang, H. & Evans, J. (2025). Generalization and the rise of system-level creativity in science.
  arXiv:2510.03240.
- Funk, R. J. & Owen-Smith, J. (2017). A dynamic network measure of technological change. *Management Science*
  63, 791–817.
- Garfield, E. (1955). Citation indexes for science. *Science* 122, 108–111.
- Guilford, J. P. (1967). *The Nature of Human Intelligence*. McGraw-Hill.
- Ke, Q., Ferrara, E., Radicchi, F. & Flammini, A. (2015). Defining and identifying Sleeping Beauties in science.
  *PNAS* 112, 7426–7431.
- Kedrick, K. et al. (2026). Opening knowledge gaps drives scientific progress. arXiv:2509.21899.
- Lockhart, J. W., Sourati, J., Shi, F. & Evans, J. (2026). China leads scientific trends; the West launches
  new ones. arXiv:2603.01117.
- Lorenzo-Seva, U. & ten Berge, J. M. F. (2006). Tucker's congruence coefficient as a meaningful index of factor
  similarity. *Methodology* 2, 57–64.
- Luo, J. & Evans, J. (2026). Hole-filling labels for OpenAlex fields, 1993–2019.
- Mednick, S. A. (1962). The associative basis of the creative process. *Psychological Review* 69, 220–232.
- Runco, M. A. & Jaeger, G. J. (2012). The standard definition of creativity. *Creativity Research Journal* 24,
  92–96.
- Shi, F. & Evans, J. (2023). Surprising combinations of research contents and contexts are related to impact
  and emerge with scientific outsiders from distant disciplines. *Nature Communications* 14.
- Sourati, J. & Evans, J. A. (2023). Accelerating science with human-aware artificial intelligence. *Nature Human
  Behaviour* 7, 1682–1696.
- Torrance, E. P. (1974). *Torrance Tests of Creative Thinking*. Scholastic Testing Service.
- Uzzi, B., Mukherjee, S., Stringer, M. & Jones, B. (2013). Atypical combinations and scientific impact.
  *Science* 342, 468–472.
- Wang, J., Veugelers, R. & Stephan, P. (2017). Bias against novelty in science: A cautionary tale for users of
  bibliometric indicators. *Research Policy* 46(8), 1416–1436.
- Wu, L., Wang, D. & Evans, J. A. (2019). Large teams develop and small teams disrupt science and technology.
  *Nature* 566, 378–382.
