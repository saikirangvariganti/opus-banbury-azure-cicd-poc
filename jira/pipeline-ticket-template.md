# Pipeline Run — Jira Ticket Template

## Purpose

This template is used to automatically create or update Jira tickets in project **OPS** whenever a pipeline run starts, completes, or fails. It links CI/CD events in Azure DevOps and GitHub Actions back to Jira for traceability.

---

## Ticket Template

### Summary
```
[{{status}}] Pipeline: {{pipeline_name}} — Build #{{build_number}} ({{branch}})
```

### Description

**Pipeline Details**

| Field | Value |
|-------|-------|
| Pipeline Name | `{{pipeline_name}}` |
| Build Number | `{{build_number}}` |
| Status | `{{status}}` |
| Branch | `{{branch}}` |
| Commit SHA | `{{commit_sha}}` |
| Triggered By | `{{triggered_by}}` |
| Start Time | `{{start_time}}` |
| End Time | `{{end_time}}` |
| Duration | `{{duration_seconds}}s` |

**Pipeline URL:** [View Run]({{pipeline_url}})

**Stages Completed:**
{{#each stages}}
- `{{name}}`: {{status}} ({{duration}}s)
{{/each}}

**Docker Images Published:**
{{#each docker_images}}
- `{{image}}:{{tag}}`
{{/each}}

**Deployment Targets:**
{{#each deployments}}
- Environment: `{{environment}}` → App Service: `{{app_service_name}}` → Status: `{{status}}`
{{/each}}

---

### Labels
- `cicd`
- `azure-devops`
- `{{environment}}`
- `automated`

### Priority
- On failure: **High**
- On success: **Low**

### Components
- `Backend API`
- `Frontend`
- `Infrastructure`

---

## Webhook Event Mapping

| Event | Jira Action | Notes |
|-------|-------------|-------|
| `pipeline.started` | Create ticket (if not exists) | Sets status to In Progress |
| `pipeline.completed` | Update ticket | Sets status to Done, adds build artifacts |
| `pipeline.failed` | Update ticket + flag | Sets status to Blocked, assigns to on-call |

---

## Variable Reference

| Variable | Source | Example |
|----------|--------|---------|
| `{{pipeline_name}}` | Azure DevOps / GitHub | `opus-banbury-azure-cicd-poc` |
| `{{build_number}}` | `BUILD_BUILDID` / `GITHUB_RUN_NUMBER` | `42` |
| `{{status}}` | Pipeline result | `succeeded`, `failed` |
| `{{branch}}` | `BUILD_SOURCEBRANCH` / `GITHUB_REF` | `main` |
| `{{commit_sha}}` | `BUILD_SOURCEVERSION` / `GITHUB_SHA` | `abc1234` |
| `{{triggered_by}}` | Build requester | `john.doe@opus-banbury.com` |
| `{{pipeline_url}}` | Build URL | `https://dev.azure.com/...` |
| `{{environment}}` | Stage variable | `dev`, `staging`, `prod` |

---

## Integration Notes

1. The webhook is configured in `jira/webhook-config.json`
2. The JIRA API token is stored in Azure Key Vault as `JIRA-API-TOKEN`
3. The Jira project key is `OPS` — all tickets are created under this project
4. Failed production deployments automatically assign the ticket to the DevOps on-call engineer
5. Tickets are linked to the Git commit via the `commit_sha` field for full traceability
