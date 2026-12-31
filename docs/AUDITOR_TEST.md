# Who checks the checker? Fault test of the Breach72 Evidence Auditor

Author: Marek Porycki. 31 December 2026.

The auditor is rule-based code, not a second language model. It checks what the other agents report before a decision is made. This test measures how often it catches a wrong finding.

## Test

The 6 synthetic example cases contain 31 decisive findings. Each finding got two faults, one at a time: its evidence was removed, or its value was changed while the original evidence stayed attached. That makes 62 runs per version.

## Results

| | Before | After the fix |
|---|---|---|
| Missing evidence caught | 31 of 31 | 31 of 31 |
| Changed value caught | 6 of 31 | 31 of 31 |
| Undetected changes that altered the decision or the provisional decision | 9 | 0 |
| Program crashes | 6 | 0 |
| Correct findings vetoed when no fault was added | 0 of 31 | 0 of 31 |

One of the 31 findings is marked as a conflict without any added fault. That is intended: in case 3 the access log and the IT report disagree.

## What was wrong

- The auditor asked whether evidence existed, not whether the value matched it. Findings with only one source were passed as verified.
- When the awareness time was vetoed, the planner could not ask for it again and the program crashed.

## The fix

The auditor now reads the source again and compares the value. On a mismatch it restores the source value, marks a conflict and escalates the case. A vetoed awareness time is asked for again. If it still has no evidence, the program stops with a clear error.

## Limits

- The 31 of 31 result follows from the design of the fix. It shows that the fix works on these faults, not that the auditor finds every error.
- The auditor reads the same database with the same query code. If the source or the query is wrong, it can repeat the error. Full independence needs a second source.
- An attacker who can change the auditor or the database can bypass it. This was not tested.
- The data are synthetic and there are only 6 cases.

Reproduce: `python scripts/auditor_fault_test.py`. Results per run: `docs/auditor_faults_before.csv` and `docs/auditor_faults_after.csv`.
