# Two stages share one base: "runtime" is what a reader runs, "dev" adds
# the quality tools so the same image layers can also run the checks.

# --- runtime: the application and nothing else it does not need -------
FROM python:3.12.9-slim AS runtime
# uv installs from the lockfile so every build gets identical packages.
COPY --from=ghcr.io/astral-sh/uv:0.9.16 /uv /uvx /bin/
WORKDIR /app
# Byte-compile once at build time so start-up stays fast.
ENV UV_COMPILE_BYTECODE=1
# Dependencies first: this layer is cached until the lockfile changes.
COPY pyproject.toml uv.lock ./
COPY src ./src
# Only the statistics text is copied: the attacker may learn English
# from it, but the sender's messages (corpus/messages.txt) stay out.
COPY corpus/statistics.txt ./corpus/statistics.txt
# --no-dev keeps test and lint tools out of the runtime image.
RUN uv sync --locked --no-dev
CMD ["uv", "run", "--no-sync", "app"]

# --- dev: the runtime image plus the quality tools --------------------
FROM runtime AS dev
# A second sync adds the dev dependency group on top of the runtime one.
RUN uv sync --locked
