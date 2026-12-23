# 2026-12-22 19:42 — Big Four paper: figures, captions, abstract and outline

## Summary
Turned the 14-metric, four-dimension ("Big Four") results into a paper draft. The six camera-ready figures are now in
Evans style with larger text, numbered by their order in the paper. Every caption in the shared Google Doc is
written, including Table 1. The abstract and outline are rebuilt around one question: does science reward the work
that makes its breakthroughs possible?

## Tasks completed
- **Metric names**: the custom disambiguating names were reverted to the published ones in the Google Doc table and
  the figures. The table's dimension column now follows the five factors.
- **Google Doc cleanup**: replaced out-of-date numbers, outline items and captions. Wrote captions for every
  figure, including commentary on which title keywords are both disruptive and high-impact (discovery, device).
- **Overview figure** (`evans_fig1_overview.py`): the heatmap moved to panel a (left) and the cards to b. At 1.5x
  text, the metric names are coloured by factor in place of the crowded block labels. The cards no longer show the
  field. Long field names wrap. There is more space between a and b, and panel c is titled "Breakdown by
  scientific field".
- **Landscape figure** (new `evans_fig_landscape.py`, run `evans_fig_landscape_v1`): 2-D log2 enrichment maps on
  surprise x convergence for (a) award winners against a 240k-paper background and (b) gap-opening papers against
  all Kedrick-labelled papers. A dashed line marks where gap-closing papers begin (convergence 0.747). This
  replaced the old award scatter and open/close figures on the site and in the doc. A third panel for closers was
  dropped because it was circular.
- **Paper-type figure** (new `evans_fig_paper_types.py`, run `evans_fig_paper_types_v1`), after Fang & Evans
  (arXiv 2510.03240): (a) the above-median/below-median keyword ratio on disruption against impact, for 12 title
  keywords; (b) keyword share per decile for six keywords.
- **Award trend figures** regenerated on `award_profile_v3` (681 CS best papers; disruption trend about −1 point a
  year, P < 0.001) as `award_trends_figure_v3`.
- **Decluttered all figures**: removed the grey footnote lines and jargon panel titles. The landscape figure lost
  its contour line.
- **Larger text**: `save_camera_ready(..., font_scale, paper_figure)` in `evans_style.py`. All figures use 1.5x,
  with layouts reflowed so nothing collides (loadings column title "Reference list", wrapped legends, more
  small-panel spacing).
- **Numbering by paper order**: camera_ready now holds fig1_overview, fig2a_cs_best_paper, fig2b_all_prizes,
  fig3_paper_types, fig4_loadings and fig5_landscape (.png/.pdf). Figures 1 and 4 were swapped at the user's
  request, along with their doc captions. Superseded numbered files went to camera_ready/archive/.
- **Table 1 caption** written, with each source linked to its paper (DOI or arXiv).
- **Award profiles**: the S x C thirds support two award profiles (high-S-high-C 23%, high-S-low-C 20%, against 11%
  by chance). The low-S-high-C profile (4.8%) is not supported.
- **Abstract**: drafted with the user in their register. The narrative runs: question → Big Four → award profile
  (impact, surprise, gap closing, low disruption, falling over time) → disruption tracks tool use → winners include
  gap openers and closers, so surprise is the shared trait → AI scientists emulating winners would miss stepping
  stones such as tools.
- **Outline** revised to match the abstract (results merged into three points; background grouped by factor).
- **Site**: landscape figure added, Figure 3 caption updated, pushed.

## Files
- New: `src/shaky_foundations/scripts/evans_fig_landscape.py`, `evans_fig_paper_types.py`; configs
  `evans_fig_landscape.yaml`, `evans_fig_paper_types.yaml`, `award_trends_figure_v3.yaml`.
- Modified: `evans_style.py`, `evans_fig1_overview.py`, `evans_fig3_loadings.py`, `award_trends_figure.py`, their
  configs, `docs/reports/2026-12-12_creativity_taxonomy_lockhart/report_site.md/html`.

## Decisions and insights
- Keep "rewards" claims descriptive: the award analysis profiles winners and does not model selection. Surprise is
  the trait winners consistently share (median 60th–80th percentile across sets). Convergence is split among them:
  they close gaps 1.5–3x as often as other papers, but the median sits near the 50th percentile.
- Awards do not overlook gap-opening work (winners are over-represented among high-S, low-C papers). The stepping
  stone the data supports is tools, through disruption.
- Figure rules (saved to memory): no footnote lines, plain panel titles, captions carry the explanation.

## Open
- The site still links to the old camera-ready file names, and the doc images need re-pasting with the numbered
  files.
- Still awaiting the user's decision on the misdated Yalow Nobel paper. The ICLR re-analysis is on hold.
- Next: set up the Overleaf project (Nature format) from the Google Doc.
