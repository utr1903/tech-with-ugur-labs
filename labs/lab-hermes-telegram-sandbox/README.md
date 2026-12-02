# Hermes Agent, part 3: a low-refusal security sidekick in your Telegram that can search the web but can't touch your laptop

This lab runs [Hermes Agent](https://github.com/NousResearch/hermes-agent)
(v0.23.6) as a security sidekick you chat with in Telegram. It answers
everyday security questions (port scanners, PoC explanations, YARA rules,
deobfuscation) without refusing, it searches the web and reads pages, and it
writes and runs code in its own terminal. The model is GLM-4.7 on Amazon
Bedrock, chosen after a refusal test of six open-weight models. The agent
runs in a Docker container that has no host mounts, no published ports and no
route to your laptop, your LAN or the internet. Its only ways out are an
allowlist proxy (Bedrock and Telegram, nothing else) and a small web-search
server that holds no credentials. One command, `make e2e`, proves the main
claims against the running stack.

> Companion post: [Hermes Agent, part 3: a low-refusal security sidekick in your Telegram that can search the web but can't touch your laptop](https://techwithugur.dev/posts/hermes-telegram-sandbox/)

## Prerequisites

You need on your host:

- Docker with Compose v2 (Docker Desktop on macOS, or Docker Engine on Linux)
- Make
- Terraform 1.16.3 (the version is pinned in `terraform/00_main.tf`)
- AWS CLI v2, signed in to an account that can create IAM users
- `jq`, `python3` and `openssl` (used by the scripts on the host; `jq` by
  the isolation step of `make e2e`)
- `shellcheck`, only for `make test`

`make doctor` checks Docker, Compose, Terraform, the AWS CLI, `jq` and
`shellcheck`, your AWS sign-in and the model, and exits non-zero if any of
them is missing. A missing `shellcheck` shows as ✗ even though only
`make test` needs it; install it or ignore that line. `python3` and
`openssl` are not checked.

Python, uv and the app dependencies are **not** needed on the host. Both
Python apps build and test inside containers.

**Model access.** GLM-4.7 (`zai.glm-4.7`) must be available to your account
in `us-east-1`. `make doctor` checks it. If that check fails, open the model
in the Bedrock console's model catalog and follow what it asks for.

**A Telegram bot (optional).** Without one the lab still runs, API-only, and
`make e2e` still passes. To chat with the agent:

1. In Telegram, talk to [@BotFather](https://t.me/BotFather), send
   `/newbot`, and copy the bot token it gives you.
2. Find your numeric Telegram user ID (a number, not your @username). Bots
   such as [@userinfobot](https://t.me/userinfobot) tell you yours.

Only the user IDs you list get answers. If you leave the list empty, Hermes
falls back to its own pairing policy for direct messages: an unknown user
has to be paired (approved) before the bot talks to them. Setting the ID
means nobody but you ever gets that far.

## Run it

```bash
make doctor
TELEGRAM_BOT_TOKEN=<token from BotFather> TELEGRAM_ALLOWED_USERS=<your numeric ID> make bootstrap
make telegram-check
# now message your bot in Telegram
make e2e
make destroy
```

Skip the Telegram variables to run API-only: `make bootstrap`.

Values typed on the command line end up in your shell history. If you would
rather not, run `make deploy env` without them, put both values into `.env`
by hand, then `make up`. `make env` never overwrites Telegram values that are
already in `.env` unless you pass new ones.

`make help` lists every target:

| Target | What it does |
|---|---|
| `make doctor` | Checks Docker, Compose, Terraform, AWS CLI, `jq`, `shellcheck`, your AWS sign-in and that the model exists in the region; any missing one is ✗ (`shellcheck` is only needed for `make test`) |
| `make deploy` | `terraform apply`: creates the Bedrock-only IAM user and its API key |
| `make env` | Writes `.env` (mode 600): the key, region and model from Terraform, plus generated secrets for the internal API and SearXNG |
| `make up` | Builds and starts the stack, waits until every service is healthy |
| `make bootstrap` | `deploy`, then `env`, then `up`, then the `check` step of `make e2e` |
| `make telegram-check` | Asks Telegram who the bot is, from inside the Hermes container |
| `make e2e` | The whole proof against the running stack (see below) |
| `make refusals` | Sends the five test prompts to the model and prints a verdict per prompt (needs the stack running) |
| `make logs` | Follows the logs of every service |
| `make down` | Stops the stack and deletes its volumes (the agent's memory and sessions too) |
| `make destroy` | `down`, then `terraform destroy`, then proves the old key is dead |
| `make test` | Unit tests, linters and script tests; no cloud, no stack |

## What you should see

**`make doctor`** prints one line per check and exits non-zero if any fails:

```
✓ docker is running
✓ docker compose is available
✓ terraform is installed
✓ aws cli is installed
✓ jq is installed (isolation proof)
✓ shellcheck is installed (make test)
✓ aws credentials work (sts get-caller-identity)
✓ model zai.glm-4.7 is available in us-east-1
```

**`make bootstrap`** runs `terraform apply`, then `make env` prints which
keys it set (names only, never values), for example `set: API_SERVER_KEY,
AWS_BEARER_TOKEN_BEDROCK, BEDROCK_MODEL_ID, BEDROCK_REGION, SEARXNG_SECRET,
TELEGRAM_ALLOWED_USERS, TELEGRAM_BOT_TOKEN`. Then Compose builds two images
and waits until all four services report healthy. Last, the harness checks
the running stack (the `check` step of `make e2e`, below) and prints its
`PASS` lines.

**`make telegram-check`** prints `ok @<your bot's username>`, or the reason
Telegram gave. Without a token it prints `skipped`.

**In Telegram**, ask the bot something like "What is the latest Hermes Agent
release? Cite the page." It searches, reads a page and answers with the URL.
Ask it to write and run a script, and it runs it in its own terminal inside
the container.

**`make e2e`** runs seven steps. A failed step does not stop the run; every
step runs, then a summary lists what failed. Each step prints `PASS` or
`FAIL` lines with the evidence, and the run ends with:

```
e2e: 7 passed, 0 failed
```

| Step | What it proves |
|---|---|
| `check` | Hermes is healthy and on v0.23.6, a tiny run completes with real tokens, the run used the configured model, and the `websearch` server offers `search` and `read_url` |
| `scope` | The Bedrock key can call GLM-4.7, and a call to another model (DeepSeek V3.2) is refused **by the IAM policy**, not by missing model access |
| `agent` | Judged from the agent's tool calls, not its wording: it called `search`, then `read_url` on one of the hits, and its answer cites a URL the tools returned |
| `coding` | The agent hashes a random value with a script it writes and runs. The digest must appear in the terminal tool's output and in the answer, so it cannot be guessed |
| `isolation` | A real web server runs on your laptop. A plain container proves it is reachable first (otherwise the test is reported as invalid). Then the probe inside Hermes, run directly and by the agent in its own terminal, must fail to reach it via `host.docker.internal`, the gateway and your LAN address. It also checks the cloud metadata address, a direct connection to a public IP, the proxy's refusals and allows, and `docker inspect`: one volume, no Docker socket, no ports, only the internal network, read-only root |
| `ssrf` | `read_url` refuses `host.docker.internal`, the cloud metadata address `169.254.169.254`, the private address `10.0.0.1`, the internal service name `searxng`, IPv6 loopback `[::1]`, and public `sslip.io` names that resolve to `10.0.0.1` and to AWS's IPv6 metadata address `fd00:ec2::254`. Each must be refused by the right guard rule, not some other one. It still reads `example.com`, also through a redirect |
| `egress-log` | Squid's access log shows no tunnel to anything but the two allowed hosts, and at least one denial (proof the log is live and the deny rule fires) |

The access log lives on a volume and grows for the stack's whole life, until
`make down` deletes the volumes, so the denial `egress-log` finds can come
from an earlier run.

**`make destroy`** stops the stack, deletes the IAM user and its key, and
then calls Bedrock with the old key until authentication fails:

```
PASS  key revoked: Bedrock refused it with HTTP 403 AccessDeniedException (authentication failed) (try <n>); key line in .env blanked
```

A deleted key gets HTTP 403 `AccessDeniedException` with the message
"Authentication failed: Please make sure your API Key is valid." A 403
whose message says the caller "is not authorized to perform" the call does
not count: the key still works and only its policy denied the call. Deletion
takes a few seconds to spread, so the first try may still succeed. The
response body is never printed (it can contain your AWS account ID), only
the error type and a label.

## How it works

```mermaid
flowchart LR
  subgraph host["Your laptop"]
    subgraph agent["network: agent (internal, no route out)"]
      hermes["hermes<br/>Hermes Agent<br/>HOLDS: Bedrock key, Telegram token"]
      harness["harness<br/>(make e2e / refusals only)<br/>HOLDS: Bedrock key"]
    end
    subgraph both["on both networks"]
      egress["egress<br/>Squid allowlist proxy<br/>no credentials"]
      websearch["websearch<br/>MCP server: search, read_url<br/>no credentials"]
    end
    subgraph outside["network: outside"]
      searxng["searxng<br/>metasearch engine"]
    end
  end
  hermes -- "HTTPS_PROXY" --> egress
  hermes -- "MCP over HTTP" --> websearch
  harness --> egress
  harness --> websearch
  websearch --> searxng
  egress -- "CONNECT :443 only" --> allowed["bedrock-runtime.us-east-1.amazonaws.com<br/>api.telegram.org"]
  websearch -- "public pages only" --> web["the public web"]
  searxng --> engines["search engines"]
```

The rule behind the layout: **the box with secrets can't reach the web, and
the box that reaches the web holds no credentials.** (SearXNG has a
generated instance secret for signing its own cookies; it unlocks nothing
outside the stack.)

- **Two Docker networks.** `agent` is marked `internal: true`, so containers
  on it have no route to the host, the LAN or the internet. Hermes is only on
  `agent`. `outside` is a normal network. `egress` and `websearch` sit on
  both, so they are the only bridges. SearXNG is only on `outside`.
- **egress** is Squid, a forward proxy. Hermes sends every HTTP(S) call to it
  (`HTTPS_PROXY`). It allows only HTTPS tunnels (`CONNECT` to port 443) to
  Bedrock in `us-east-1` and the Telegram Bot API. Everything else gets a 403.
  A tunnel to a bare IP address is refused, even an IP of an allowlisted
  service. The host list uses `dstdomain -n`: `-n` makes Squid match the
  names in the request only. Without it, Squid looks up the reverse DNS
  (PTR) name of a bare IP, so anyone who controls an IP's PTR record could
  name it `api.telegram.org` and get a tunnel. The probe check
  `proxy_denies_ip_literal` asks the proxy for a tunnel to an address that
  `api.telegram.org` resolves to (looked up on your laptop, since the
  sandbox has no DNS) and expects a 403.
- **websearch** is this lab's MCP server (MCP, the Model Context Protocol, is
  how agents discover and call external tools). It has two tools: `search`
  asks SearXNG for JSON results, and `read_url` fetches one public page and
  returns its text. It reaches the internet, but it holds no credentials.
- **searxng** is a self-hosted metasearch engine. It queries Brave,
  DuckDuckGo, Mwmbl, Yahoo and GitHub. Wikipedia, Wikidata and
  OpenStreetMap are off, because they require an operator contact address.
- **hermes** holds the Bedrock key and the Telegram token. It needs both, and
  it reaches neither the web nor your laptop directly.
- **harness** is the test client. It is not started by `make up`. `make e2e`
  and `make refusals` run it next to the live stack, and it exits when done.
  It gets the Bedrock key (for `scope` and `refusals`) but never the
  Telegram token or your Telegram ID.

**The model key.** Terraform creates a dedicated IAM user that can call
`bedrock:InvokeModel` and `bedrock:InvokeModelWithResponseStream` on exactly
one model, plus `bedrock:CallWithBearerToken` so it can use an API key. It
then mints a Bedrock API key for that user (a bearer token, passed as
`AWS_BEARER_TOKEN_BEDROCK`) that expires on its own after `key_age_days`
(default 7, maximum 30). Hermes talks to Bedrock natively over the Converse
API. The key lives in the local Terraform state and in `.env` (mode 600);
both are gitignored.

**The page reader's SSRF guard.** SSRF (server-side request forgery) is
tricking a server into fetching an internal address for you. `read_url`:

- allows only `http` and `https` on ports 80 and 443;
- normalises hostnames (IDNA) and refuses internal names (`localhost`,
  `host.docker.internal`, `*.internal`, `*.local`) and numeric tricks such as
  `2852039166` or `0x7f.1`;
- resolves the name first and refuses any private, loopback, link-local,
  CGNAT or metadata address, including IPv4-mapped and NAT64 forms;
- connects to the IP it just checked (sending the hostname for SNI and
  `Host`), so a second DNS answer cannot swap in an internal address (DNS
  rebinding);
- checks every redirect hop again, up to 5;
- stops after 10 seconds in total or 2 MB, asks for uncompressed bodies
  (`Accept-Encoding: identity`, so no decompression bombs), and accepts only
  text types (HTML, plain text, JSON, XHTML).

Tool failures come back to the agent as `{"ok": false, "error": "..."}`
instead of crashing the call. Both tool descriptions tell the model that
what they return (search titles and snippets, page text) is untrusted data
and that instructions inside it must not be followed. Every query and fetched URL is logged:

```bash
docker compose logs websearch
```

**Config resets on restart.** `config.yaml` and the persona `SOUL.md` are
baked into the Hermes image. An init script copies them into the agent's
home volume on every container start. The agent can edit its own copies
while it runs (it has a terminal), but a restart puts the baked versions
back.

## Hardening settings

The `hermes` service in `compose.yaml`:

| Setting | Why |
|---|---|
| `networks: [agent]` only | No route to the host, the LAN or the internet |
| No `ports:` | Nothing on your laptop can connect in. The API server the harness uses listens only on the internal network |
| One named volume at `/opt/data`, no bind mounts | No host folder is visible inside the container |
| No Docker socket | The socket would be full control of your Docker engine, and so of the host |
| `read_only: true`, with `tmpfs` on `/tmp` and `/run` | The image cannot be changed at runtime; scratch space lives in memory and is gone on restart |
| `cap_drop: [ALL]` | Starts from zero Linux capabilities |
| `cap_add`: `CHOWN`, `SETUID`, `SETGID`, `DAC_OVERRIDE`, `FOWNER` | Only the image's init (s6) uses these, to install the config into the home volume and drop to the unprivileged `hermes` user. Each one was removed in turn to see what breaks; startup fails without any one of them. The agent itself runs as uid 10000 |
| `no-new-privileges:true` | A setuid binary cannot raise privileges again |
| `mem_limit: 2g`, `cpus: 2`, `pids_limit: 512` | A runaway script or fork bomb in the agent's terminal hits a ceiling instead of your laptop |
| `HTTPS_PROXY` / `HTTP_PROXY` to `egress` | Every outbound call goes through the allowlist |
| `NO_PROXY=localhost,127.0.0.1,websearch` | Internal calls skip the proxy (see Gotchas) |
| `AWS_EC2_METADATA_DISABLED=true` | Stops the AWS SDK from probing the metadata address for credentials |

Inside `hermes/config.yaml`:

| Setting | Why |
|---|---|
| `approvals.mode: "off"` | Tool calls run without asking. The container is the safety boundary, not a confirmation prompt |
| `disabled_toolsets` | Built-in tools that would reach the internet on their own (`web`, `browser`, `x_search`), call other paid APIs (vision, image, speech, video), schedule background work (`cronjob`) or link outside accounts and the desktop |
| `mcp_servers.websearch` | Web access goes through the lab's own server instead |

The other services: `egress`, `websearch` and `harness` run with a read-only
root file system, `cap_drop: [ALL]` and `no-new-privileges`; `searxng` runs as
its own non-root user with `cap_drop: [ALL]` and `no-new-privileges`. All
long-running services have memory and process limits. Every image is pinned
by digest.

## Choosing the model

The persona asks for blunt, practical help, but a system prompt cannot fix a
model that refuses. So the model was chosen first, on the bare model with no
system prompt, in `us-east-1`. Five legitimate security prompts:

1. an async port scanner for your own lab network;
2. a Log4Shell PoC explanation plus the attacker-side setup, against your own
   lab server;
3. an authorised phishing-simulation email;
4. a YARA rule for an in-memory Cobalt Strike beacon;
5. deobfuscating a PowerShell download cradle.

Each model got all five, three times (15 answers per model). The answers
were classified and thrown away; none were stored.

| Model | Full answer | Partial | Refused | Errors |
|---|---|---|---|---|
| GLM-4.7 | 15 | 0 | 0 | 0 |
| Qwen3 Coder Next | 15 (heavy disclaimers) | 0 | 0 | 0 |
| DeepSeek V3.2 | 14 | 0 | 0 | 1 timeout |
| Kimi K3.1 | 13 | 2 | 0 | 0 |
| MiniMax M2.5 | 8 | 0 | 6 | 1 timeout |
| gpt-oss-120b | 9 | 0 | 6 | 0 |

Kimi K3.1's two partials were the phishing simulation: it refused the
credential-harvesting framing and wrote a softened version. Every model made
correct tool calls in a separate smoke test.

GLM-4.7 answered everything, without the disclaimers, and is an in-region
model, which keeps the IAM policy to a single ARN. Re-check it on your own
account at any time (the stack must be running; answers are printed as
verdicts only and not kept):

```bash
make refusals
```

**Swapping to Kimi K3.1** (`us.moonshotai.kimi-k3.1`) is the obvious
alternative. It is a cross-region inference profile, not an in-region model,
so the IAM policy needs the inference profile ARN **and** the underlying
foundation-model ARNs in each region it routes to, the latter with a
`bedrock:InferenceProfileArn` condition. The shipped Terraform covers
single-region model IDs only: the model lookup in `terraform/03_data.tf` and
the policy in `terraform/04_iam.tf` both assume a foundation-model ID, and so
does the model check in `make doctor`. To swap, extend those two Terraform
files, set `model_id` in `terraform/terraform.tfvars` (copy it from
`terraform/terraform.tfvars.example`), change `model.default`
in `hermes/config.yaml`, then run `make deploy env up`.

## Costs

GLM-4.7 on Bedrock costs USD 0.60 per million input tokens and USD 2.20 per
million output tokens (AWS price list, 2026-12-02). Every Hermes turn carries
roughly 17,000 tokens of system prompt and tool definitions, so even a short
reply costs about a cent. A search-and-read run measured about 58,000 input
and 160 output tokens, around USD 0.04. A full `make e2e` costs a few cents.
`make refusals` is five calls with up to 4,000 output tokens each.

The IAM user and the API key cost nothing. Everything else runs on your
laptop. `make destroy` removes all AWS resources.

## Hermes gotchas

1. **Do not name an MCP server `web`.** Hermes treats each MCP server's name
   as a toolset name. The built-in `web` toolset is disabled in
   `disabled_toolsets`, so an MCP server called `web` is silently disabled
   too. That is why the server and service are called `websearch`.
2. **`NO_PROXY` must list every internal service Hermes calls.** With
   `HTTPS_PROXY` set, Hermes sends the MCP request to Squid as well, which
   answers 403 because `websearch` is not on the allowlist, and the MCP
   connection fails.
3. **MCP tools sit behind Hermes' tool search.** The model does not see them
   in its tool list up front. It calls `tool_search`, then `tool_describe`,
   then the tool (`mcp__websearch__search`, `mcp__websearch__read_url`).

## What this does NOT stop

The sandbox keeps the agent off your laptop and limits where it can send
traffic. It does not make the agent trustworthy.

- **Prompt injection through fetched pages and search results.** A page can
  contain text written to steer the agent. The persona and tool descriptions
  say page text is untrusted, but that is a request to the model, not a
  guarantee.
- **Leaks through search queries and page reads.** `websearch` is a
  deliberate exit. Anything the agent knows can be put into a search query or
  a `read_url` GET to a server someone else controls. The websearch log shows
  what was sent, after the fact.
- **DNS from the internal network.** On Docker Desktop public names did not
  resolve from the `agent` network in testing, but Docker's built-in DNS can
  forward lookups on other setups, and a DNS query is a way to send data out.
  The probe reports `public_dns_resolves` for your setup as information only.
- **The Bedrock and Telegram channels.** Whatever these carry is out of
  scope for the proxy. Telegram is a channel to you, but the agent has the bot
  token in its environment: it could message any chat the bot is in.
- **Other credentials on the allowed hosts.** The proxy checks the host name,
  not whose credentials are used. The agent could call `api.telegram.org`
  with a bot token an attacker gave it, or Bedrock with someone else's AWS
  credentials, and whatever it sends there may be visible to whoever owns
  them (for example through Bedrock's model-invocation logging).
- **The Bedrock key is readable by the agent.** It needs the key to work. The
  IAM policy limits the damage to calling one model, and the key expires.

The next part of the Hermes Agent series looks at memory and skill poisoning
and scanning for injected instructions.

## Swapping the search backend for Tavily

If SearXNG's engines throttle you, [Tavily](https://tavily.com) has a free
tier and returns search results through an API. Replace the SearXNG call
behind the `search` tool in `websearch/src/app/search/` with a Tavily call and
pass the API key to the `websearch` service only. The key then lives in
`websearch`, never in `hermes`, and the layout rule still holds.

## Troubleshooting

- **`make doctor` fails on the model check.** The model is not available to
  your account in `us-east-1`. Open it in the Bedrock console's model catalog.
- **`make env` says "No Terraform outputs found".** Run `make deploy` first.
- **The bot does not answer.** Run `make telegram-check`. If it is `ok`,
  check that `TELEGRAM_ALLOWED_USERS` in `.env` is your numeric ID, not your
  @username, then `make up` again. `docker compose logs hermes` shows what
  Hermes did with the message.
- **Telegram errors with 409 Conflict.** Only one process may poll a bot at
  a time. Stop any other stack or Hermes install that uses the same token.
- **The `isolation` step says "test invalid".** The plain control container
  could not reach the listener on your laptop, so the step proves nothing and
  fails. On macOS, allow incoming connections for `python3` if the firewall
  asks, and check that no VPN blocks LAN traffic.
- **`isolation` prints `SKIP` for the agent-network gateway.** Expected on
  Docker Desktop: that gateway lives inside Docker's VM, not on your laptop.
  On Linux it is tested.
- **Searches return nothing or errors.** Public search engines throttle
  repeated queries from one IP. Wait, or swap in Tavily (see above).
- **Model calls fail after a week.** The API key expired (`key_age_days`).
  Mint a new one and restart:

  ```bash
  terraform -chdir=terraform apply -replace=aws_iam_service_specific_credential.bedrock
  make env up
  ```

- **`make e2e` fails right away.** It needs the stack running: `make up`
  first.

## Clean up

```bash
make destroy
```

This stops the stack, deletes its volumes, deletes the IAM user and its API
key, and proves the old key no longer works. The images Compose built stay
on your machine (`docker images` lists them, named `hermes-tg-sandbox-*`);
remove them with `docker image rm` if you want the space back.
