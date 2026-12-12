# Targets are conveniences over Docker Compose; nothing needs a local
# Python install.

.PHONY: test

# Run the whole quality gate (lint, format check, types, dependency
# check and tests) in a container; --build keeps the image current.
test:
	docker compose --profile steps run --rm --build test
