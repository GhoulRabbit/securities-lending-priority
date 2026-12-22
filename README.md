# How much can securities lending bids fall without changing any loan?

Zirun Nie · Qiuzhen College, Tsinghua University · 19 December 2026 · v1.0

[Paper](paper.pdf) · [Auction replay and daily estimates](https://ghoulrabbit.github.io/securities-lending-priority/) · [Source](paper.tex) · [Replication](REPLICATION.md) · [Run record](REPRODUCED.txt) · [Cite](CITATION.cff)

## Effects of a lower bid on allocations of other securities

Can a lower fee on a fully served security cost a dealer a different loan?

Yes. The New York Fed's SOMA securities lending program processes issues in order of their weighted average bid rates. If a lower bid pushes a note behind a bill, another winner of the note may now have room to take the bill. That other dealer can affect the outcome even if it already pays the minimum on the note.

The paper asks which reductions would preserve the whole dealer-by-security allocation given public disclosures and specified auction rules. No dealer values or forecasts are required.

* A dealer's other loans limit the priority at which an undisclosed bid can change an award. The resulting fee reductions can be taken together, or by any subset of dealers.
* Under fixed unit priority we characterize the exact robust reduction for an explicit class of unobserved capacities and blocked orders. Under more flexible tie rationing we give a sufficient test. The assumptions on hidden bids and priorities matter.
* The 738 daily operations from October 2021 through September 2024 have $22.64 million in fees above the minimum on fully served issues. The main test covers $18.43 million, or 81.42%. Omitting the information from later awards lowers this amount to $5.98 million. Keeping every disclosed line size fixed gives $18.32 million.
* On 11 days it is impossible within the main certificate for all dealers with positive unilateral opportunities to save even one price increment each. On July 26, 2023 nine dealers could each claim three ticks individually, but only three ticks were available to them together.

These figures hold other orders and borrowing limits fixed and use scheduled charges. They measure a retrospective opportunity under the specified model. Bids were submitted before all these data became available.

## Evidence

[Fee bounds](results/cuts.csv) · [Value of later loans](results/timing.csv) · [Daily estimates](results/daily.csv) · [Dealer sharing](results/sharing.csv) · [Subsamples](results/segments.csv) · [Independent checks](results/checks.json)

Sources are the Federal Reserve Bank of New York's [Securities Lending Operations](https://www.newyorkfed.org/markets/desk-operations/securities-lending) and [Historical Transaction Data](https://www.newyorkfed.org/markets/omo_transaction_data). See the [program FAQ](https://www.newyorkfed.org/markets/sec_faq.html), [terms](https://www.newyorkfed.org/markets/sec_terms), [source manifest](data/sources.json) and [Terms of Use](https://www.newyorkfed.org/privacy/termsofuse). All calculations and interpretations are independent of the Bank. No endorsement is implied.

Fleming and Garbade studied [dealer behavior in securities loan auctions](https://doi.org/10.1016/j.jfi.2006.12.003) using earlier data and private-market prices. This paper studies joint repricing of a realized portfolio in the presence of unobserved losing rates and shared limits.

## 证券借贷拍卖中保持全部配额的报价下界

证券借贷拍卖中，报价降到多少仍能保住每一笔贷款？

纽约联储把不同债券按平均报价排序，同一家交易商借不同债券时共用额度。即使某只券的投标全部获配，压低它的报价也可能让另一只券先拍，给竞争者腾出额度。本文利用各交易商在较晚拍卖中获得的数量，判断哪些降价能让所有交易商在每只券上的获配量都保持原样。另用网络流算出多家机构同时调整时，各自最多能共同保留多少比例的单独降费空间。金额是按历史投标簿回算的合约费用差额。

## Citation and contributions

Nie, Zirun (2026). *How much can securities lending bids fall without changing any loan?* Research preprint, version 1.0. [Fixed release](https://github.com/GhoulRabbit/securities-lending-priority/tree/v1.0).

I initiated the program of public-data finance research. Astra, an AI assistant from OpenAI, formulated the question, studied the sources, developed the proofs, carried out the empirical research, wrote and tested the programs, and drafted and revised the paper. The Acknowledgment details this division of work.
