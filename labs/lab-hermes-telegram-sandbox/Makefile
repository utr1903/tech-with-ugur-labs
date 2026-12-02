.DEFAULT_GOAL := help
.PHONY: help doctor deploy env

help: ## Show this help
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-10s %s\n", $$1, $$2}'

doctor: ## Check docker, terraform and AWS access
	@./scripts/doctor.sh

deploy: ## Create the Bedrock-only user and API key
	@./scripts/deploy_cloud.sh

env: ## Write .env (keys from Terraform, generated secrets)
	@./scripts/make_env.sh
