# Cache Replacement Policies in gem5 (RISC-V)

Two custom L1 data-cache replacement policies, **MODLRU** and **ADAPTIVE**, added to the gem5 simulator and compared against gem5's built-in **LRU** and **BIP** on a simulated RISC-V processor.

- **Simulator:** gem5 v25.1.0.0, RISC-V build, syscall-emulation mode
- **Policies:** written as new gem5 `SimObject`s, registered in gem5's build, and selected per cache
- **Experiments:** six workloads cross-compiled for RISC-V, run under all four policies by an experiment script that swaps the policy, runs gem5 and collects the statistics

> The source code of the two custom policies is kept private. Their behaviour is explained in [POLICIES.md](POLICIES.md). The workloads, the experiment script and the raw results are included.

## Background

The replacement policy decides which line a cache evicts when a new one arrives. LRU evicts the line that was used longest ago. It works well when recently used data is reused soon. It works badly when a large stream of data passes through once: every streamed line is inserted as "most recently used" and pushes out data that would have been reused. This is called cache pollution.

Insertion policies attack this by changing **where a new line enters the recency order**. A line inserted near the LRU end is evicted quickly unless it is reused. The project's starting point was the literature on insertion and adaptive policies, in particular the IPDS view of a replacement policy as four separate choices: **I**nsertion, **P**romotion, **D**emotion and **S**election (Takayama and Tada, *An Implementation of an Instruction Controlled Cache Replacement Policy on a RISC-V Processor*, CANDARW 2023). The two policies here both change the **insertion** choice and keep LRU's promotion and selection.

![IPDS replacement flow](images/ipds.png)

*The IPDS replacement flow as described by Takayama and Tada (2023). This project does not implement IPDS's priority levels. MODLRU and ADAPTIVE change only the insertion step.*

## Policies compared

| Policy | Source | Insertion of a new line | On a hit | Victim |
|---|---|---|---|---|
| **LRU** | gem5 built-in | most recently used | moved to most recently used | least recently used |
| **BIP** | gem5 built-in | least recently used, except 3 % of lines inserted as most recently used | moved to most recently used | least recently used |
| **MODLRU** | custom | at a middle age (see [POLICIES.md](POLICIES.md)) | moved to most recently used | oldest timestamp |
| **ADAPTIVE** | custom | switches between LRU's and MODLRU's insertion, based on the miss rate | moved to most recently used | oldest timestamp |

## Experiment flow

![Experiment flow](images/flow.svg)

## Simulated system

| Component | Setting |
|---|---|
| CPU | gem5 `MinorCPU` (in-order, pipelined), 2 GHz |
| L1 instruction cache | 2 kB, 2-way, 64 B lines, 2-cycle tag and data latency, LRU |
| L1 data cache | 2 kB, 2-way, 64 B lines, 2-cycle tag and data latency, **policy under test** |
| L2 cache | none |
| Main memory | 512 MB DDR3-1600 |
| Mode | syscall emulation (`configs/deprecated/example/se.py`) |

The caches were kept small (2 kB) so that the workloads' data sets overflow the L1 data cache and the replacement policy actually matters. Only the L1 data cache's policy changes between runs.

## Workloads

Each workload mixes a small, frequently reused ("hot") array with data that is used once or rarely ("cold"). This is the pattern where insertion policies are expected to help.

| Workload | Access pattern |
|---|---|
| [hm](workloads/hm.c) | 1 kB hot array read alongside an 8 kB stream, 50 passes |
| [nhev](workloads/nhev.c) | 512 B hot array read 5 times, then an 8 kB cold array read with a stride of 4, 300 passes |
| [histogram](workloads/histogram.c) | 32 kB data stream updating a 256 B histogram, 100 passes |
| [matmul](workloads/matmul.c) | 128 × 64 matrix streamed row by row into a 256 B accumulator, 100 passes |
| [phase](workloads/phase.c) | alternates a hot/cold phase (as in hm) with a uniform-access phase, 50 passes |
| [rphase](workloads/rphase.c) | the same two phases, switching 8 times per pass, 25 passes |

`phase` and `rphase` were written for ADAPTIVE: they change behaviour mid-run, so a policy that adapts should beat one that doesn't.

## Results

All numbers are from [results/results.csv](results/results.csv). ADAPTIVE uses an epoch of 512 (see [POLICIES.md](POLICIES.md)). Execution time is simulated time, not wall-clock time.

**CPI** (lower is better), with the change relative to LRU:

| Workload | LRU | MODLRU | BIP | ADAPTIVE |
|---|---|---|---|---|
| hm | 1.6279 | 1.6273 (−0.04 %) | 1.6280 (+0.01 %) | **1.6212 (−0.41 %)** |
| nhev | 2.3579 | 2.3741 (+0.69 %) | **2.3108 (−2.00 %)** | 2.3581 (+0.01 %) |
| histogram | **1.4583** | 1.4638 (+0.38 %) | 1.4612 (+0.19 %) | 1.4611 (+0.19 %) |
| matmul | **1.2430** | 1.2431 (+0.00 %) | 1.2464 (+0.28 %) | 1.2431 (+0.01 %) |
| phase | **1.9205** | 1.9333 (+0.66 %) | 1.9330 (+0.65 %) | 1.9330 (+0.65 %) |
| rphase | **1.8937** | 1.9166 (+1.21 %) | 1.9166 (+1.21 %) | 1.9143 (+1.09 %) |

**L1 data-cache miss rate** (lower is better):

| Workload | LRU | MODLRU | BIP | ADAPTIVE |
|---|---|---|---|---|
| hm | **1.4345 %** | 1.4377 % | 1.4373 % | 1.4355 % |
| nhev | 2.9656 % | 2.9673 % | 2.9668 % | **2.9654 %** |
| histogram | **0.8030 %** | 0.8035 % | 0.8034 % | 0.8031 % |
| matmul | **0.5336 %** | 0.5339 % | 0.5338 % | 0.5337 % |
| phase | **2.0507 %** | 2.1008 % | 2.0890 % | 2.0723 % |
| rphase | **2.0152 %** | 2.0651 % | 2.0522 % | 2.0402 % |

### What the results show

- **No policy wins everywhere, and the differences are small:** within about 2 % CPI in every case.
- **LRU is best or tied on four of the six workloads**, including both phased workloads.
- **ADAPTIVE gives the best CPI on hm** (−0.41 %), and on the phased workloads it has a lower miss rate than both MODLRU and BIP. Switching back to LRU-style insertion recovers part of what a fixed low-priority insertion loses, but not all of it.
- **BIP gives the largest gain** (−2.00 % CPI on nhev), but its miss rate there is slightly *higher* than LRU's (2.9668 % vs 2.9656 %). That gain doesn't come from fewer misses.
- **MODLRU on its own is never clearly better than LRU.**

With a 2-way cache, each set has only two lines, so an insertion policy has very little room to change the outcome. Larger associativity is the obvious next experiment.

## Reproducing

The custom policies are not published, so only the LRU and BIP runs can be reproduced from this repository.

1. Build gem5 v25.1.0.0 for RISC-V: `scons build/RISCV/gem5.opt -j$(nproc)`.
2. In `configs/common/Caches.py`, give `L1_DCache` an explicit policy line, `replacement_policy = LRURP()`. The script swaps this line between runs.
3. Cross-compile each workload as a static binary into `~/workloads/<name>/bin/<name>`, for example:
   `riscv64-linux-gnu-gcc -O2 -static workloads/hm.c -o ~/workloads/hm/bin/hm`
4. Set `POLICIES` in [scripts/run_experiments.py](scripts/run_experiments.py) to the policies you have, then run `python3 scripts/run_experiments.py`. Results are written to `~/gem5_results.csv`.

## Repository layout

```
README.md               This page
POLICIES.md             How MODLRU and ADAPTIVE work
images/                 IPDS flow and experiment flow diagrams
workloads/              The six C workloads
scripts/                run_experiments.py: swaps the policy, runs gem5, collects statistics
results/results.csv     CPI, IPC, simulated time, L1D miss rate and hits for every run
```

## License

[BSD-3-Clause](LICENSE)
