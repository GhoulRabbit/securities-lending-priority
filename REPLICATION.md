# Reproducing the securities loan study

## Run from the repository root

Use CPython 3.12 with assertions enabled. The only nonstandard package reads the vintage binary XLS sheets. A fresh virtual environment is sufficient.

```sh
python -m pip install -r requirements.txt
python -B code/run.py --out ../my-soma-results
```

For an offline rerun after downloading the files, add `--offline`. For byte-for-byte source verification add `--strict`. Point `--cache` to any folder with the 26 files named as in [sources.json](data/sources.json). The default cache is a sibling directory named soma-raw. If the output argument is omitted the program writes to results/. Run `python -B code/verify.py` for the auction tests alone. To typeset the paper, run XeLaTeX on paper.tex twice with Times New Roman and TeX Gyre Termes Math installed. PDF metadata may change on recompilation.

The data collector makes one sequential request per missing file. It never transmits any local data. It checks every SHA-256 digest. In ordinary mode a regenerated file with new metadata can pass only when the checksum over the entire sorted parsed panel agrees. Run the strict check to disallow that exception. A changed record stops replication. For an independent folder comparison, [REPRODUCED.txt](REPRODUCED.txt) lists output digests. Use a checkout with unmodified line endings.

## Data and attribution

The Federal Reserve Bank of New York publishes [Securities Lending Operations](https://www.newyorkfed.org/markets/desk-operations/securities-lending), [Markets Data APIs](https://markets.newyorkfed.org/static/docs/markets-api.html) and [Historical Transaction Data](https://www.newyorkfed.org/markets/omo_transaction_data). The program reads 2021 Q3 through 2024 Q3. Each quarter has one transaction workbook and one JSON extract from the detailed operation results endpoint. Raw inputs stay in the local cache. Use is subject to the Bank's [Terms of Use](https://www.newyorkfed.org/privacy/termsofuse). The aggregate files and discussion are the author's analysis, independent of the Bank. The Bank has not endorsed this paper. Source records remain subject to the original terms. The archive places no additional restrictions on the Bank's content.

The [Program Terms and Conditions](https://www.newyorkfed.org/markets/sec_terms) and [FAQs: SOMA Securities Lending Program](https://www.newyorkfed.org/markets/sec_faq.html) supply the institutional setting. The article distinguishes the explicit modeling choices on ties, order, hidden demand and settlement from the program terms. The sample is a fixed historical window.

## Processing

1. [source.py](code/source.py) verifies the inputs. [panel.py](code/panel.py) converts par to integer millions, rates to integer basis points, money to $100 units and dates to ISO. Before selection, it reconciles every date and security across sources, and both totals within every operation. Weighted award rates are used only as a check.
2. [est.py](code/est.py) preserves the whole day as the sampling unit. It drops the preliminary window, six dates with multiple operations, and one date with a capacity conflict. All earlier lines can still enter the legacy inventory calculation. Name consolidation is one-to-one within each day. Only the optional inventory analyses use a mapping across dates. The main tests retain zero-premium issues in the dealer lists.
3. [guard.py](code/guard.py) computes the sufficient thresholds, integer bids and subset-compatible profiles. [exact.py](code/exact.py) computes the sharp serial thresholds, stock constraints and fixed-block subset sums. [timing.py](code/timing.py) withholds selected information from the later-lot count, leaving all orders in place.
4. [audit.py](code/audit.py) checks both boundaries with direct inequalities, the lowest crossing score and unlinked original counterparty names. [verify.py](code/verify.py) enumerates small books, checks fixed-size bids and inventories, and compares changed portfolios against the predicted crossings in serial and proportional simulations. The random seed for simulated paths is 420135.
5. [shares.py](code/shares.py) uses rational augmenting paths, binding cuts, integer matching and a deterministic rounding check. Seed 21917 generates the 500 networks checked against every subset. [report.py](code/report.py) writes the aggregates. Rates, priority comparisons, dollar endpoints, flow and tabulation use integers or rational numbers after data parsing. Display rounding is applied at the end.

## Files and units

* [sample.json](results/sample.json) and [exclusions.csv](results/exclusions.csv) explain the sample. Lines count loans. A cell is a date and security. Dealers count dealer-days. Par is in millions of US dollars. Scheduled means original-term charges on reported market values. Extra means above five basis points. Late returns are identified by comparing actual return with original maturity.
* [cuts.csv](results/cuts.csv) contains the dollar results and both rounding endpoints. Each tick is one basis point on $1 million par. The value per tick uses a common market price for that issue and date at the midpoint of the price intervals' intersection. The denominator of pct_full is the corresponding full-issue premium. The denominator of pct_all is the premium on all lines calculated from observed market values.
* [timing.csv](results/timing.csv) gives the value of the late-loan information. [daily.csv](results/daily.csv) has one row per retained operation. [segments.csv](results/segments.csv) includes calendar windows, regimes, issue types, returns and omission of the largest dates. Date counts for issue-based subgroups may overlap. [differences.csv](results/differences.csv) counts differences calculated before rounding.
* [sharing.csv](results/sharing.csv) reports the joint and separate dollar maxima as paid and solo. The column whole is their ratio. The column ratio is the minimum across dealer subsets and witness gives the size of an attaining set. The column fraction is the smallest realized relative share for one deterministic rounding, worst is the largest dollar deficit relative to the common target, any_zero counts dealers missed by that rounding and must_zero is the sharp minimum number missed by any deterministic schedule. [joint.json](results/joint.json) summarizes the flow calculations.
* [checks.json](results/checks.json) reports finite checks. positive_pairs counts combinations of a premium full issue, its winning dealer and a positive-supply rationed issue. The two next_fails counts include only cases with a positive retained mass. A failing sufficient test leaves a change uncertified. The sharp threshold applies only in the serial completion class.

## Method keys

| Key | Calculation |
| --- | --- |
| premium | All excess fees on fully served issues, an upper comparison |
| blank | Require room for all rejected quantities even beyond the issue cap |
| clip | Truncate the preceding requirement at the local ceiling |
| spare | Also use unused supply, the principal estimate |
| lot | Assume unit priority even at a sellout |
| sharp | Sharp serial result with free daily capacity in the stated class |
| blocks | Maximal cuts under spare with disclosed line sizes fixed |
| onebp | If feasible, take all rates to the floor, otherwise cut positive spreads to one tick per lot only when this passes |
| continuous | Use the full continuous interval of hidden scores |
| margin, coarse | Allow 0.1 or 1 bp pairwise ranking slack |
| past, plus | Use earlier loans alone or also the outstanding amount to bound unused room under spare |
| clipplus, lotplus | Use the latter room estimates with clip or lot |
| box | Serial model with separate upper bounds for old positions and linked new-award ceilings |
| one | Add individual opportunities with other bids fixed, an infeasible joint benchmark in general |
| payer | Omit floor-only winners from the crossing test, a diagnostic without the safety claim |

The primary policy accepts any distribution of cuts within the certified issue budget. To demonstrate a concrete repricing the code cuts high dealer expenditure first and keeps original schedules when unchanged. The sharing calculation instead distributes that same budget by the criterion in Proposition 5.1.
