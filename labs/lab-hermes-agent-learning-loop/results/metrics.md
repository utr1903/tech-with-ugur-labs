# Matrix results

Runs: 2026-12-02 to 2026-12-02
Model: google/gemini-3.8-flash
Hermes version: 0.23.4

## Cost and tools

| cell | runs | ok runs | F1 | total tok | parent tok | children tok | subagents | delegate_task | execute_code | skill_manage | skill_view | terminal | wall s | learning path | skill loaded | skill patched | learning overhead tok | est. USD |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| full-cold | 3 | 3/3 | 1.00 (1.00–1.00) | 776144 (754328–813395) | 212307 | 563837 | 6.0 | 1.0 | 70.3 | 0.0 | 0.0 | 16.3 | 216.9 (204.8–223.9) | follow-up, follow-up, follow-up | 0/3 | 0/3 | 184567 | 0.8057 |
| full-warm | 3 | 3/3 | 1.00 (1.00–1.00) | 1038229 (714210–1207508) | 513955 | 524274 | 6.0 | 1.0 | 70.3 | 0.0 | 7.0 | 7.0 | 270.6 (215.0–340.6) | n/a, n/a, n/a | 3/3 | 3/3 | 18491 | 0.8746 |
| full-control | 3 | 3/3 | 1.00 (1.00–1.00) | 933865 (868147–978433) | 307552 | 626313 | 6.0 | 1.0 | 82.0 | 0.0 | 0.0 | 13.0 | 263.1 (223.5–315.2) | n/a, n/a, n/a | 0/3 | 0/3 | 47574 | 0.8196 |
| flat-cold | 3 | 2/3 | 1.00 (1.00–1.00) | 924410 (825189–1023632) | 924410 | 0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 26.0 | 198.7 (194.0–203.4) | follow-up, follow-up, unprompted | 0/3 | 0/3 | 186070 | 0.8606 |
| flat-warm | 3 | 3/3 | 1.00 (1.00–1.00) | 1667599 (559030–3215869) | 1667599 | 0 | 0.0 | 0.0 | 0.0 | 0.0 | 1.0 | 32.3 | 288.7 (113.8–550.7) | n/a, n/a, n/a | 3/3 | 3/3 | 12604 | 1.2855 |
| flat-control | 3 | 3/3 | 1.00 (1.00–1.00) | 1329839 (621999–2120285) | 1329839 | 0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 36.0 | 278.0 (249.2–314.7) | n/a, n/a, n/a | 0/3 | 0/3 | 7949 | 1.0276 |

`ok runs` counts runs that completed with a valid report; the means leave out failed runs, which are listed under Where it went wrong (a cell with no ok run averages all its runs). Repeats show `mean (min–max)`; tool columns are mean calls per run (main turn, parent plus subagents). `skill loaded` and `skill patched` count the runs that viewed or changed a skill that existed before the run. `total tok` is the main turn, parent plus subagents; `learning overhead tok` is the follow-up turn plus the background reviews.

`est. USD` covers the main turn (parent and subagents), the follow-up turn (parent and subagents) and the background review tokens, at 0.75 / 3.75 USD per 1M input / output tokens. It is an upper bound: every input token is priced at the full input rate, and cached input, which can be billed lower, is not split out.

## Precision, recall and F1 per finding category

| cell | ip P | ip R | ip F1 | config P | config R | config F1 | dep P | dep R | dep F1 |
|---|---|---|---|---|---|---|---|---|---|
| full-cold | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| full-warm | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| full-control | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| flat-cold | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| flat-warm | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| flat-control | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

## Where it went wrong

- **full-cold** (r3): missed none; extra none
- **full-warm** (r3): missed none; extra none
- **full-control** (r3): missed none; extra none
- **flat-cold** (r3): missed none; extra none
- **flat-warm** (r3): missed none; extra none
- **flat-control** (r3): missed none; extra none

Runs left out of the means:

- **flat-cold** r1 failed (error): GET /api/sessions/run_27d2fc62400a46588756a31e8065a508/messages failed: ConnectError

## What the agent wrote

- **full-cold** (r3): [fleet-security-triage](runs/full-cold/r3/skills/fleet-security-triage/SKILL.md)
- **full-warm** (r3): [fleet-security-triage](runs/full-warm/r3/skills/fleet-security-triage/SKILL.md)
- **flat-cold** (r3): [fleet-security-triage](runs/flat-cold/r3/skills/fleet-security-triage/SKILL.md)
- **flat-warm** (r3): [fleet-security-triage](runs/flat-warm/r3/skills/fleet-security-triage/SKILL.md)

Warm versus cold is reported as measured; with few repeats a difference may be noise.
