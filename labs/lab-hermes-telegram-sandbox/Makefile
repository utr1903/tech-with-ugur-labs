.DEFAULT_GOAL := help
.PHONY: help doctor deploy env up down logs bootstrap e2e telegram-check refusals destroy test

help: ## Show this help
	@grep -E '^[a-z0-9-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-15s %s\n", $$1, $$2}'

doctor: ## Check docker, terraform and AWS access
	@./scripts/doctor.sh

deploy: ## Create the Bedrock-only user and API key
	@./scripts/deploy_cloud.sh

env: ## Write .env (keys from Terraform, generated secrets)
	@./scripts/make_env.sh

up: ## Build and start the stack, wait until healthy
	docker compose up -d --build --wait

down: ## Stop the stack and delete its volumes
	docker compose down -v

logs: ## Follow the logs of every service
	docker compose logs -f

bootstrap: ## deploy, env, up, then check the running stack
	$(MAKE) deploy && $(MAKE) env && $(MAKE) up
	docker compose run --rm --build --no-deps harness check

e2e: ## Run the whole proof against the running stack
	@./scripts/e2e.sh

telegram-check: ## Check the Telegram bot token from inside the sandbox
	@./scripts/telegram_check.sh

refusals: ## Five everyday security prompts against the model
	docker compose run --rm --build --no-deps harness refusals

destroy: ## Stop the stack, delete the AWS user, prove the key is dead
	$(MAKE) down
	./scripts/deploy_cloud.sh --destroy
	./scripts/verify_revoked.sh

test: ## Unit tests, linters and script tests (no cloud, no stack)
	docker build --target test websearch
	docker build --target test harness
	shellcheck scripts/*.sh hermes/probe.sh hermes/cont-init.d/00-lab-config
	@for t in scripts/*_test.sh; do "./$$t" || exit 1; done
