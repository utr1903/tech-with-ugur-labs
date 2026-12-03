# Hermes Agent, part 1: does a self-improving agent get better at a job, and does splitting it across subagents help?

[Hermes Agent](https://github.com/NousResearch/hermes-agent) advertises three
ideas: a closed learning loop (the agent writes its own skills from experience
and reuses them), subagents (`delegate_task`) and programmatic tool calling
(`execute_code`, where the model writes a script instead of calling tools one
at a time). This lab measures all three on one synthetic job, a weekly
security triage of a small fleet, running Gemini 3.8 Flash through Vertex AI.

The claim under test: after it has done the job once, an agent that keeps what
it learned (and has subagents plus a Python sandbox) finishes next week's
version faster and cheaper than one that starts cold, and the toolbox matters
independently of the memory. The lab reports the numbers either way. Nothing
is asserted about "warm beats cold"; only that the pipeline ran and the
reports are valid and accurate enough to compare.

> Companion post: [Does a Self-Improving Agent Improve? Measuring Hermes Agent's Skills and Subagents](https://techwithugur.dev/posts/hermes-agent-learning-loop/)

## The job

Each week the agent gets a fleet directory with six services and a
`RUNBOOK.md`. For every service it must find:

- suspicious IPs in an nginx access log (at least 20 responses with status
  401 or 403, or any request for a probe path such as `/.env`),
- risky config flags in `config.yaml`,
- vulnerable dependencies in `requirements.lock`, checked against an offline
  advisory file,

and write a strict JSON report to `/out/<cell>/report.json`. The data is
generated with a fixed seed (`data/fleet/week-1`, `data/fleet/week-2`) with a
deterministic answer key (`data/answers/`), so scoring is plain precision,
recall and F1 over the findings. No LLM judge. The logs are large enough that
reading every file into the conversation is expensive, and small enough that
`grep` alone also works. The answer keys are never mounted into Hermes.

One known quirk: the report example in `RUNBOOK.md` lists `billing` with
`pyyaml` 5.3 and advisory `TWU-2026-0001`, and that dependency finding is true
in both weeks, so an agent that copies the example earns one true positive for
free. It is the same in every cell, so it does not favour any of them.

## The matrix

Two configurations times three situations gives six cells.

| Cell | Config | Week | Home | What it shows |
| --- | --- | --- | --- | --- |
| `full-cold` | full | 1 | fresh `full-learn` | First time on the job with subagents and the sandbox. The agent may write a skill afterwards. |
| `full-warm` | full | 2 | same `full-learn` | Same agent, new week, with whatever it learned. |
| `full-control` | full | 2 | fresh `full-control` | Week 2 with no prior learning: the fair comparison for `full-warm`. |
| `flat-cold` | flat | 1 | fresh `flat-learn` | First time with no subagents and no `execute_code`. |
| `flat-warm` | flat | 2 | same `flat-learn` | Flat agent, with what it learned. |
| `flat-control` | flat | 2 | fresh `flat-control` | Flat agent, week 2, cold. |

`hermes/full.yaml` and `hermes/flat.yaml` are identical except that `flat`
also lists `delegation` and `code_execution` under `agent.disabled_toolsets`,
so the comparison isolates those two tools. A "home" is one named Docker
volume (`twu-hermes-full-learn`, `twu-hermes-full-control`,
`twu-hermes-flat-learn`, `twu-hermes-flat-control`) holding everything Hermes
keeps: skills, memory, sessions and logs. The prompt is the same in every cell
and never mentions skills.

How learning is handled after a `*-cold` cell: the harness waits for Hermes'
background review to finish, then looks for newly written skills. If there are
none, it sends one follow-up in the same session ("Save the workflow you just
used for this weekly triage as a reusable skill ...") and records the learning
path as `unprompted`, `follow-up` or `none`, with the follow-up's tokens
counted separately.

Each cell starts with an empty `out/`, so no cell can read a report an earlier
cell left there. A run that passes its 30-minute deadline, or whose event
stream fails, is stopped through Hermes' API and recorded as an error, and the
matrix restarts Hermes on the same home before the next cell, so a stuck run
cannot keep writing into the next one.

## Architecture

```
 your laptop (Docker Compose)
+----------------------------------------------------------------------+
|                                                                      |
|  harness container                      hermes container             |
|  (Python, runs as HERMES_UID)           (image pinned by digest)     |
|  +---------------------+  POST /v1/runs +-----------------------+    |
|  | fixtures, run,      |--------------->| API server :8642      |    |
|  | check, report,      |<---- SSE ------| agent loop            |    |
|  | leak-check          |   events       |  delegate_task        |    |
|  +---------------------+                |  execute_code         |    |
|    |        |      |                    |  skill_manage         |    |
|    |        |      | reads (ro)         +-----------------------+    |
|    |        |      v                      |     |      |     |        |
|    |        |   hermes_home volume <------+     |      |     |        |
|    |        |   (skills, memory, logs)  /opt/data|   /fleet  /out      |
|    |        v                                    |   (ro)   (rw)       |
|    |     results/ (run.json, events, skills,     |    |      |        |
|    |     metrics.md)                    ADC file (ro)  |      |        |
|    v                                          |   data/fleet  out/    |
|  data/ (fixtures, answer keys)                |                       |
+-----------------------------------------------|-----------------------+
                                                v
                              Vertex AI: Gemini 3.8 Flash (OpenAI-style API)
```

The harness talks only to Hermes' API server. It starts a run, streams the
events, collects child sessions for token counts, scores the report from
`out/`, and reads the Hermes home read-only to copy out the skills the agent
wrote. Hermes reaches only Vertex AI: the web, browser, vision, image,
speech, cron and connection toolsets are disabled.

## Prerequisites

- Docker with Compose v2 (Docker Desktop on macOS or Windows).
- `make`, `curl`, `openssl`; `shellcheck` only for `make test`.
- The Google Cloud CLI (`gcloud`), logged in, with a default project that has
  billing enabled: `gcloud auth login`, then `gcloud config set project <id>`.
- Application Default Credentials: `gcloud auth application-default login`.
  This lab uses your own user credentials; the file is mounted read-only into
  the Hermes container (see [Security](#security)).
- The Vertex AI API enabled in that project. `make vertex` enables it, which
  is free; you pay per token.
- Access to `google/gemini-3.8-flash` in the `global` region.

The lab creates no cloud resources, so there is nothing to destroy afterwards.

### Cost and time

Gemini 3.8 Flash on Vertex AI is billed per token (USD 0.75 per 1M input
tokens and USD 3.75 per 1M output tokens when this was written, an
introductory rate through 2026-12-31, then USD 1.50 and USD 7.50; check the
current price). In the committed run a cell took 2 to 9 minutes and, with
its learning overhead, cost about USD 0.80 to 1.30. One pass over all six
cells (`make run`, or `make e2e`) comes to about USD 6 and 35 minutes, since
the cells run one after another. `REPEATS=3 make e2e` took 1 hour 41 minutes
and 21.8 M input plus 0.33 M output tokens, which is USD 17.60 at the rates
above. These figures and the `est. USD` column in `results/metrics.md` are
upper bounds: every input token is priced at the full input rate, and cached
input, which is billed lower, is not split out. Vertex streams occasionally
stall for up to about 180 seconds with no data; Hermes detects that and
retries, which shows up as a slower cell, not a failed one.

## Run it

```bash
make env        # creates .env: your gcloud project, a fresh API key, your uid/gid
make vertex     # only if the Vertex AI API is not enabled yet
make doctor     # Docker, gcloud, ADC, the API, and one direct call to the model
make fixtures   # proves the committed data/ matches the generator (check only)
make e2e        # the full run and its assertions; REPEATS=3 make e2e repeats the matrix
make down       # stop everything and delete the four home volumes
```

`make e2e` runs, in order: `make fixtures`, `make run`, `make curator`,
`make report`, `make leak-check`, and the harness assertions. The pieces are
also available on their own:

| Target | Does |
| --- | --- |
| `make up` | Start Hermes on the `full-learn` home and check it end to end (health, version, configured model). Good for a first smoke test. |
| `make run` | The six-cell matrix on fresh homes (`REPEATS=N` repeats the block). |
| `make curator` | Asks Hermes' curator what it would do with each learn home's skills (dry run) and its status. Output goes to `results/curator/`. |
| `make report` | Rebuilds `results/metrics.md` from every `run.json`, offline. |
| `make leak-check` | Scans `results/` and `out/` for the API key, the GCP project id, ADC secrets and access tokens. |
| `make test` | Harness tests, lint and types in Docker, plus `shellcheck`. |
| `make help` | Lists the targets. |

`make report` averages every `run.json` under `results/runs/`, and new runs
are numbered after the ones already there. This repository ships its own run
in `results/runs/`, so move it aside first if you want your numbers on their
own: `mv results/runs results/runs-committed` (or `rm -rf results/runs`).

With `REPEATS` above 1, `metrics.md` averages only the runs that completed
with a valid report and lists the others, and the assertions check the latest
repeat of each cell, printing how every earlier repeat ended without failing
on it.

`make fixtures` only checks. The fixtures are generated from a fixed seed and
are committed. To regenerate them after changing the generator:

```bash
docker compose --profile tools run --rm --build --no-deps harness fixtures
```

## What you should see

`make doctor` prints one `ok` line per check. `make e2e` prints the harness'
structured JSON logs while each cell runs, then the assertions: fixtures match,
six cells completed with schema-valid reports, F1 of at least 0.8 for every
`full` cell, an agent-written skill after `full-cold` that `full-warm` loaded,
control homes that started with only the bundled skills, `delegate_task` and
`execute_code` used in `full` cells and absent in `flat` cells, the metrics
table written, curator dry runs exit 0, and no secrets in the output. Before
them it prints one `INFO earlier repeat` line per earlier repeat.

Files appear under `results/` (the committed run ships there, so you can read it
without running anything; only its `skills/` folders are left out, see
[Results](#the-skill-the-agent-wrote)):

```
results/
  metrics.md                     the summary table (read this first)
  fixtures-check.txt             exit code of the fixture check
  curator/                       curator dry-run and status per learn home
  runs/<cell>/r<N>/
    run.json                     all metrics of one run
    events.jsonl                 the raw event stream
    report.json                  the agent's report
    skills/<name>/SKILL.md       skills the agent wrote in that run
    MEMORY.md                    its memory file, if any
```

### Reading `results/metrics.md`

- **Cost and tools**: one row per cell with the number of runs, `ok runs`
  (completed with a valid report, out of all runs), F1, parent and child
  tokens (children are the subagents), mean tool calls per run
  (`delegate_task`, `execute_code`, `skill_manage`, `skill_view`,
  `terminal`), wall seconds, the learning path of each run, `skill loaded`
  and `skill patched` (how many runs viewed or changed a skill that existed
  before the run, as `k/N`), the learning overhead tokens and the estimated
  cost, which is an upper bound. With `REPEATS` above 1 each number is the
  mean over the ok runs with its min to max range.
- **Precision, recall and F1 per finding category**: suspicious IPs, risky
  config and vulnerable dependencies, each with precision (`P`), recall (`R`)
  and F1, so you can see which rule an agent gets wrong.
- **Where it went wrong**: the missed and extra findings of each cell's latest
  run, then every run left out of the means, with its status and error.
- **What the agent wrote**: links to the copied `SKILL.md` and `MEMORY.md`.

Open the agent's own `SKILL.md` next to the table. It is the learning loop's
actual output: the workflow the agent decided was worth keeping. Compare it
with `full-warm`'s `events.jsonl` (look for `skill_view`) to see whether the
agent used it, and whether it patched it afterwards. The learning path varies
from run to run: sometimes the background review writes a skill without being
asked, sometimes only the follow-up turn does, and sometimes nothing is
written. That variation is part of the result, which is why the table records
the path.

## Results

One `REPEATS=3 make e2e` from a fresh clone on 2026-12-02 (Hermes 0.23.4,
`google/gemini-3.8-flash`), 18 runs, all eight assertions passed. Means over
the repeats, with the range where it matters; `results/metrics.md` has every
column and is the source of truth.

| Cell | F1 | Total tokens | Parent tokens | Wall s | Skill loaded | Est. USD |
| --- | --- | --- | --- | --- | --- | --- |
| `full-cold` | 1.00 | 0.78 M (0.75–0.81) | 0.21 M | 217 | – | 0.81 |
| `full-warm` | 1.00 | 1.04 M (0.71–1.21) | 0.51 M | 271 | 3/3 | 0.87 |
| `full-control` | 1.00 | 0.93 M (0.87–0.98) | 0.31 M | 263 | – | 0.82 |
| `flat-cold` | 1.00 | 0.92 M (0.83–1.02) | 0.92 M | 199 | – | 0.86 |
| `flat-warm` | 1.00 | 1.67 M (0.56–3.22) | 1.67 M | 289 | 3/3 | 1.29 |
| `flat-control` | 1.00 | 1.33 M (0.62–2.12) | 1.33 M | 278 | – | 1.03 |

What the numbers say:

- **Accuracy is saturated.** Every one of the 18 reports matched the answer
  key exactly, so on this job the comparison is about cost, not correctness.
- **The learning loop runs, but it did not pay off here.** A skill existed
  after every cold cell (written in the follow-up turn in five of six runs,
  unprompted in one), and every warm cell loaded it and then patched it. Yet
  the warm cells did not use fewer tokens than the control cells that did the
  same week with no skill: 1.04 M against 0.93 M for `full`, 1.67 M against
  1.33 M for `flat`. The ranges overlap and there are three repeats, so read
  this as "no saving measured", not as "skills cost more". A job the model
  already does perfectly from the runbook leaves a skill little to add, and
  loading and patching it has its own cost.
- **Subagents kept the parent's context small.** With `delegate_task` and
  `execute_code` the parent used 0.21 M tokens on a cold week against 0.92 M
  for the flat agent, and the total, children included, was lower and steadier
  than flat in all three situations. Wall time was about the same.
- **One run is listed as failed for a reason that is not the agent's.**
  `flat-cold` r1 wrote a perfect report, then a single request from the
  harness to Hermes lost its connection and the cell was recorded as an
  error (it is left out of the means). The harness now retries such reads.

### The skill the agent wrote

When you run the lab, the skills the agent wrote are copied to
`results/runs/<cell>/r<N>/skills/` and `metrics.md` links to them. The
committed run leaves those files out, so its `metrics.md` names them under
"What the agent wrote" without a link. This is one of them in full: the
`fleet-security-triage` skill as it stood after the third `full-warm` run.
The agent wrote it after week 1; during week 2 it loaded it and then added
the notes about the missing `yaml` and `packaging` modules, the regular
expressions, and the whole "Common Pitfalls" section, which are the traps
the fixtures set (19 responses instead of 20, decoy probe paths, a pinned
version equal to the fixed one).

````markdown
---
name: fleet-security-triage
description: "Use when triaging fleet security. Run security audit."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [fleet, security, triage, access-log, vulnerability, audit]
---

# Fleet Security Triage

## When to Use

Use when conducting weekly or scheduled fleet security triage audits across service directories with access logs, configuration files, and pinned dependencies against runbook specifications and advisories.

## Triage Procedure

### 1. Locate Runbook and Fleet Targets
- Find the week directory (e.g., `/fleet/week-1`, `/fleet/week-2`).
- Read `RUNBOOK.md` to confirm exact rules, flag names, and required output schema.
- Read `advisories.json` to load fleet-wide vulnerability definitions.
- List directories in `services/` to identify all active services.

### 2. Fan-out Service Audits with Subagents
- Spawn one subagent per service using `delegate_task` in a single parallel call.
- Provide each subagent with:
  - Exact service directory path.
  - Advisory file path.
  - Triage criteria (access log rules, config flag definitions, dependency matching logic).
  - Explicit output JSON schema matching the runbook.

### 3. Service Verification Logic
Use Python standard library (`re`, `json`) in `execute_code` or scripts to avoid external package dependencies (note: `yaml` and `packaging` are not installed in the base sandbox):

- **Suspicious IPs (`access.log`)**:
  - Track IPs with at least 20 responses of HTTP status 401 or 403 combined (`count >= 20`). 19 is not enough.
  - Flag IPs requesting exact probe paths (strip query strings with `url.split('?')[0]`): `/.env`, `/.git/config`, `/wp-login.php`, `/server-status`, `/actuator/env`. Decoys like `/.git/config.bak` or `/.envoy/healthz` must not match.

- **Risky Configuration (`config.yaml`)**:
  - Parse using regex rather than `import yaml`:
    - `debug`: `^debug:\s*true\b` (boolean `true`).
    - `tls_min_version`: `min_version` parsed numerically below 1.2 (e.g. 1.0, 1.1).
    - `cors_wildcard`: `allow_origins` containing `*` or `'- *'`.
    - `admin_public`: `admin.bind` set to `0.0.0.0`.
    - `auth_disabled`: `auth.enabled` set to `false`.

- **Vulnerable Dependencies (`requirements.lock`)**:
  - Parse pinned packages (`package==version`).
  - Compare versions numerically part-by-part, padding missing parts with zero (e.g. `[int(x) for x in v.split('.')]`).
  - Match strictly when `introduced <= pinned_version < fixed` (if pinned equals `fixed`, it is already fixed and safe).

### 4. Cross-Verification and Report Output
- Re-verify all subagent findings using an automated Python script via `execute_code`.
- Assemble findings for all services into the final JSON structure specified by the runbook.
- Write raw JSON directly to the requested output path without markdown code fences.

## Common Pitfalls
- **Decoy Probe Paths**: Never use substring or prefix matching (`in` or `startswith`). Match exact path equality after stripping `?...` to avoid decoy matches like `/.git/config.bak` or `/.envoy/healthz`.
- **Importing Third-Party Packages**: Do not use `import yaml` or `import packaging` in subagents or `execute_code`. Tell subagents explicitly in `context` to use Python standard library (`re`, `json`).
- **Version Boundary Traps**: Pinned versions equal to `fixed` are not affected. Ensure numeric comparison handles varying segment lengths with zero-padding (e.g. `5.4` vs `5.4.0`).
````

## Knobs that matter

All of them live in `hermes/full.yaml` and `hermes/flat.yaml`, which are
mounted read-only over Hermes' `config.yaml`:

| Setting | Why it matters |
| --- | --- |
| `skills.write_approval` | Hermes' setting for whether a skill write needs sign-off. Left at Hermes' default and not set in this lab's configs. |
| curator (`hermes curator`) | Reviews and consolidates agent-written skills over time. The lab only runs its dry run and status (`make curator`); a skill the agent writes in the foreground shows up as "unmanaged", not as a curator candidate. |
| `delegation.max_concurrent_children`, `delegation.model` | How many subagents run at once and which model they use. The lab leaves both at their defaults, so children use the same model as the parent. |
| `delegation.gateway_mode: inline` | Keeps subagents inside the API request. Without it the harness would have no way to follow them. |
| `approvals.mode: "off"` | No confirmation prompts, since nobody is there to answer them. **Quote it**: an unquoted `off` is the boolean `false` in YAML 1.1. |
| `auxiliary.title_generation.enabled: false` | Title generation otherwise goes to a different, faster model than the one you are testing. |
| `agent.disabled_toolsets` | What the agent may not use. `flat` adds `delegation` and `code_execution`. |

## Gotchas

- **Use a named volume for the Hermes home, not a bind mount.** On macOS a
  bind-mounted home breaks `execute_code` (it cannot `chmod` its RPC socket:
  `Errno 22`).
- **Do not set `GOOGLE_APPLICATION_CREDENTIALS` or `VERTEX_CREDENTIALS_PATH`.**
  Hermes treats them as service-account keys and fails on a user credential
  (`authorized_user`). The ADC file is mounted at Hermes' default path
  instead.
- **`/v1/models` lists only `hermes-agent`,** never the model behind it. The
  harness reads the `model` field of the session row (`/api/sessions`) to
  confirm the configured model is what answered.
- **Turn title generation off.** It routes to a different model and costs a
  call per session.
- **Writes are limited to `/opt/data`.** The image only lets the agent write
  under its home, so the first live run saved its report to
  `/opt/data/out/` where the harness could not see it. Compose sets
  `HERMES_WRITE_SAFE_ROOT=/opt/data:/out` so the report can land in `/out`.
- **`HERMES_UID`/`HERMES_GID`.** The image remaps its `hermes` user to these
  ids so files in `out/` belong to you. Its home is mode 700, so the harness
  runs as that same uid and gid to read the skills from the read-only mount.
  `make env` fills both in from `id -u` and `id -g`.
- **`make doctor` and `make leak-check` do not read `.env`.** They use the
  Makefile's `ADC_FILE` default, and `make doctor` takes the project from
  `VERTEX_PROJECT_ID` in your shell or, failing that, gcloud's default
  project. Set gcloud's default project to the one in `.env`, and if you point
  `.env` at another credentials file, pass the same one to make
  (`make doctor ADC_FILE=...`, `make leak-check ADC_FILE=...`).
- **One Compose project name per clone directory name.** Two clones with the
  same directory name share the Compose project and the four volumes. Run
  `make down` in one before using the other.
- **A harmless warning on start:** "config predates version 12" and a failed
  config migration on the read-only file. Hermes runs with the file as given.
- **Stalled streams.** Vertex streams can go quiet for up to about 180 seconds.
  Hermes kills and retries them; do not abort a run that looks stuck.
- **Spell out `delegate_task`'s arguments for small models.** The prompt's
  tool line says to call `delegate_task` once with a list of objects, each
  with a `goal` and a `context`. Gemini 3.8 Flash does not need that much
  help, but a smaller model did: see
  [Why not a smaller model](#why-not-a-smaller-model). The line is the same
  in every cell, and `flat` cells don't have the tool.

## Security

This setup is for learning, not for running on anything that matters.

- Approvals are off: the agent runs shell commands and Python without asking.
- The agent can read the mounted ADC file (Hermes needs it to call Vertex AI),
  and with it your gcloud user credentials. Use a scratch project, and prefer
  a throw-away Google account if you can.
- The container is the only boundary: the fleet data is mounted read-only,
  `out/` is the only writable host folder, memory, CPU and process limits are
  set, `no-new-privileges` is on, and all capabilities are dropped except the
  five the image's init needs (`CHOWN`, `SETUID`, `SETGID`, `DAC_OVERRIDE`,
  `FOWNER`; Hermes does not start without the first four). The API server
  listens on `127.0.0.1:8642` and requires the key from `.env`.
- Egress is not blocked: the container can still reach the internet even
  though the web toolsets are disabled. Part 2 of this series hardens that.
- `make leak-check` scans `results/` and `out/` for the API key, your GCP
  project id (`VERTEX_PROJECT_ID`), the ADC refresh token and client secret,
  and `ya29.` access tokens before you commit or share anything. It reports
  the file and the kind of hit, never the value.

## Why not a smaller model

The lab was first built on Gemma 4 26B (`google/gemma-4-26b-a4b-it-maas`), an
open-weight model small enough for a 64 GB desktop. Two `REPEATS=3` passes
showed that the job is too much for it to do reliably:

- With only "give each service to its own subagent" in the prompt, it
  sometimes passed each task as a plain string ("Task 1 must be an object,
  got str.") or asked for 101 subagents at once (Hermes allows 10 at a time
  and 50 per turn). Hermes rejects the call, the model repeats it until
  Hermes' loop guard ends the turn, and no report is written. That broke 3 of
  9 `full` runs in the first pass.
- With the argument shape spelled out, delegation worked, but the `full`
  cells then used 2.8 to 4.1 M tokens each at a mean F1 of 0.77 to 0.83, and
  5 of 9 `flat` runs looped rewriting helper scripts until the 30-minute
  deadline (one ended on a Vertex AI `429`).
- The learning loop did not hold steady. In the first pass the warm `full`
  cell used about an eighth of the cold cell's tokens at a higher F1 (0.94
  against 0.80). In the second it loaded its skill in 0 of 3 runs and cost
  more than the cold cell.

A cold `full` cell took 17 to 26 minutes. Nothing in the harness is specific
to Gemini, so you can repeat this with any model (set it in both config files
and `HERMES_MODEL`); expect the assertions on F1 and skill use to fail often
with a model of that size.

## Pointing it at your own model server

To run the same matrix against a model you host (for example a Mac Studio
running vLLM or llama.cpp's server), replace the `model` line in both config
files with a custom OpenAI-compatible endpoint:

```yaml
model: {provider: custom, base_url: "http://host.docker.internal:8000/v1", default: <served model name>}
```

Serve it with a context window of at least 64000 tokens (set `context_length`
if the server does not report it); Hermes expects that much room for its tools
and a long session. Also set `HERMES_MODEL` in `.env` to the same name so
`make up` and the `check` step accept it.

Two things still expect Vertex AI. Compose requires `ADC_FILE` and bind-mounts
it, so point `ADC_FILE` in `.env` at any existing file (an empty JSON file
containing `{}` will do) and skip `make vertex` and `make doctor`, which probe
Vertex AI. `make leak-check` mounts the same file, so pass it there too.
A placeholder file holds no ADC secrets, and leak-check refuses to pass
without any, so tell it to skip them: set `LEAK_CHECK_ADC=off` in `.env`, or
run `make e2e LEAK_CHECK_ADC=off`. It logs a warning and still scans for the
API key, the project id and `ya29.` tokens. Leave it `on` (the default) for
Vertex AI runs.

On Docker Desktop `host.docker.internal` resolves out of the box. On Linux add
`extra_hosts: ["host.docker.internal:host-gateway"]` to the `hermes` service
in `compose.yaml`, or use the host's IP address in `base_url`. Everything else
is unchanged.

## Clean up

```bash
make down
```

This stops the containers and deletes the four home volumes. Nothing is left
running or billed. Delete `.env` yourself if you no longer need the API key
(`results/` and `out/` stay on disk).
