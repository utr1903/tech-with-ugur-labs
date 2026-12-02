.DEFAULT_GOAL := help
.PHONY: help doctor deploy env up down logs bootstrap

help: ## Show this help
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-10s %s\n", $$1, $$2}'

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

bootstrap: ## deploy, env, then up
	$(MAKE) deploy && $(MAKE) env && $(MAKE) up
