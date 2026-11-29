# Cloud AI Knowledge API

[![CI](https://github.com/MedhatSedhom/cloud-ai-knowledge-api/actions/workflows/ci.yml/badge.svg)](https://github.com/MedhatSedhom/cloud-ai-knowledge-api/actions/workflows/ci.yml)

A small, production-style **AI platform service**: a REST API that answers questions about an
internal knowledge base using **retrieval-augmented generation (RAG)**. It is containerised with
**Docker**, deployable to **AWS** with **Terraform**, and tested on every push with
**GitHub Actions**.

> All documents in this repo are made-up demo data (a fictional company handbook).

## What it does

1. You add documents (policies, runbooks, how-tos) through the API. They are stored in SQLite.
2. Each document is split into sentence chunks and indexed with TF-IDF.
3. You ask a question in plain English. The API finds the most relevant chunks and returns a
   grounded answer **with its sources and relevance scores**, so every answer can be traced back.
4. Questions are logged with PII redacted (emails, phone numbers, IBANs) and exposed as metrics.

```bash
$ curl -X POST localhost:8000/ask -H 'content-type: application/json' \
    -d '{"question": "What should I do if the health check fails?"}'
{
  "answer": "If the API health check fails, restart the container and check the CloudWatch logs. ...",
  "sources": [{"doc_id": 3, "title": "On-call runbook", "score": 0.687, ...}],
  "model": "extractive-local",
  "latency_ms": 0.13
}
```

## Tech stack

| Area | Technology |
|---|---|
| Language | Python 3.12, type hints, production coding standards (ruff lint + format) |
| API | FastAPI, Pydantic validation, auto-generated OpenAPI docs at `/docs` |
| Data | SQLite (documents + query log), plain SQL |
| AI / RAG | TF-IDF retriever + cosine similarity, pluggable generator interface (ready for Amazon Bedrock or another LLM) |
| Responsible AI | Input limits, PII redaction before logging, source attribution on every answer |
| Containers | Multi-stage Dockerfile, non-root user, health check, Docker Compose |
| Cloud (AWS) | VPC, public subnet, internet gateway, route table, security group, EC2, ECR, S3, IAM, CloudWatch Logs + alarm |
| Infrastructure as Code | Terraform (least-privilege IAM, encrypted private S3 bucket, IMDSv2, cost tags) |
| CI/CD | GitHub Actions: lint, unit tests, Docker build + smoke test, `terraform fmt` + `validate` |
| OS | Linux (Amazon Linux 2023 bootstrap via user data) |

## Architecture

```
                 ┌──────────────── AWS VPC 10.20.0.0/16 ────────────────┐
  client ──HTTP──▶  Security group :8000  ─▶  EC2 (Docker)               │
                 │                             └─ FastAPI container       │
                 │                                 ├─ SQLite volume       │
                 │                                 ├─ logs ─▶ CloudWatch  │
                 │                                 └─ backups ─▶ S3       │
                 └───────────────────────────────────────────────────────┘
  GitHub Actions ─ lint/test/build ─▶ image ─▶ ECR ─▶ pulled by EC2
```

## Run it locally

**With Docker (recommended):**

```bash
docker compose up --build
# open http://localhost:8000/docs
```

**With Python:**

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

**Run the tests:**

```bash
make lint
make test
```

## API endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Liveness check + document count |
| GET | `/metrics` | Documents, indexed chunks, query count, average latency and score |
| GET | `/documents` | List documents |
| GET | `/documents/{id}` | Get one document |
| POST | `/documents` | Add a document (re-indexes automatically) |
| DELETE | `/documents/{id}` | Delete a document |
| POST | `/ask` | Ask a question, get an answer with sources |

## Deploy to AWS

> This creates billable resources (a `t3.micro` is free-tier eligible). Run `terraform destroy` when you are done.

```bash
cd infra/terraform
cp terraform.tfvars.example terraform.tfvars   # set your IP in allowed_cidr
terraform init
terraform apply

# push the image to the ECR repository Terraform created
ECR=$(terraform output -raw ecr_repository_url)
aws ecr get-login-password | docker login --username AWS --password-stdin ${ECR%%/*}
docker build -t $ECR:latest ../.. && docker push $ECR:latest

terraform output api_url
```

## Configuration

| Variable | Default | Description |
|---|---|---|
| `DB_PATH` | `knowledge.db` | SQLite file location |
| `SEED_DEMO_DATA` | `true` | Load the fictional demo handbook on first start |
| `TOP_K` | `3` | Number of chunks retrieved per question |
| `S3_BUCKET` | unset | Bucket for document backups (set by Terraform) |

## Project structure

```
app/            FastAPI app, SQLite layer, retriever, generator, guardrails
data/           Fictional demo documents
tests/          API and unit tests (pytest)
infra/terraform AWS infrastructure as code
.github/        CI pipeline
```

## Roadmap

- Swap the extractive generator for an LLM via Amazon Bedrock behind the same interface
- Replace TF-IDF with embeddings and a vector store
- Move SQLite to Amazon RDS (PostgreSQL) and run on ECS Fargate behind a load balancer
- Remote Terraform state in S3 with locking

## License

MIT
