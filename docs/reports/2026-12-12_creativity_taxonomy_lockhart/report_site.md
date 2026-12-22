# The Big Four: scientific creativity metrics measure disruption, surprise, impact and convergence

## Abstract

The science of science scores creativity with many metrics, such as novelty, disruption and citations, and it
is unclear whether they measure one thing or several. Across 18.5 million papers in 19 fields, from art to
medicine, published 1993–2019, fourteen published metrics measure the same four nearly independent dimensions,
plus a fifth that only reflects how long a paper's reference list is. We call them the Big Four, by analogy to the
Big Five of personality psychology. **Disruption** is whether later work cites the paper without citing the work
it built on. **Surprise** is how unexpected a paper's combination of concepts was to the field when it appeared.
**Impact** is whether the paper is cited quickly and widely and built on. **Convergence** is whether the paper
closed a gap or loop in the field's map of concepts. The four recur in every field and every decade. Against them,
award-winning papers (computer science best-paper and test-of-time awards, the PNAS Cozzarelli Prize and the Nobel
Prize) are low on disruption, and in computer science increasingly so since 1996. The papers that score highest on
disruption are instead those presenting software, tools and tutorials, and the lowest are those testing hypotheses
or reporting observations: disruption measures how a paper is used, not what experts select as exceptional. What
award-winning papers share is high impact and, against the average paper, high surprise. Papers that open a
problem later work takes up are high on surprise and low on convergence, the opposite corner from papers that close
gaps. These results bear on what the science of science measures and on what AI systems that do science should
aim for.

![Award-winning papers on three of the four dimensions](../../../data/shaky_foundations/figures/camera_ready/award_3d_v1_award_3d.png)
<!-- embed: ../../../data/shaky_foundations/figures/camera_ready/award_3d_v1_award_3d_embed.html -->

*Figure 1.* **Award-winning papers on convergence, surprise and disruption (height).** Computer science best-paper
and test-of-time winners, PNAS Cozzarelli Prize papers and Nobel Prize papers, each scored against papers of its own
field and year; grey points are a sample of all papers. Award winners spread across convergence and sit mostly in the
upper half of surprise and the lower half of disruption. In the HTML version, hovering over a point shows the paper,
its award and its four percentiles, and the sliders choose the years shown.

## Main findings

1. **Fourteen metrics measure four things, in every field and decade.** Published metrics of novelty, disruption,
   convergence and impact reduce to four nearly independent dimensions (no two correlate by more than 0.07), plus a
   reference-list factor we set aside. Each matches across 19 fields at 0.90 or more and across three decades at
   0.99 or more.
2. **Award-winning papers are low on disruption.** All four award sets sit below the median on disruption (16th to
   35th percentile). Computer science best papers are less disruptive than other papers at the same venue, and have
   become steadily less so, from the 53rd percentile in 1996–2001 to the 16th in 2014–2019.
3. **Disruption measures how a paper is used.** Papers presenting software, tutorials and tools score 10–14
   percentile points above the median on disruption; papers presenting hypotheses or observations 13–17 points
   below. Disruption shares nothing with surprise (correlation 0.00).
4. **Award-winning work is high-impact and surprising.** All four sets are at the 80th to 99th percentile on impact
   and above the median on surprise. Against other papers at the same venue, the impact premium holds and the
   surprise premium does not.
5. **Opening a problem and closing one sit in opposite corners.** Papers that open a problem later research took up
   are high on surprise (71st percentile) and low on convergence (32nd); papers that close a gap are high on
   convergence and average on everything else.

## Introduction

Studies of scientific creativity use a growing set of metrics. Some read a paper's content when it appears: how
many of its concept pairs are new (Wang, Veugelers & Stephan 2017), how surprising its combination of concepts is to
a model of the field (Shi & Evans 2023; Lockhart et al. 2026), or how few earlier researchers had worked across its
concepts (Sourati & Evans 2023). Some read the journals it cites, such as atypical combinations of cited journals
(Uzzi et al. 2013). Some read where the paper sits in the field, such as whether it closes a gap between existing
areas (Luo & Evans 2026). Others read what later work did with it: the CD index of disruption (Funk & Owen-Smith
2017; Wu, Wang & Evans 2019), the Foundation and Generalization shares (Fang & Evans 2025), and the sleeping beauty
coefficient of delayed recognition (Ke et al. 2015). Each is read as a measure of creativity, yet they correlate only
weakly.

The question matters because the field uses these metrics to say what kind of work science produces and rewards,
and because AI systems that generate scientific work need a target. If the metrics measure different things, the
choice of metric decides the conclusion. We compute fourteen published metrics for every paper in the 19 top-level
fields of OpenAlex, an open database of scholarly papers, published 1993–2019, ask how many distinct things they
measure, and then ask which of those things experts reward when they give awards. We use only published metrics,
so the answer does not depend on measures of our own making.

## Results

### Fourteen metrics measure four dimensions

A factor analysis of the fourteen metrics, each ranked within its field and year, finds five dimensions that
together account for 54% of the variation between papers (Fig. 2; Methods). Four are substantive. The fifth groups
reference count with context surprise, which rises almost mechanically with the number of journals cited; we treat
it as a method factor, keep it in the model so it absorbs that variation, and do not interpret it.

![Loadings of the fourteen metrics](../../../data/shaky_foundations/figures/camera_ready/evans_fig3_loadings_v2_loadings.png)

*Figure 2.* **Fourteen creativity metrics load on four dimensions and a reference-list factor.** Each bar is the
correlation between a metric and a dimension, from a fit to 200,000 papers from each of 19 fields, pooled; dots are
each field fitted separately.

| Dimension | Defining metrics | What it captures |
|---|---|---|
| **Disruption** | CD index, Generalization share; against reference count and citations | Whether later work cites the paper without citing the work it built on |
| **Surprise** | New concept pairs, emergence, content surprise; against human-aware accessibility | How unexpected the paper's combination of concepts was when it appeared |
| **Impact** | Foundation share, 5-year citations, atypical combinations; against the sleeping beauty coefficient | Whether the paper is cited quickly and widely, and later work builds on it |
| **Convergence** | Gap closing, loop closing | Whether the paper closed a gap or loop in the field's map of concepts |

The four are nearly independent: scored for every paper, no two correlate by more than 0.07. Surprise includes
human-aware accessibility with a negative sign (−0.72): a paper is more surprising when few earlier researchers had
worked on both concepts of its pairs. Impact includes the sleeping beauty coefficient with a negative sign (−0.49):
high-impact papers are cited early rather than late.

### The same four dimensions appear in every field and decade

We refitted the model in each field and compared each field's dimensions with those of all fields pooled, using
congruence (1 means identical; 0.95 is the usual bar for calling two dimensions the same). Surprise matches at 0.99
or more in every field; disruption and impact at 0.94 or more; convergence at 0.95 or more in 16 fields and at 0.90
in economics and political science (Fig. 3c). Fitted separately in 1993–2001, 2002–2010 and 2011–2019, the four
dimensions match the pooled ones at 0.99 or more, and no field in any period falls below 0.85.

![Overview](../../../data/shaky_foundations/figures/camera_ready/evans_fig1_overview_v2_overview.png)

*Figure 3.* **Fourteen metrics, four dimensions, nineteen fields.** **a**, Correlations between the fourteen metrics,
averaged over 19 fields; boxes mark the metrics that define each dimension, and the dashed box the reference-list
factor. **b**, One award-winning paper that scores high on each dimension. **c**, For each field, how closely its own
dimensions match those of all fields pooled (congruence; 1 means identical, the red ring 0.95 is the usual bar for
calling two dimensions the same). Each corner of a diamond is one dimension (D disruption, S surprise, I impact,
C convergence), running from 0.8 at the centre to 1 at the edge.

### Award-winning papers are low on disruption

Awards are the clearest record of what experts judge exceptional. We scored four sets of award-winning papers against
papers of their own field and year: computer science best-paper awards (1996–2019), computer science test-of-time
awards (papers from 2010–2016), the PNAS Cozzarelli Prize, given each year to papers in six areas of science
(2006–2019), and papers behind Nobel Prizes in physics, chemistry and medicine (1993–2007).

![Award-winning papers on the four dimensions](../../../data/shaky_foundations/figures/camera_ready/evans_fig2_awards_v2_awards.png)

*Figure 4.* **Award-winning papers against papers of their own field and year.** Median percentile minus 50 on each
dimension, and the share of papers that close a gap relative to the field-year average, with 95% bootstrap
intervals.

Median percentiles, and the share of papers that close a gap.

| | CS best paper | CS test of time | Cozzarelli Prize | Nobel Prize |
|---|---|---|---|---|
| Papers | 681 | 73 | 75 | 31 |
| Disruption | 21 | 16 | 35 | 24 |
| Surprise | 72 | 70 | 60 | 80 |
| Impact | 80 | 92 | 95 | 99 |
| Close a gap | 33% | 36% | 28% | 32% |
| Average paper, same field and year | 11% | 11% | 18% | 19% |

Every set is below the median on disruption. In computer science both awards are far below it (21st and 16th
percentile, significant after correcting for the number of tests); the two smaller prize sets lean the same way (35th
and 24th) but fall short of significance after correction. The low disruption is not a by-product of citations: the
most-cited 0.01% of computer science papers sit at the median (52nd percentile), while best papers sit at the 21st.
Nor is it a by-product of venue: among papers at the same venue and year, each standard deviation of disruption
lowers the odds of a best-paper award by 29% (odds ratio 0.71, 95% interval 0.63–0.80).

Over time the gap has widened. The median best paper fell from the 53rd percentile of disruption in 1996–2001 to the
29th in 2002–2007, the 18th in 2008–2013 and the 16th in 2014–2019, about one percentile point a year within venues
(significant after correction).

### Disruptive papers are methods, software and tools

If experts do not reward disruption, what does disruption pick out? It counts later papers that cite a paper without
its sources, and papers used as stand-alone tools collect such citations whatever their novelty. Classifying papers
by keywords in their titles (Fang & Evans 2025), those presenting software, tutorials and tools score highest on
disruption, and those presenting hypotheses, theories and observations lowest.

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

Theory and hypothesis papers are more surprising than average yet among the least disruptive; software papers are
the most disruptive while about average on impact. Disruption measures how a paper is used, not how new it is or
whether experts judge it exceptional.

### Award-winning work is high-impact and surprising

What award-winning papers share is impact: all four sets are at the 80th to 99th percentile, and among papers at the
same venue each standard deviation of impact more than doubles the odds of a best-paper award (odds ratio 2.27). All
four are also above the median on surprise (60th to 80th percentile), significantly so in computer science and for
Nobel papers. Among papers at the same venue, though, best papers are no more surprising than the rest (odds ratio
1.03), so surprise distinguishes the venues where awards are given more than the winners within them.

Convergence splits award winners. Computer science winners close a gap three times as often as the average paper
(33–36% against 11%), but no more often than other papers at the same venue (odds ratio 1.11, not significant), so
the gap-closing premium belongs to the venues. Citations show a similar picture: the most-cited 0.01% of each field
and year are mostly surprising (58% above the median) and split evenly on convergence, a third in its top third and a
third in its bottom third. Surprise on its own pays off only weakly in citations: papers in the top tenth of surprise
are 1.13 times as likely as those in the bottom tenth to be among the most-cited tenth.

### Gap-opening and gap-closing papers sit in different parts of the space

Kedrick et al. (2026) label papers that opened a problem later work took up; 158,220 are in the sample. They sit at
the 71st percentile on surprise and the 32nd on convergence, and are about average on disruption (54th) and impact
(49th). Papers that close a gap sit at the 93rd percentile on convergence, by construction, and close to average on
everything else.

![Award-winning and gap-opening papers on surprise and convergence](../../../data/shaky_foundations/figures/camera_ready/evans_fig_landscape_v1_landscape.png)

*Figure 5.* **Award-winning work is surprising, and comes from both opening and closing gaps.** How much more or less
common each group is than the average paper at each point on the plane of convergence and surprise (red, more common;
blue, less common). **a**, The 856 award-winning papers, compared with papers from the
same fields. **b**, The 158,220 papers that opened a gap later work took up (Kedrick et al.), compared with all papers
they labelled. The dashed line marks where papers that close a gap begin; because closing a gap is part of the
convergence score, all such papers lie to its right. Gap-openers concentrate where surprise is high and convergence
low; award-winning papers concentrate both there and among high-surprise papers that close gaps.

Openers close a gap less often than the average paper (9.7% against 13.7%) and contain a new concept pair far more
often (55% against 32%); by Kedrick et al.'s definition every opener contains a new pair, so some of the latter is
built in. Opening a problem means making a combination the field had not seen and leaving its gaps open; closing one
means joining areas that were apart. Both are routes to influential work, and they sit in different parts of the
space the four dimensions define.

## Discussion

**For the science of science.** The field's creativity metrics are not interchangeable: fourteen of them measure four
things, and a study's choice among them largely decides its conclusion. Disruption in particular has been read as a
measure of breakthrough work, and its decline as a decline in breakthroughs. In these data it instead tracks a kind
of paper (software, tools, tutorials) and runs against what experts select when they give awards. A decline in
disruption may say more about how papers are used than about how novel science is. Surprise and convergence, by
contrast, separate two kinds of creative contribution, opening a problem and closing a gap, that the field often
treats as one.

**For AI systems that do science.** As AI makes ideas cheap to produce, the question becomes which ideas to pursue
and how to score them. Optimising for disruption would steer such systems toward tool-like outputs that experts do
not single out. The work experts reward is high in impact and, compared with most papers, surprising, and it reaches
influence by two routes, starting new lines of work and joining existing ones. A system scored on one dimension, or
on one metric standing in for all four, will miss most of what the field values.

## Limitations

- **Scores are field-relative.** Each metric is ranked within its field and year, so a score says how a paper
  compares with its own field.
- **Award sets outside computer science are small**, so their disruption estimates fall short of significance after
  correction.
- **Convergence reads coarse concept tags.** It captures joining broad areas of a field, not combining methods within
  one area, which is why tools such as Adam score low on it.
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
| New concept pairs | Share of the paper's topic pairs never combined in any earlier paper | Wang, Veugelers & Stephan (2017) |
| Content surprise | How unlikely the paper's whole set of topics is, given how topics co-occur in earlier papers | Shi & Evans (2023); Lockhart et al. (2026) |
| Emergence | How near the paper's topics are to topic clusters that are just taking off | Lockhart et al. (2026) |
| Human-aware accessibility | How many earlier researchers had worked on both topics in each of the paper's topic pairs (median over pairs) | Sourati & Evans (2023) |
| CD index | Whether later papers cite this paper instead of the work it cites | Funk & Owen-Smith (2017) |
| Generalization share | Share of citers with no link to the paper's references or its other citers | Fang & Evans (2025) |
| Foundation share | Share of citers more linked to the paper's other citers than to its references | Fang & Evans (2025) |
| 5-year citations | Citations within five years (log) | Garfield (1955) |
| Sleeping beauty coefficient | How far the paper's citations arrived late rather than building up steadily | Ke et al. (2015) |
| Atypical combinations | How often the paper's pairs of cited journals appear together, against a shuffled baseline; compared among papers with similar reference counts | Uzzi et al. (2013) |
| Context surprise | The content-surprise model applied to the journals the paper cites; compared among papers with similar reference counts | Shi & Evans (2023) |
| Reference count | Length of the reference list (log) | — |
| Gap closing | Whether the paper closes a gap between topic clusters, weighted by how long it stayed open | Luo & Evans (2026) |
| Loop closing | Whether the paper closes a loop of already-linked topics | Luo & Evans (2026) |

**Content surprise.** A model of which topics appear together is trained on each year of OpenAlex. A paper's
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
across fields because reference count and context surprise are forced into it, and a fifth dimension absorbs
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

**Data.** Disruption, citations, references, cited journals and the sleeping beauty coefficient come from the full OpenAlex
citation graph. Human-aware accessibility is computed from OpenAlex authorship records. The Foundation and Generalization
shares (Fang & Evans 2025), content surprise and emergence (Lockhart et al. 2026) and gap and loop closing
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
