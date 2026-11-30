# How MODLRU and ADAPTIVE work

Both policies are new gem5 replacement policies. Each one plugs into gem5's replacement-policy interface, which asks a policy four things:

| Event | What the policy does |
|---|---|
| a new line is inserted (**reset**) | give the line its initial priority |
| a line is hit (**touch**) | update the line's priority |
| a line is invalidated | mark it as the first to be replaced |
| a set is full and a line must go (**getVictim**) | pick which line to evict |

Both policies were registered as new `SimObject`s (`MODLRURP` and `ADAPTIVERP`), added to gem5's build, and selected for the L1 data cache through gem5's cache configuration.

## Shared idea: timestamps

Like gem5's LRU, both policies keep **one timestamp per cache line**: the simulated time (in gem5 ticks) of the line's last use.

- On a **hit**, the timestamp is set to the current time, making the line the most recently used.
- On an **invalidation**, the timestamp is set to 0, so that line is replaced first.
- When a line must be **evicted**, the line with the **smallest timestamp** in the set is chosen.

The only difference between LRU and these policies is the timestamp a line gets **when it is first inserted**.

## MODLRU

**Insertion rule:** a new line gets a timestamp of **half the current time** instead of the current time.

For example, at time 1,000,000 a new line is stamped 500,000. It is treated as if it had last been used halfway through the run so far.

**What this does:** in each set, the new line now ranks **below every line used since the halfway point** and **above every line not used since then**.
- A **recently used** line in the same set is protected: the new line is evicted before it, unless the new line is hit first.
- A **stale** line is still evicted before the new line, so the new line isn't thrown away straight away when there's an older line to remove.
- **If the new line is hit**, it gets the current time and becomes most recently used, exactly as in LRU.

So MODLRU is a middle ground between LRU (new lines always on top) and LRU-position insertion (new lines always at the bottom). Data that streams through once tends to leave quickly. Data that is reused gets promoted on its first hit.

**Why half the current time:** it needs no extra state or counters. The single timestamp LRU already keeps is enough, and the insertion point moves forward automatically as the simulation runs.

## ADAPTIVE

ADAPTIVE switches between two insertion modes while the program runs:

| Mode | Insertion timestamp | Behaves like |
|---|---|---|
| 0 (start) | current time | LRU |
| 1 | half the current time | MODLRU |

Hits, invalidations and victim selection are the same as in MODLRU. Only the insertion depends on the mode.

**How it decides when to switch:**

1. It counts **hits** (touches) and **misses** (each time a victim is chosen) in the L1 data cache.
2. Every **epoch**, after 512 hits, it computes the epoch's ratio of misses to hits.
3. **If the ratio is higher than in the previous epoch, it flips the mode.** If the ratio is the same or lower, it keeps the current mode.
4. It remembers this epoch's ratio, resets both counters and starts the next epoch. The first epoch is compared against a ratio of 1.0.

This is a simple "if things got worse, try the other one" rule. If MODLRU-style insertion starts hurting, for example because the program has moved into a phase where most new lines are reused, the miss ratio rises and the policy switches back to LRU insertion, and the other way round.

**Design notes**

- **Epoch length** is a parameter (`epoch_size`, default 512). All published results use 512.
- **Misses per hit instead of misses per access.** The ratio uses misses divided by hits, not by all accesses. Since one goes up exactly when the other does, the comparison between epochs gives the same decision.
- **One set of counters per policy, not per cache.** The counters and the current mode are shared by every cache that uses ADAPTIVE. In these experiments only the L1 data cache uses it, so this has no effect. Using ADAPTIVE in several caches at once would need per-cache counters.
- **Cheap in hardware terms.** Beyond LRU's timestamps it needs two counters, one stored ratio and one mode bit for the whole cache.

## How they compare with BIP

BIP, gem5's built-in Bimodal Insertion Policy, attacks the same problem differently. It inserts almost every new line at the least-recently-used position and only 3 % at the most-recently-used position, chosen at random.

| | BIP | MODLRU | ADAPTIVE |
|---|---|---|---|
| Insertion position | bottom (97 %) or top (3 %) | middle, set by time | top or middle, set by the miss trend |
| Reacts to the program's behaviour | no | no | yes, once per epoch |
| Extra state beyond LRU | random number generator | none | 2 counters, 1 ratio, 1 mode bit |

The measured results for all four policies are in the [README](README.md#results).
