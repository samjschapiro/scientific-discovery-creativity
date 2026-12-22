# Scientific creativity metrics measure surprise, convergence, disruption and impact

## Abstract

The science of science scores creativity with many metrics, such as novelty, disruption and citations,
and it is unclear whether they measure one thing or several. Across 19.2 million papers in 19
fields, from art to medicine, published 1993–2019, ten published metrics measure the same four nearly
independent dimensions. **Surprise** is how
unexpected a paper's combination of concepts was to the field the year before. **Convergence** is whether the
paper closed a gap or loop in the field's map of concepts. **Disruption** is whether later work cites the paper
without citing the work it built on. **Impact** is whether the paper is cited and built on. Nine more established metrics,
from atypical journal combinations to patent citations, leave the four intact and add three more:
interdisciplinarity, conventionality of journal combinations, and delayed recognition. Surprise and
convergence match the two modes of creative thinking that cognitive science distinguishes: divergent thinking,
which departs from the expected, and convergent thinking, which finds the one idea that fits a set of constraints.
The dimensions recur in every field, with nearly the same weights. In computer science (3.26 million papers, 2010–2019), counting new concept pairs, the most common novelty metric, adds no dimension of its own; it is part of surprise.
The most-cited papers all have high impact and are mostly surprising, but split on convergence: ResNet, VGG and
Faster R-CNN closed gaps in the field, while batch normalisation, word2vec and Adam did not. Award-winning computer science
papers (1996–2019) score high on impact and surprise, close gaps in the field nearly three times as often as
other papers, and score low on disruption, suggesting the field rewards unexpected work that consolidates existing
lines of research rather than displacing it. Prize-winning papers in other sciences are also high on impact, and
close gaps more often in the same direction, though too few to be certain. Surprise predicts
citations only modestly: papers in the top tenth of surprise are 1.4 times as likely as those in the bottom tenth
to be among the year's most-cited.

![The best-known computer science papers on four dimensions of creativity](../../../data/shaky_foundations/figures/landmarks_3d_v7_landmarks_3d.png)
<!-- embed: ../../../data/shaky_foundations/figures/landmarks_3d_v7_landmarks_3d_embed.html -->

*Figure 1.* **The best-known computer science papers of 2010–2019 on the four dimensions.** Each paper is placed
by its percentile on surprise, convergence and disruption (height), and coloured by impact. All are in the top 2%
on impact, so the colour scale covers only the 98th to 100th percentile. Grey points are other papers in the top
1% of citations for their year. In the HTML version, hovering over a named paper shows its scores.

## Main findings

1. **Divergent and convergent thinking appear as separate dimensions of scientific creativity.** Ten
   established metrics reduce to four near-orthogonal dimensions across 3.26 million computer science papers. Two
   of them map onto the classic distinction: surprise, which scores a paper the way originality is scored in
   divergent-thinking tests, and convergence, whether the paper closed a gap or loop in the field's map of
   concepts. They are nearly uncorrelated (0.10). Loop closing, a field-level Remote Associates item (one combination
   that fits a ring of already-linked concepts), loads on convergence (0.76) and not on surprise (−0.05).
2. **The four dimensions are not specific to computer science.** Refitted in each of 19 fields from 1993 to
   2019, disruption, surprise and impact come out the same in every field. Convergence does too in 16 fields; in
   biology, chemistry and mathematics it emerges clearly once a fifth dimension, reference and citation counts, is
   allowed. A model that holds the weights equal across fields fits nearly as well as one that lets them differ.
3. **Other established metrics add three dimensions, and confirm the four.** Adding nine metrics (atypical
   journal combinations, diversity of the fields a paper draws on and reaches, reference age, durability,
   sleeping beauty and patent citations) leaves the four dimensions as they were and adds interdisciplinarity,
   conventionality of journal combinations, and delayed recognition. Uzzi et al.'s atypical journal combinations,
   the most widely used novelty metric, share nothing with surprise, and drawing on distant fields shares nothing
   with convergence.
4. **Bridging is not the same as novelty.** A long line of work treats connecting what was apart as the source of
   novelty, from structural holes (Burt 2004) to atypical combinations (Uzzi et al. 2013) and surprising
   combinations brought by outsiders (Shi & Evans 2023). Here, joining parts of a field (convergence) and being
   unexpected (surprise) are independent: bridging is one route to creative work, not what makes work novel.
5. **The most-cited papers split into divergent and convergent.** All 2,262 landmarks (the most-cited
   0.01% of each year) are high on impact, and three-fifths are above the median on surprise, but they split on
   convergence: 655 in its top third and 1,014 in its bottom third. The vision architectures that joined separate
   lines of work, AlexNet, VGG, ResNet and Faster R-CNN, are high on convergence and above the median on
   surprise. Batch normalisation, word2vec and Adam were as surprising or more but closed no gap or loop; they started something new instead
   of joining what existed. Papers chosen by awards rather than citations differ: computer science best-paper and
   test-of-time winners close a gap about three times as often as the average paper (33–35% against 12%) and
   nearly twice as often as the most-cited 0.01% (18%). Citations and peer recognition agree on surprise but part
   ways on closing gaps.
6. **Opening a problem is the opposite of closing one.** Papers that independent work labels as opening a problem
   later research took up (Kedrick et al. 2026) score low on convergence: their median is the 23rd percentile, against
   the 50th for the average paper. Two sets of labels, built
   separately from different data, agree that opening and closing are opposite acts. Openers also score somewhat higher on
   surprise, but through new concept pairs and emerging topics; on model-based surprise alone they are about
   average. Opening problems drives progress, but closing gaps does too: 655 of the 2,262
   landmarks are in the top third of convergence.
7. **Disruption does not track novelty.** The CD index, widely read as a measure of breakthrough work, shares
   almost nothing with surprise or new concept pairs (loadings 0.04 and 0.04). It groups instead with short
   reference lists (−0.64) and fewer citations (−0.38). A decline in disruption (Park, Leahey & Funk 2023) cannot be
   read as a decline in novelty. The dimension is the same with the two published variants of the index built to
   remove these effects; the tie to short reference lists is built into every index that reads disruption from
   whether citers also cite the paper's sources.
8. **Novelty is a modest bet, not a high-risk, high-reward one.** Surprise and impact are uncorrelated (0.02). The
   most surprising tenth of papers are only 1.4 times as likely as the least surprising tenth to reach the top
   tenth of citations, and two-fifths of landmarks are below the median on surprise. Surprise is neither necessary
   nor sufficient for impact, and it pays off no more in papers that also close a gap. Papers high on surprise,
   convergence and disruption but low on impact are not overlooked work: they are small papers that stay
   little cited.
9. **Creativity metrics are not interchangeable.** Ten published metrics measure four nearly independent
   things, so a study's choice of novelty or innovation metric largely decides its conclusion. Counting new
   concept pairs, the most common choice, captures only part of model-based surprise.

## Introduction

Studies of scientific creativity use a growing set of metrics. Some read a paper's content at publication: how
many of its concept pairs are new (Uzzi et al. 2013; Wang, Veugelers & Stephan 2017), or how unexpected its
combination of concepts is to a model of the field (Shi & Evans 2023; Lockhart et al. 2026). Some read where the
paper sits in the field, such as whether it closes a gap between existing areas (Luo & Evans 2026). Others read
what later work did with it, such as the disruption index (Funk & Owen-Smith 2017; Wu, Wang & Evans 2019) and the
Foundation and Generalization shares (Fang & Evans 2025). Each is read as a measure of creativity, yet they
correlate only weakly.

The question matters for two reasons. A paper changes what a field believes only if its result was unexpected,
and only if the field then takes it up, so judging a paper's contribution needs metrics that separate surprise
from later uptake. And if the dimensions match how cognitive science describes creative thinking, the two fields
can share findings. Cognitive science distinguishes divergent thinking, producing ideas that depart from the expected (Guilford 1967; Torrance 1974), from convergent
thinking, finding the one idea that resolves a set of constraints, as in the Remote Associates Test (Mednick
1962). It defines a creative product as both original and valuable (Runco & Jaeger 2012).

We compute ten published metrics for every computer science paper of 2010–2019 in OpenAlex, an open database
of scholarly papers, and ask how many distinct things they measure. We use only published metrics, so the answer
does not depend on measures of our own making.

## Results

### Ten metrics measure four dimensions

A factor analysis of the ten metrics, each ranked within its publication year, finds four dimensions that
together account for 61% of the variation between papers (Fig. 2; Methods).

![Loadings of the ten metrics on the four dimensions](../../../data/shaky_foundations/figures/taxonomy_figures_v9_loadings.png)

*Figure 2.* **Ten creativity metrics load on four dimensions.** Each cell is the correlation between a metric
and a dimension (bold, 0.4 or more in size). The bottom row gives each dimension's share of the variation.
3,256,886 computer science papers, 2010–2019.

| Dimension | Defining metrics | What it captures | Cognitive science | Science of science |
|---|---|---|---|---|
| **Disruption** | disruption index, Generalization share; against reference count | Whether later work cites the paper without citing the work it built on | No direct counterpart | Disruption (Funk & Owen-Smith 2017) |
| **Surprise** | surprise, new concept pairs, emergence | How unexpected the paper's combination of concepts was to the field the year before | Originality in divergent thinking; surprise (Boden 2004) | Surprise under a model of the field (Shi & Evans 2023; Lockhart et al. 2026) |
| **Impact** | Foundation share, citations | Whether the paper is cited and later work builds on it rather than on its sources | Value, the second half of the standard definition of creativity (Runco & Jaeger 2012) | Citation impact |
| **Convergence** | loop closing, gap closing | Whether the paper closed a gap or loop in the field's map of concepts | Convergent thinking; remote association (Mednick 1962) | Convergence of separate areas (National Research Council 2014) |

The four are nearly independent: allowed to correlate, no two correlate by more than 0.19, and surprise correlates
with none of the others by more than 0.10.

**Surprise is divergent, convergence is convergent.** Surprise has no target: it scores how far a paper's
combination departs from what the field expected, as originality scores do in divergent-thinking tests.
Convergence has a target the field set before the paper appeared. In the field's map of concepts, a loop is a ring
of concepts already linked in pairs around an empty middle, and closing it takes one combination that fits all
those links at once, as a remote-associates item takes one word that fits every cue (*cottage, Swiss, cake →
cheese*). Loop closing loads on convergence (0.76) and not on surprise (−0.05). A gap is a space between two
clusters of concepts, closed by a single link across it; it loads mainly on convergence (0.75) and a little on
surprise (0.17). New concept pairs go the other way: toward surprise (0.71) and away from convergence (−0.15).

Two dimensions need a note on what they contain. Surprise uses only what was known when the paper appeared. We
leave out prescience (Lockhart et al. 2026), defined as surprise the year before publication minus surprise two
years after, because it shares a term with surprise and reads the field's later response to the paper. Disruption joins the disruption index and the Generalization share,
both of which count citers who ignore the paper's sources; neither measures how far those citers are from the
paper's field, and papers with few references and few citations score high almost by default.

### The same four dimensions appear in 19 fields

We built the ten metrics for every paper in the 19 top-level fields of OpenAlex from 1993 to 2019 (19.2
million papers), refitted the factor analysis in each field, and compared each field's dimensions with those of
all fields pooled. Agreement is measured by congruence, the similarity of two sets of loadings, where 1 means
identical and 0.95 is the usual bar for calling two dimensions the same.

Disruption, surprise and impact agree at 0.98 or more in every field (Fig. 3a). Convergence agrees at 0.95 or more
in 16 fields and at 0.90–0.92 in chemistry, biology and mathematics. For scale, two random halves of the same
field agree at 0.9996 or more, and data with the metrics shuffled reach at most 0.82.

The three lower values have one cause. These fields carry a fifth, weaker dimension, reference and citation
counts, that a four-dimension fit partly forces into convergence (Fig. 3c). Allowing a fifth dimension raises
convergence to 0.99 in all three. The structure is also stable over time: yearly fits agree at 0.82 or more,
and the lowest years are in chemistry and in environmental science, whose yearly samples are small (Fig. 3b).

The weights are also nearly the same: a model that forces equal weights in all fields fits almost as well as one
that lets them differ (Methods).

![The four dimensions across 19 fields](../../../data/shaky_foundations/figures/nature_cross_field_figure_v2_cross_field.png)

*Figure 3.* **The four dimensions recur across 19 fields.** **a**, Congruence of each field's dimensions
(OpenAlex, 1993–2019) with those of all fields pooled, weighting fields equally. Dots: four-dimension fits, with
95% bootstrap intervals (mostly narrower than the dots). Open circles: five-dimension fits. Grey band: the range
reached by data with each metric shuffled. Dashed line: 0.95. **b**, Convergence congruence for each field and
year (grey), with three fields highlighted. **c**, Loadings on the fifth dimension of a five-dimension fit.

### Disruption does not depend on the version of the index

Two published variants of the disruption index were designed to remove its dependence on citation counts and
reference lists: one drops the papers that cite only the references (Bornmann et al. 2020; Leydesdorff, Tekles &
Bornmann 2021), the other counts a citer as building on the sources only if it cites at least five of them
(Bornmann et al. 2020). We recomputed both from the OpenAlex citation graph. The first halves the index's
correlation with citations (−0.26 to −0.12). Neither weakens its tie to short reference lists; the second
strengthens it, since a paper with fewer than five references scores the maximum by construction. With either
variant, or both, the disruption dimension agrees with the original at 0.98 or more and the other three are
unchanged. The tie to reference length is built into every index that reads disruption from whether citers also
cite the paper's sources: the longer the reference list, the more likely a citer shares one of them.

### Nine more metrics add three dimensions

To ask what the ten metrics miss, we added nine more from the science-of-science literature and refitted the
analysis on the 3.1 million papers that have all nineteen (Fig. 4; Methods). The nine are: atypical and
conventional journal combinations among a paper's references (Uzzi et al. 2013); the diversity of the fields a
paper cites and of the fields that cite it (Stirling 2007; Porter & Rafols 2009); the mean age of its references
and how widely those ages spread (Mukherjee et al. 2017); how late in its life it is cited (citation half-life)
and whether it was a sleeping beauty, ignored before a late rise (Ke et al. 2015); and how many patents cite it
(Marx & Fuegi 2020).

Seven dimensions now beat shuffled data, and together they account for 59% of the variation. The original four
come out as before (congruence 0.97–0.99 with the ten-metric ones), and three are new:

| Dimension | Defining metrics | Share of variation |
|---|---|---|
| Disruption | disruption index, Generalization share; against reference count | 10.9% |
| **Interdisciplinarity** | diversity of citing fields, diversity of cited fields | 9.3% |
| **Conventionality** | typical journal combinations (median and 10th percentile) | 9.0% |
| Surprise | surprise, new concept pairs, emergence | 7.9% |
| Impact | Foundation share, citations, patent citations; against reference age | 7.9% |
| **Delayed recognition** | citation half-life, sleeping beauty | 7.4% |
| Convergence | loop closing, gap closing | 6.5% |

Two results bear on how creativity is measured. Uzzi et al.'s atypical journal combinations, the most widely used
novelty metric, share nothing with surprise (loadings 0.00 and −0.01): which journals a paper cites together and
which concepts it combines are different things. And drawing on distant fields shares nothing with convergence
(−0.06): citing widely is not the same as joining parts of a field.

The rest fall where one would expect. Patent citations join impact (0.54), so in computer science uptake by
industry follows uptake by science, and papers that cite recent work have more impact (−0.50 for reference age).
No two dimensions correlate by more than 0.24.

![Loadings of nineteen metrics on seven dimensions](../../../data/shaky_foundations/figures/factors_extended_v5_loadings.png)

*Figure 4.* **Nineteen metrics load on seven dimensions.** Rows above the line are the ten original metrics;
rows below are the nine added. Each cell is the correlation between a metric and a dimension (bold, 0.4 or more
in size). 3,146,877 computer science papers, 2010–2019.

### Counting new concept pairs adds no dimension

The share of a paper's concept pairs that no earlier paper contains is the most widely used novelty metric. It
forms no dimension of its own: it loads on surprise, and stays there when a fifth dimension is forced. Counting
which pairs are new captures part of what surprise captures, but not all of it.

### The most-cited papers had high impact and were mostly surprising, but split on convergence

We call a paper a landmark if it is among the most-cited 0.01% of computer science papers of its year; 2,262 of
these are in the sample. All are above the median on impact and three-fifths are above the median on surprise, but
they are spread on convergence (median 38th percentile).

![Surprise against convergence](../../../data/shaky_foundations/figures/taxonomy_figures_v9_surprise_vs_convergence.png)

*Figure 5.* **The most-cited papers were mostly surprising, but only some were convergent.** All papers' surprise
against convergence (grey), with landmarks in blue and the best known labelled.

The split follows the kind of contribution (Fig. 5). The vision architectures that joined separate lines of work,
AlexNet, VGG, ResNet and Faster R-CNN, are high on convergence and above the median on surprise, as is the
variational autoencoder. Batch normalisation, word2vec and Adam were more surprising but closed no gap or loop:
they introduced a new combination without joining existing areas. GloVe was neither surprising nor convergent.

Percentiles of the best-known landmarks.

| Paper | Surprise | Convergence | Disruption | Impact |
|---|---|---|---|---|
| AlexNet | 80 | 96 | 80 | 99 |
| VGG | 60 | 91 | 57 | 100 |
| ResNet | 99 | 90 | 63 | 100 |
| Faster R-CNN | 69 | 96 | 13 | 99 |
| VAE | 59 | 97 | 73 | 100 |
| GCN | 46 | 62 | 27 | 98 |
| BatchNorm | 96 | 34 | 76 | 100 |
| word2vec | 93 | 7 | 73 | 100 |
| Adam | 84 | 3 | 80 | 100 |
| GloVe | 5 | 17 | 63 | 100 |

### Award-winning papers close gaps more often than the most-cited

Defining landmarks by citations ties them to impact, so their high impact is true by definition. The citation-based
profile does not depend on the cutoff or the citation window: at the top 0.01%, 0.1% or 1% of each year, by
citations to 2025 or by citing papers within five years, landmarks sit at the 54th–60th percentile on surprise and
the 38th–42nd on convergence.

Papers chosen by peers rather than citations look different. We scored four sets of award-winning papers against
papers of their own field and year: computer science best-paper awards (1996–2019), computer science test-of-time
awards (papers from 2010–2016), the PNAS Cozzarelli Prize, given each year to papers in six areas of science
(2006–2019), and papers behind Nobel Prizes in physics, chemistry and medicine (1993–2007). Because nine in ten
papers close no gap, the convergence percentile is mostly ties, so we report the share of papers that close a gap.

Median percentiles, and the share of papers that close a gap.

| | CS best paper | CS test of time | Cozzarelli Prize | Nobel Prize |
|---|---|---|---|---|
| Papers | 710 | 75 | 76 | 32 |
| Impact | 87 | 99 | 92 | 98 |
| Surprise | 69 | 65 | 53 | 82 |
| Disruption | 30 | 23 | 21 | 20 |
| Close a gap | 33% | 35% | 28% | 31% |
| Average paper, same field and year | 12% | 11% | 18% | 19% |
| Most-cited 0.01%, same fields | 18% | 18% | 19% | 15% |

In computer science every difference from the average paper holds after correcting for the number of tests, except
convergence as a percentile: winners of both awards are high on impact and surprise, low on disruption, and close a
gap 2.8 times (95% interval 2.6–3.1) and 3.0 times (2.1–4.0) as often as the average paper. They also close gaps
more often than the most-cited 0.01%, 0.1% and 1% of computer science papers, so the difference is not a matter of
citations. The prize sets in other sciences are small. Both are high on impact; Cozzarelli papers are low on
disruption and Nobel papers high on surprise, all holding after correction. Both close gaps about 1.5 times as often
as the average paper, but with so few papers the difference is not significant after correction.

Over 1996–2019, computer science best papers became less disruptive: their median fell from the 53rd percentile in
1996–2001 to the 27th in 2014–2019, a decline of 0.7 points a year within venues (venue-clustered, significant
after correction). Their gap-closing premium held in every period (4.0, 2.9, 2.8 and 2.7 times the average paper).
Impact rose and then fell (81, 90, 92, 83), and surprise and gap closing show no trend.

### Surprise predicts citations only modestly

Being among the most-cited tenth of papers in a year becomes more likely with surprise, rising steadily from 8.3%
in the bottom tenth of surprise to 11.8% in the top tenth (1.4 times). Closing a gap makes no difference (10.0%
either way), and surprise pays off no more in papers that close a gap than in those that do not: the gain in
the odds of reaching the most-cited 1% per step of surprise is the same in both (interaction odds ratio 0.97, not significant).

Papers can score high on surprise, convergence and disruption yet low on impact. There are 6,330 such papers
(bottom fifth on impact, top fifth on the other three), more than the 5,211 expected if the dimensions were
independent. They are small papers, with a median of 10 references against 22 for other papers. Their short
reference lists push disruption up. They are cited less by 2025 than other low-impact papers, and none reached
the most-cited tenth: they are not work that was overlooked and found later.

### Papers that opened a problem score low on convergence

Kedrick et al. (2026) label papers that opened a problem later work took up; 4,320 are in the sample. Compared
with the average paper, they are clearly less convergent and somewhat higher on surprise, and no different on
disruption or impact.

| | Problem-openers | Average paper |
|---|---|---|
| Convergence, median percentile | 23 | 50 |
| Close a gap | 9% | 12% |
| Surprise, median percentile | 60 | 50 |
| Contain a new concept pair | 47% | 28% |
| Model-based surprise alone, median percentile | 48 | 50 |
| Disruption, median percentile | 51 | 50 |
| Impact, median percentile | 52 | 50 |

Their higher surprise does not come from improbable combinations: on model-based surprise alone they are about
average. It comes from new concept pairs and from lying near newly forming topics. Opening a problem, in these
data, means working where a topic is just forming and leaving its gaps open, not making a combination the field's
model finds unlikely. Some of the new-pair gain is built in: by Kedrick et al.'s own definition, every opener
contains a new concept pair.

## Discussion

For cognitive science, surprise and convergence are the divergent and convergent modes of producing an idea, and
impact is its value. For the science of science, surprise is how far a paper moved the field's expectations,
convergence is one way of doing so (joining parts of the field that had been apart), impact is how many took the
work up, and disruption is whether they took it up without its sources.

For a researcher, the results say two things. Aiming for surprise is reasonable, since
surprising papers are more often highly cited, but it is far from sufficient, since most surprises are never
taken up. And there are two routes to the most-cited papers: starting something new, or joining lines of work
that had been apart.

What these metrics cannot yet separate is surprise from the field's later acceptance of it: the one published
metric of that, prescience, is built from surprise itself, so we left it out.

## Limitations

- **Scores are field-relative.** The four dimensions and their weights recur in all 19 fields, but each metric is
  ranked within its field and year, so a score says how a paper compares with its own field. The landmark and
  problem-opener analyses cover computer science of 2010–2019 only.
- **Each new dimension rests on two closely related metrics.** The two journal-combination scores come from the
  same pair scores, the two diversity scores share one map of fields, and half-life and the sleeping-beauty
  coefficient share one citation history. Our journal-combination scores use each year's computer science papers
  as the reference set, not all of science.
- **Convergence reads coarse concept tags.** It captures joining broad areas of a field, not combining methods
  within one area, which is why tools such as Adam and GloVe score low on it.
- **Convergence rests on a minority of papers.** 12% close a gap and 0.8% close a loop; the gap and loop labels
  come from a slightly different set of papers (ours contains 86% of the papers they label), so some papers may
  score zero wrongly.
- **The sample leans toward cited papers and is broadly defined.** Papers need at least five citations within five
  years, and OpenAlex's computer science tag includes software papers from other fields.
- **The names are interpretations** of constructs defined for people solving tasks, not for papers.

## Methods

**Sample.** OpenAlex papers tagged with the top-level concept Computer Science and published in 2010–2019 (31.4
million), of which 3,256,886 have all ten metrics. The binding constraints are the Foundation and
Generalization shares, which need at least five citations within five years, and the surprise scores.

**Metrics.** Each enters the analysis as a percentile rank within its publication year.

| Metric | What it measures | Source |
|---|---|---|
| Surprise | How unexpected the paper's set of concepts is to a model of the field trained on the year before publication | Shi & Evans (2023); Lockhart et al. (2026) |
| Emergence | How close the paper's topic lies to newly forming topic clusters | Lockhart et al. (2026) |
| Gap closing | Size of the largest gap between concept clusters that the paper's concepts bridge | Luo & Evans (2026) |
| Loop closing | Size of the largest loop of concepts that the paper's concepts close | Luo & Evans (2026) |
| New concept pairs | Share of the paper's concept pairs that no earlier paper contains | Uzzi et al. (2013); Wang, Veugelers & Stephan (2017) |
| Disruption index | Whether the paper's citers cite it instead of its references | Funk & Owen-Smith (2017); Wu, Wang & Evans (2019) |
| Generalization share | Share of citers with no link to the paper's references or its other citers | Fang & Evans (2025) |
| Foundation share | Share of citers more linked to the paper's other citers than to its references | Fang & Evans (2025) |
| Citations | Citations within five years (log) | Garfield (1955) |
| References | Length of the reference list (log) | — |

**Surprise.** A model of which concepts appear together is trained on each year of OpenAlex. A paper's surprise
is how much less likely its set of concepts is under the model of the year before publication than the popularity
of each concept alone would predict (minus the log of the ratio).

**Gap and loop closing.** For each year, the concepts of computer science are placed in a map by similarity, and
the map's gaps (spaces between clusters) and loops (rings of concepts around an empty middle) are found with
persistent homology, a method that measures how long each gap or loop survives as more links are added. A paper
closes one if it appears that year and its concepts include every concept of the link that closes it. Its score
is the size of the largest gap or loop it closes, as a percentile within year, and 0 if it closes none.

**New concept pairs.** Pairs of a paper's OpenAlex concepts below the top two levels; a pair is new if no paper
from an earlier year contains it.

**Disruption index.** Of the papers within five years that cite the paper or its references, $I$ cite the paper
but none of its references, $J$ cite both and $K$ cite only the references; the index is $(I - J)/(I + J + K)$.

**Foundation and Generalization shares.** For each citer within five years, count the references it shares with
the paper ($u$) and the paper's other citers it cites ($d$). A citer is Foundation if $d > u$ and Generalization
if $u = d = 0$.

**Factor analysis.** Principal-component factoring of the correlations between the ten ranks, keeping
dimensions that beat those found in shuffled data (parallel analysis: eigenvalues 2.07, 1.60, 1.24 and 1.14
against 1.00), with varimax rotation. Correlations between dimensions come from a promax rotation. Each paper's
score on a dimension is a regression score, reported as a percentile.

**Fields.** The same ten metrics for papers in each of the 19 top-level OpenAlex fields, 1993–2019, with the
same requirements as for computer science; a paper tagged with several fields enters each. Gap and loop closing
use the labels of Luo & Evans (2026) for each field; they are missing for biology and medicine before 2005.
Each field is fitted on a random 500,000 papers, ranked within field and year. The reference is a fit to 200,000
papers from every field pooled. Dimensions are matched one to one by congruence (Lorenzo-Seva & ten Berge 2006).
Intervals come from 200 bootstrap resamples. Yearly fits use up to 100,000 papers per field and year.

**Testing equal weights across fields.** A multi-group exploratory structural equation model (Asparouhov &
Muthén 2009) on each field's correlations: four dimensions with every loading free fit all fields (CFI 0.956,
RMSEA 0.072); constraining loadings to be equal across fields lowers CFI by 0.007, within the 0.01 usually taken
to mean the loadings are the same (Chen 2007), and lowers RMSEA to 0.044. Oblique rotation (promax), percentiles within year
across all fields, and keeping only papers cited five or more times give the same field-by-field results.

**Disruption variants.** From the OpenAlex citation graph, for each paper, the citers within years 1–5 after
publication, whether each cites the paper, and how many of its references each cites. This reproduces the
standard index exactly for 98.9% of papers. The variants are $(I - J)/(I + J)$ and the index with $J$ and $K$
counting only papers that cite at least five of the references.

**Added metrics.** All from OpenAlex for the computer science sample, ranked within publication year.
*Journal combinations*: for each year, the pairs of journals among each paper's references, counted against ten
reshufflings of reference journals among that year's papers that keep each reference's publication year; each
pair's z-score is its observed count minus the reshuffled mean, over the reshuffled spread (at least 1); a paper's
conventionality is the median z of its pairs and its atypicality the 10th percentile (Uzzi et al. 2013).
*Diversity*: $\sum_{i,j} p_i p_j d_{ij}$ over the shares $p$ of a paper's references (or of its citers within five
years) in each of 284 OpenAlex subfields (each paper's top-scoring level-1 concept), with $d_{ij}$ one minus the
cosine similarity of the subfields' citing profiles (Stirling 2007; Porter & Rafols 2009). *Reference age*: mean
and coefficient of variation of publication year minus reference year (Mukherjee et al. 2017). *Half-life*: the
age at which a paper has received half of its citations to 2022, the last complete year (Burton & Kebler 1960). *Sleeping beauty*: the
coefficient $B$ of Ke et al. (2015) over the same window. *Patent citations*: distinct US patents citing the paper
in Reliance on Science (Marx & Fuegi 2020).

**Interaction.** Logistic regression of being among the year's most-cited 1% on the four dimensions (standardized
regression scores), whether the paper closes a gap or loop, and surprise times closing.

**Landmarks.** The most-cited 0.01% of all computer science papers of each year by citations to 2025. Where
OpenAlex holds several records of one paper, the most-cited record is used.

**Award-winning papers.** Computer science best-paper awards from a public compilation (1,061 papers, 1996–2019),
and test-of-time awards from NeurIPS, ICML, ICLR, CVPR, ICCV, ECCV, ACL, KDD, SIGIR, the Web Conference, SIGMOD,
VLDB and SIGCOMM (98 papers published 2010–2016), taken from the award pages; where a page gives no publication
year, we use the award year minus ten. PNAS Cozzarelli Prize papers (79, 2006–2019) from the yearly
announcements. Nobel Prize papers in physics, chemistry and medicine published 1993–2007 (34), as identified in
public replication data (Kedrick et al. 2026) from a dataset of Nobel laureates' publications. Papers are found in
the OpenAlex snapshot by title, allowing a year either way, by DOI (from the announcements or from Crossref title
search) or by Microsoft Academic Graph identifier, taking the most-cited record. Each is scored within its field and
year in the 19-field data, with the loadings pooled across fields; Cozzarelli papers are assigned to the field that
matches their prize area. Medians are tested against the 50th percentile with sign tests, gap shares against the
expected share given each paper's field and year, and against the most-cited papers of the same fields with
two-proportion tests; intervals are from 2,000 bootstrap resamples, and p-values are Holm-adjusted within each award
set. Trends are least-squares slopes on publication year with venue fixed effects and venue-clustered standard
errors. 710 best-paper, 75 test-of-time, 76 Cozzarelli and 32 Nobel papers are scored.

**Citations and problem-openers.** Highly cited means the top tenth by citations to 2025 within year. Problem-opener
comparisons use the labels of Kedrick et al. (2026), matched to OpenAlex. Percentiles for labelled papers are
against the full sample; model-based surprise and new pairs are the raw metrics, ranked within year.

**Data.** Disruption, citations and references come from the full OpenAlex citation graph. The Foundation and
Generalization shares (Fang & Evans 2025, Zenodo 10.5281/zenodo.23817258), surprise and emergence
(Lockhart et al. 2026) and gap and loop closing (Luo & Evans 2026) were shared by their authors. Problem-opener
labels are from Kedrick et al. (2026, Zenodo 10.5281/zenodo.15694240).

## References

- Asparouhov, T. & Muthén, B. (2009). Exploratory structural equation modeling. *Structural Equation Modeling*
  16, 397–438.
- Boden, M. A. (2004). *The Creative Mind: Myths and Mechanisms* (2nd ed.). Routledge.
- Bornmann, L., Devarakonda, S., Tekles, A. & Chacko, G. (2020). Are disruption index indicators convergently
  valid? The comparison of several indicator variants with assessments by peers. *Quantitative Science Studies*
  1, 1242–1259.
- Burt, R. S. (2004). Structural holes and good ideas. *American Journal of Sociology* 110, 349–399.
- Burton, R. E. & Kebler, R. W. (1960). The "half-life" of some scientific and technical literatures.
  *American Documentation* 11, 18–22.
- Chen, F. F. (2007). Sensitivity of goodness of fit indexes to lack of measurement invariance. *Structural
  Equation Modeling* 14, 464–504.
- Fang, H. & Evans, J. (2025). Generalization and the rise of system-level creativity in science.
  arXiv:2510.03240.
- Funk, R. J. & Owen-Smith, J. (2017). A dynamic network measure of technological change. *Management Science*
  63, 791–817.
- Garfield, E. (1955). Citation indexes for science. *Science* 122, 108–111.
- Guilford, J. P. (1967). *The Nature of Human Intelligence*. McGraw-Hill.
- Ke, Q., Ferrara, E., Radicchi, F. & Flammini, A. (2015). Defining and identifying Sleeping Beauties in science.
  *Proceedings of the National Academy of Sciences* 112, 7426–7431.
- Kedrick, K. et al. (2026). Opening knowledge gaps drives scientific progress. arXiv:2509.21899.
- Leydesdorff, L., Tekles, A. & Bornmann, L. (2021). A proposal to revise the disruption indicator. *Profesional
  de la información* 30, e300121.
- Lockhart, J. W., Sourati, J., Shi, F. & Evans, J. (2026). China leads scientific trends; the West launches
  new ones. arXiv:2603.01117.
- Lorenzo-Seva, U. & ten Berge, J. M. F. (2006). Tucker's congruence coefficient as a meaningful index of factor
  similarity. *Methodology* 2, 57–64.
- Luo, J. & Evans, J. (2026). Hole-filling labels for OpenAlex fields, 1993–2019.
- Marx, M. & Fuegi, A. (2020). Reliance on science: Worldwide front-page patent citations to scientific articles.
  *Strategic Management Journal* 41, 1572–1594.
- Mednick, S. A. (1962). The associative basis of the creative process. *Psychological Review* 69, 220–232.
- Mukherjee, S., Romero, D. M., Jones, B. & Uzzi, B. (2017). The nearly universal link between the age of past
  knowledge and tomorrow's breakthroughs in science and technology: The hotspot. *Science Advances* 3, e1601315.
- National Research Council (2014). *Convergence: Facilitating Transdisciplinary Integration of Life Sciences,
  Physical Sciences, Engineering, and Beyond*. National Academies Press.
- Park, M., Leahey, E. & Funk, R. J. (2023). Papers and patents are becoming less disruptive over time. *Nature*
  613, 138–144.
- Porter, A. L. & Rafols, I. (2009). Is science becoming more interdisciplinary? Measuring and mapping six
  research fields over time. *Scientometrics* 81, 719–745.
- Runco, M. A. & Jaeger, G. J. (2012). The standard definition of creativity. *Creativity Research Journal* 24,
  92–96.
- Shi, F. & Evans, J. (2023). Surprising combinations of research contents and contexts are related to impact
  and emerge with scientific outsiders from distant disciplines. *Nature Communications* 14.
- Stirling, A. (2007). A general framework for analysing diversity in science, technology and society.
  *Journal of the Royal Society Interface* 4, 707–719.
- Torrance, E. P. (1974). *Torrance Tests of Creative Thinking*. Scholastic Testing Service.
- Uzzi, B., Mukherjee, S., Stringer, M. & Jones, B. (2013). Atypical combinations and scientific impact.
  *Science* 342, 468–472.
- Wang, J., Veugelers, R. & Stephan, P. (2017). Bias against novelty in science: A cautionary tale for users of
  bibliometric indicators. *Research Policy* 46(8), 1416–1436.
- Wu, L., Wang, D. & Evans, J. A. (2019). Large teams develop and small teams disrupt science and technology.
  *Nature* 566, 378–382.
