# Two stages share one base: "runtime" is what a reader runs, "dev" adds
# the quality tools so the same image layers can also run the checks.

# --- runtime: the application and nothing else it does not need -------
FROM python:3.12.9-slim AS runtime
# uv installs from the lockfile so every build gets identical packages.
COPY --from=ghcr.io/astral-sh/uv:0.9.16 /uv /uvx /bin/
WORKDIR /app
# Byte-compile once at build time so start-up stays fast.
ENV UV_COMPILE_BYTECODE=1
# Dependencies first: only the project files are copied, so this layer
# is cached until pyproject.toml or the lockfile changes.
COPY pyproject.toml uv.lock ./
# --no-dev keeps test and lint tools out of the runtime image;
# --no-install-project leaves the app itself for the step after the copy.
RUN uv sync --locked --no-dev --no-install-project
# The application code changes often, so it comes after the dependencies.
COPY src ./src
# Only the statistics text is copied: the attacker may learn English
# from it, but the sender's messages (corpus/messages.txt) stay out.
COPY corpus/statistics.txt ./corpus/statistics.txt
# Install the app itself on top of the cached dependencies.
RUN uv sync --locked --no-dev
# Put the app on PATH so a service can run `app <command>` directly,
# without `uv run` re-checking the environment on every step.
ENV PATH="/app/.venv/bin:$PATH"
CMD ["app"]

# --- dev: the runtime image plus the quality tools --------------------
FROM runtime AS dev
# A second sync adds the dev dependency group on top of the runtime one.
RUN uv sync --locked
