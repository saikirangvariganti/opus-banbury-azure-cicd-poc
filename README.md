# Opus Banbury Azure CI/CD POC

**GitHub Repository:** https://github.com/saikirangvariganti/opus-banbury-azure-cicd-poc

A proof-of-concept demonstrating production-grade Azure DevOps pipelines and GitHub Actions CI/CD workflows for a polyglot application stack (.NET 8 API + React frontend), integrated with Azure Container Registry, Azure App Service, Azure Key Vault, and Terraform-managed infrastructure.

---

## Overview

This POC demonstrates the full CI/CD lifecycle as required for the Azure DevOps Engineer role at Opus Banbury:

- **Multi-stage Azure DevOps pipelines** — Build, Test, Docker, Deploy-Dev, Deploy-Prod with approval gates
- **GitHub Actions parity** — identical flow using OIDC authentication to Azure
- **Docker multi-stage builds** — optimised images for .NET 8 and React (nginx-served)
- **Azure Container Registry (ACR)** — private image registry with managed identity pull access
- **Azure App Service** — containerised Linux web app with health check probes
- **Azure Key Vault** — secrets management with App Service managed identity access
- **Terraform** — fully declarative Azure infrastructure (App Service, ACR, Key Vault, Functions)
- **NuGet + npm dependency management** — validated by the dependency checker script
- **Jira integration** — webhook-based pipeline event notifications to Jira project OPS

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                   Developer Workstation                  │
│  git push ──► GitHub / Azure Repos                      │
└────────────────────────┬────────────────────────────────┘
                         │
         ┌───────────────┴───────────────┐
         ▼                               ▼
  Azure DevOps Pipeline           GitHub Actions
  azure-pipelines.yml             .github/workflows/ci-cd.yml
         │                               │
  ┌──────▼───────────────────────────────▼──────┐
  │               Pipeline Stages                │
  │  Build (.NET restore/build)                  │
  │     ↓                                        │
  │  Test (unit tests + coverage)                │
  │     ↓                                        │
  │  Docker (build + push to ACR)                │
  │     ↓                                        │
  │  Deploy-Dev (az webapp deploy, dev)          │
  │     ↓                                        │
  │  Deploy-Prod (approval gate + prod deploy)   │
  └──────────────────────────────────────────────┘
         │
         ▼
  ┌──────────────────────────────┐
  │    Azure Infrastructure      │
  │                              │
  │  ACR (opusbanburyacr)        │
  │  App Service (Linux)         │
  │  Key Vault                   │
  │  Azure Functions             │
  │  Resource Group              │
  └──────────────────────────────┘
         │
         ▼
  ┌──────────────────────────────┐
  │   Jira Integration (OPS)     │
  │   Webhook → ticket updates   │
  └──────────────────────────────┘
```

---

## Components

### Azure DevOps Pipeline (`azure-devops/azure-pipelines.yml`)
Five-stage pipeline with variable groups:
| Stage | Description |
|-------|-------------|
| `Build` | `dotnet restore` + `dotnet build --configuration Release` |
| `Test` | `dotnet test` with XPlat Code Coverage + Cobertura report |
| `Docker` | `docker build` + push `.NET API` and `React` images to ACR |
| `Deploy-Dev` | `az webapp config container set` to dev App Service |
| `Deploy-Prod` | Protected by Azure DevOps environment approval gate |

**Variables:** `ACR_NAME`, `APP_SERVICE_NAME`, `IMAGE_TAG` (= Build ID), `DOTNET_VERSION`

### GitHub Actions (`.github/workflows/ci-cd.yml`)
Mirrors the Azure DevOps pipeline using OIDC (no long-lived secrets):
| Job | Description |
|-----|-------------|
| `build` | `dotnet restore` + `dotnet build` |
| `test` | `dotnet test` with coverage upload |
| `docker` | OIDC login → `az acr login` → `docker build` + `push` |
| `deploy-dev` | Deploy to dev App Service |
| `deploy-prod` | `environment: production` — requires reviewer approval |

### Application
| Path | Description |
|------|-------------|
| `app/dotnet/` | Minimal ASP.NET Core 8 API with `/health`, `/api/info`, `/api/pipeline-status` endpoints |
| `app/react/` | React 18 frontend with npm build pipeline and nginx serving |

### Terraform (`terraform/`)
| File | Resources |
|------|-----------|
| `main.tf` | Resource Group, ACR, App Service Plan, Linux Web App, Key Vault, Functions |
| `variables.tf` | `environment`, `location`, `app_service_name`, `acr_name`, `key_vault_name` |
| `outputs.tf` | `app_service_url`, `acr_login_server`, `key_vault_uri` |

### Scripts (`scripts/`)
| Script | Purpose |
|--------|---------|
| `pipeline_validator.py` | Validates Azure DevOps pipeline, GitHub Actions, Terraform, Dockerfiles |
| `dependency_checker.py` | Checks NuGet, npm, and Docker base image dependencies |
| `pipeline_config.json` | Central configuration for all pipeline variables |

### Jira Integration (`jira/`)
- `webhook-config.json` — Jira REST API webhook configuration for pipeline events
- `pipeline-ticket-template.md` — Template for auto-created Jira tickets in project OPS

---

## Prerequisites

- Azure subscription with Contributor access
- Azure DevOps organisation + project
- GitHub account: `saikirangvariganti`
- Tools: `terraform >= 1.5`, `az CLI >= 2.50`, `docker >= 24`, `.NET SDK 8.0`, `Node.js 20`
- Python 3.9+ with `pip install -r requirements.txt`

---

## Usage

### 1. Infrastructure Provisioning (Terraform)
```bash
cd terraform
terraform init
terraform plan -var="environment=dev"
terraform apply -var="environment=dev"
```

### 2. Run Pipeline Validator
```bash
python scripts/pipeline_validator.py
```

### 3. Run Dependency Checker
```bash
python scripts/dependency_checker.py
```

### 4. Trigger Azure DevOps Pipeline
Push to `develop` branch to trigger `Deploy-Dev`, or to `main` to trigger `Deploy-Prod`.

### 5. Trigger GitHub Actions
Push to `develop` or `main` branch — workflow runs automatically.

---

## Testing

### Run all POC tests
```bash
pip install -r requirements.txt
python -m pytest tests/test_opus_banbury_poc.py -v
```

### Test categories
| Category | Count | What is validated |
|----------|-------|-------------------|
| Azure DevOps pipeline | 10 | YAML structure, stages, variables, triggers |
| GitHub Actions | 10 | Workflow structure, jobs, environments |
| Dockerfiles | 8 | Multi-stage builds, base images, EXPOSE/CMD |
| App files | 6 | Program.cs, App.csproj, package.json |
| Terraform | 8 | main.tf, variables.tf, outputs.tf |
| Scripts | 14 | Class/method presence, JSON validity |
| Jira | 5 | Webhook config, template existence |
| README | 6 | Required sections, GitHub URL |
| requirements.txt | 4 | Required packages |
| Integration | 14+ | Directory structure, file counts, end-to-end |

### Expected output
```
tests/test_opus_banbury_poc.py::... PASSED
...
85+ passed in X.XXs
```

---

## CI/CD Flow Summary

```
git push
   └── Pipeline triggers
         ├── Build stage: dotnet restore + dotnet build
         ├── Test stage: dotnet test + coverage report
         ├── Docker stage: docker build + push to ACR
         ├── Deploy-Dev: az webapp deploy (automatic on develop branch)
         └── Deploy-Prod: requires approval (main branch only)
                └── Jira webhook: notify OPS project on completion
```
