.PHONY: install test lint run docker tf-check

install:
	pip install -r requirements-dev.txt

test:
	pytest -q

lint:
	ruff check . && ruff format --check .

run:
	uvicorn app.main:app --reload

docker:
	docker compose up --build

tf-check:
	cd infra/terraform && terraform fmt -check && terraform init -backend=false && terraform validate
