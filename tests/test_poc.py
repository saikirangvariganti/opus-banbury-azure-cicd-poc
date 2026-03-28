"""
Opus Banbury Azure CI/CD POC — Comprehensive Test Suite (test_poc.py)
85+ self-contained pytest tests covering all major POC components.
No live API calls. No cloud SDK imports.
"""

import json
import re
import sys
import pytest
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def read_file(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def load_yaml(path: Path):
    import yaml
    return yaml.safe_load(read_file(path))


def load_json(path: Path):
    return json.loads(read_file(path))


def get_pipeline_yaml():
    return load_yaml(REPO_ROOT / "azure-devops" / "azure-pipelines.yml")


def get_workflow_yaml():
    return load_yaml(REPO_ROOT / ".github" / "workflows" / "ci-cd.yml")


# ---------------------------------------------------------------------------
# 1. File existence — core files (12 tests)
# ---------------------------------------------------------------------------

class TestFileExistence:

    def test_azure_pipelines_yml_exists(self):
        assert (REPO_ROOT / "azure-devops" / "azure-pipelines.yml").exists()

    def test_github_actions_workflow_exists(self):
        assert (REPO_ROOT / ".github" / "workflows" / "ci-cd.yml").exists()

    def test_dotnet_dockerfile_exists(self):
        assert (REPO_ROOT / "app" / "dotnet" / "Dockerfile").exists()

    def test_react_dockerfile_exists(self):
        assert (REPO_ROOT / "app" / "react" / "Dockerfile").exists()

    def test_app_csproj_exists(self):
        assert (REPO_ROOT / "app" / "dotnet" / "App.csproj").exists()

    def test_program_cs_exists(self):
        assert (REPO_ROOT / "app" / "dotnet" / "Program.cs").exists()

    def test_appsettings_json_exists(self):
        assert (REPO_ROOT / "app" / "dotnet" / "appsettings.json").exists()

    def test_react_package_json_exists(self):
        assert (REPO_ROOT / "app" / "react" / "package.json").exists()

    def test_react_nginx_conf_exists(self):
        assert (REPO_ROOT / "app" / "react" / "nginx.conf").exists()

    def test_terraform_main_tf_exists(self):
        assert (REPO_ROOT / "terraform" / "main.tf").exists()

    def test_terraform_variables_tf_exists(self):
        assert (REPO_ROOT / "terraform" / "variables.tf").exists()

    def test_terraform_outputs_tf_exists(self):
        assert (REPO_ROOT / "terraform" / "outputs.tf").exists()

    def test_readme_exists(self):
        assert (REPO_ROOT / "README.md").exists()

    def test_requirements_txt_exists(self):
        assert (REPO_ROOT / "requirements.txt").exists()

    def test_pipeline_validator_py_exists(self):
        assert (REPO_ROOT / "scripts" / "pipeline_validator.py").exists()

    def test_dependency_checker_py_exists(self):
        assert (REPO_ROOT / "scripts" / "dependency_checker.py").exists()

    def test_pipeline_config_json_exists(self):
        assert (REPO_ROOT / "scripts" / "pipeline_config.json").exists()

    def test_jira_webhook_config_exists(self):
        assert (REPO_ROOT / "jira" / "webhook-config.json").exists()

    def test_jira_ticket_template_exists(self):
        assert (REPO_ROOT / "jira" / "pipeline-ticket-template.md").exists()


# ---------------------------------------------------------------------------
# 2. Azure DevOps Pipeline YAML structure (12 tests)
# ---------------------------------------------------------------------------

class TestAzureDevOpsPipeline:

    @pytest.fixture(scope="class")
    def pipeline_yaml(self):
        return get_pipeline_yaml()

    def test_pipeline_yaml_is_not_none(self, pipeline_yaml):
        assert pipeline_yaml is not None

    def test_pipeline_yaml_is_dict(self, pipeline_yaml):
        assert isinstance(pipeline_yaml, dict)

    def test_pipeline_has_trigger_key(self, pipeline_yaml):
        assert "trigger" in pipeline_yaml or "pr" in pipeline_yaml

    def test_pipeline_has_variables(self, pipeline_yaml):
        assert "variables" in pipeline_yaml

    def test_pipeline_acr_name_variable(self, pipeline_yaml):
        variables = pipeline_yaml.get("variables", {})
        assert "ACR_NAME" in variables

    def test_pipeline_app_service_name_variable(self, pipeline_yaml):
        variables = pipeline_yaml.get("variables", {})
        assert "APP_SERVICE_NAME" in variables

    def test_pipeline_image_tag_variable(self, pipeline_yaml):
        variables = pipeline_yaml.get("variables", {})
        assert "IMAGE_TAG" in variables

    def test_pipeline_dotnet_version_variable(self, pipeline_yaml):
        variables = pipeline_yaml.get("variables", {})
        assert "DOTNET_VERSION" in variables

    def test_pipeline_has_stages(self, pipeline_yaml):
        stages = pipeline_yaml.get("stages", [])
        assert len(stages) >= 4

    def test_pipeline_stage_names_include_build(self, pipeline_yaml):
        stage_names = [s.get("stage", "") for s in pipeline_yaml.get("stages", [])]
        assert any("build" in n.lower() for n in stage_names)

    def test_pipeline_stage_names_include_test(self, pipeline_yaml):
        stage_names = [s.get("stage", "") for s in pipeline_yaml.get("stages", [])]
        assert any("test" in n.lower() for n in stage_names)

    def test_pipeline_stage_names_include_docker(self, pipeline_yaml):
        stage_names = [s.get("stage", "") for s in pipeline_yaml.get("stages", [])]
        assert any("docker" in n.lower() for n in stage_names)

    def test_pipeline_stage_names_include_deploy_dev(self, pipeline_yaml):
        stage_names = [s.get("stage", "") for s in pipeline_yaml.get("stages", [])]
        assert any("dev" in n.lower() or "deploy" in n.lower() for n in stage_names)

    def test_pipeline_stage_names_include_deploy_prod(self, pipeline_yaml):
        stage_names = [s.get("stage", "") for s in pipeline_yaml.get("stages", [])]
        assert any("prod" in n.lower() for n in stage_names)

    def test_pipeline_acr_name_value(self, pipeline_yaml):
        variables = pipeline_yaml.get("variables", {})
        assert "opusbanbury" in variables.get("ACR_NAME", "").lower()

    def test_pipeline_trigger_includes_main_branch(self):
        content = read_file(REPO_ROOT / "azure-devops" / "azure-pipelines.yml")
        assert "main" in content

    def test_pipeline_references_dotnet_restore(self):
        content = read_file(REPO_ROOT / "azure-devops" / "azure-pipelines.yml")
        assert "dotnet restore" in content

    def test_pipeline_references_dotnet_build(self):
        content = read_file(REPO_ROOT / "azure-devops" / "azure-pipelines.yml")
        assert "dotnet build" in content

    def test_pipeline_references_docker_build(self):
        content = read_file(REPO_ROOT / "azure-devops" / "azure-pipelines.yml")
        assert "Docker" in content

    def test_pipeline_references_acr_login(self):
        content = read_file(REPO_ROOT / "azure-devops" / "azure-pipelines.yml")
        assert "acr login" in content.lower() or "AzureCLI" in content

    def test_pipeline_references_health_check(self):
        content = read_file(REPO_ROOT / "azure-devops" / "azure-pipelines.yml")
        assert "health" in content.lower()


# ---------------------------------------------------------------------------
# 3. GitHub Actions workflow (10 tests)
# ---------------------------------------------------------------------------

class TestGitHubActionsWorkflow:

    @pytest.fixture(scope="class")
    def workflow_yaml(self):
        return get_workflow_yaml()

    def test_workflow_has_on_trigger(self, workflow_yaml):
        on_trigger = workflow_yaml.get("on", workflow_yaml.get(True, {}))
        assert on_trigger is not None and on_trigger != {}

    def test_workflow_has_push_trigger(self, workflow_yaml):
        on_trigger = workflow_yaml.get("on", workflow_yaml.get(True, {}))
        assert "push" in on_trigger

    def test_workflow_has_pull_request_trigger(self, workflow_yaml):
        on_trigger = workflow_yaml.get("on", workflow_yaml.get(True, {}))
        assert "pull_request" in on_trigger

    def test_workflow_has_env_block(self, workflow_yaml):
        assert "env" in workflow_yaml

    def test_workflow_env_has_acr_name(self, workflow_yaml):
        env = workflow_yaml.get("env", {})
        assert "ACR_NAME" in env

    def test_workflow_has_jobs(self, workflow_yaml):
        jobs = workflow_yaml.get("jobs", {})
        assert len(jobs) >= 4

    def test_workflow_has_build_job(self, workflow_yaml):
        jobs = workflow_yaml.get("jobs", {})
        assert any("build" in k.lower() for k in jobs)

    def test_workflow_has_test_job(self, workflow_yaml):
        jobs = workflow_yaml.get("jobs", {})
        assert any("test" in k.lower() for k in jobs)

    def test_workflow_has_docker_job(self, workflow_yaml):
        jobs = workflow_yaml.get("jobs", {})
        assert any("docker" in k.lower() for k in jobs)

    def test_workflow_has_deploy_dev_job(self, workflow_yaml):
        jobs = workflow_yaml.get("jobs", {})
        assert any("deploy" in k.lower() and "dev" in k.lower() for k in jobs)

    def test_workflow_has_deploy_prod_job(self, workflow_yaml):
        jobs = workflow_yaml.get("jobs", {})
        assert any("prod" in k.lower() for k in jobs)

    def test_workflow_deploy_prod_has_environment(self, workflow_yaml):
        jobs = workflow_yaml.get("jobs", {})
        prod_jobs = {k: v for k, v in jobs.items() if "prod" in k.lower()}
        assert len(prod_jobs) >= 1
        for name, cfg in prod_jobs.items():
            assert cfg.get("environment") is not None, f"'{name}' missing environment key"

    def test_workflow_uses_oidc_login(self):
        content = read_file(REPO_ROOT / ".github" / "workflows" / "ci-cd.yml")
        assert "azure/login" in content

    def test_workflow_references_checkout_action(self):
        content = read_file(REPO_ROOT / ".github" / "workflows" / "ci-cd.yml")
        assert "actions/checkout" in content

    def test_workflow_references_health_check(self):
        content = read_file(REPO_ROOT / ".github" / "workflows" / "ci-cd.yml")
        assert "/health" in content


# ---------------------------------------------------------------------------
# 4. Dockerfiles (10 tests)
# ---------------------------------------------------------------------------

class TestDockerfiles:

    @pytest.fixture(scope="class")
    def dotnet_content(self):
        return read_file(REPO_ROOT / "app" / "dotnet" / "Dockerfile")

    @pytest.fixture(scope="class")
    def react_content(self):
        return read_file(REPO_ROOT / "app" / "react" / "Dockerfile")

    def test_dotnet_uses_microsoft_aspnet_base(self, dotnet_content):
        assert "mcr.microsoft.com/dotnet/aspnet" in dotnet_content

    def test_dotnet_uses_microsoft_sdk_build(self, dotnet_content):
        assert "mcr.microsoft.com/dotnet/sdk" in dotnet_content

    def test_dotnet_is_multistage(self, dotnet_content):
        from_lines = [l for l in dotnet_content.splitlines() if l.strip().upper().startswith("FROM")]
        assert len(from_lines) >= 2

    def test_dotnet_has_expose(self, dotnet_content):
        assert "EXPOSE" in dotnet_content

    def test_dotnet_has_entrypoint(self, dotnet_content):
        assert "ENTRYPOINT" in dotnet_content or "CMD" in dotnet_content

    def test_dotnet_runs_dotnet_restore(self, dotnet_content):
        assert "dotnet restore" in dotnet_content

    def test_dotnet_runs_dotnet_publish(self, dotnet_content):
        assert "dotnet publish" in dotnet_content

    def test_react_uses_node_base(self, react_content):
        assert "node:" in react_content

    def test_react_uses_nginx_final(self, react_content):
        assert "nginx" in react_content.lower()

    def test_react_is_multistage(self, react_content):
        from_lines = [l for l in react_content.splitlines() if l.strip().upper().startswith("FROM")]
        assert len(from_lines) >= 2

    def test_react_has_expose(self, react_content):
        assert "EXPOSE" in react_content

    def test_react_has_cmd_or_entrypoint(self, react_content):
        assert "CMD" in react_content or "ENTRYPOINT" in react_content

    def test_react_runs_npm_ci(self, react_content):
        assert "npm ci" in react_content or "npm install" in react_content

    def test_react_runs_npm_build(self, react_content):
        assert "npm run build" in react_content


# ---------------------------------------------------------------------------
# 5. Application source files (10 tests)
# ---------------------------------------------------------------------------

class TestApplicationFiles:

    def test_program_cs_uses_web_application_builder(self):
        content = read_file(REPO_ROOT / "app" / "dotnet" / "Program.cs")
        assert "WebApplication" in content

    def test_program_cs_has_health_endpoint(self):
        content = read_file(REPO_ROOT / "app" / "dotnet" / "Program.cs")
        assert "/health" in content

    def test_program_cs_has_swagger(self):
        content = read_file(REPO_ROOT / "app" / "dotnet" / "Program.cs")
        assert "Swagger" in content or "swagger" in content

    def test_program_cs_has_api_info_endpoint(self):
        content = read_file(REPO_ROOT / "app" / "dotnet" / "Program.cs")
        assert "/api/info" in content

    def test_program_cs_has_pipeline_status_endpoint(self):
        content = read_file(REPO_ROOT / "app" / "dotnet" / "Program.cs")
        assert "/api/pipeline-status" in content

    def test_csproj_targets_net8(self):
        content = read_file(REPO_ROOT / "app" / "dotnet" / "App.csproj")
        assert "net8.0" in content

    def test_csproj_uses_aspnet_sdk(self):
        content = read_file(REPO_ROOT / "app" / "dotnet" / "App.csproj")
        assert "Microsoft.NET.Sdk.Web" in content

    def test_csproj_has_azure_keyvault_package(self):
        content = read_file(REPO_ROOT / "app" / "dotnet" / "App.csproj")
        assert "Azure.Security.KeyVault" in content or "Azure.Identity" in content

    def test_package_json_name_is_frontend(self):
        pkg = load_json(REPO_ROOT / "app" / "react" / "package.json")
        assert pkg.get("name") == "frontend"

    def test_package_json_has_react_dependency(self):
        pkg = load_json(REPO_ROOT / "app" / "react" / "package.json")
        deps = pkg.get("dependencies", {})
        assert "react" in deps

    def test_package_json_react_version_is_18(self):
        pkg = load_json(REPO_ROOT / "app" / "react" / "package.json")
        deps = pkg.get("dependencies", {})
        react_version = deps.get("react", "")
        assert "18" in react_version

    def test_package_json_has_build_script(self):
        pkg = load_json(REPO_ROOT / "app" / "react" / "package.json")
        scripts = pkg.get("scripts", {})
        assert "build" in scripts

    def test_package_json_has_test_script(self):
        pkg = load_json(REPO_ROOT / "app" / "react" / "package.json")
        scripts = pkg.get("scripts", {})
        assert "test" in scripts

    def test_appsettings_json_is_valid(self):
        content = read_file(REPO_ROOT / "app" / "dotnet" / "appsettings.json")
        data = json.loads(content)
        assert isinstance(data, dict)

    def test_appsettings_json_has_logging(self):
        data = load_json(REPO_ROOT / "app" / "dotnet" / "appsettings.json")
        assert "Logging" in data

    def test_nginx_conf_has_health_location(self):
        content = read_file(REPO_ROOT / "app" / "react" / "nginx.conf")
        assert "/health" in content

    def test_nginx_conf_has_try_files(self):
        content = read_file(REPO_ROOT / "app" / "react" / "nginx.conf")
        assert "try_files" in content

    def test_nginx_conf_listens_on_port_80(self):
        content = read_file(REPO_ROOT / "app" / "react" / "nginx.conf")
        assert "listen 80" in content


# ---------------------------------------------------------------------------
# 6. Terraform files (10 tests)
# ---------------------------------------------------------------------------

class TestTerraform:

    @pytest.fixture(scope="class")
    def main_tf(self):
        return read_file(REPO_ROOT / "terraform" / "main.tf")

    @pytest.fixture(scope="class")
    def variables_tf(self):
        return read_file(REPO_ROOT / "terraform" / "variables.tf")

    @pytest.fixture(scope="class")
    def outputs_tf(self):
        return read_file(REPO_ROOT / "terraform" / "outputs.tf")

    def test_main_tf_has_terraform_block(self, main_tf):
        assert "terraform {" in main_tf

    def test_main_tf_has_azurerm_provider(self, main_tf):
        assert "provider \"azurerm\"" in main_tf

    def test_main_tf_has_resource_group(self, main_tf):
        assert "azurerm_resource_group" in main_tf

    def test_main_tf_has_container_registry(self, main_tf):
        assert "azurerm_container_registry" in main_tf

    def test_main_tf_has_linux_web_app(self, main_tf):
        assert "azurerm_linux_web_app" in main_tf or "azurerm_app_service" in main_tf

    def test_main_tf_has_key_vault(self, main_tf):
        assert "azurerm_key_vault" in main_tf

    def test_main_tf_has_backend_config(self, main_tf):
        assert "backend" in main_tf

    def test_variables_tf_has_environment_variable(self, variables_tf):
        assert 'variable "environment"' in variables_tf

    def test_variables_tf_has_acr_name_variable(self, variables_tf):
        assert 'variable "acr_name"' in variables_tf

    def test_variables_tf_has_app_service_name_variable(self, variables_tf):
        assert 'variable "app_service_name"' in variables_tf

    def test_variables_tf_has_key_vault_name_variable(self, variables_tf):
        assert 'variable "key_vault_name"' in variables_tf

    def test_variables_tf_location_default_is_uksouth(self, variables_tf):
        assert "uksouth" in variables_tf

    def test_outputs_tf_has_app_service_url(self, outputs_tf):
        assert "app_service_url" in outputs_tf

    def test_outputs_tf_has_acr_login_server(self, outputs_tf):
        assert "acr_login_server" in outputs_tf

    def test_outputs_tf_has_key_vault_uri(self, outputs_tf):
        assert "key_vault_uri" in outputs_tf

    def test_main_tf_has_health_check_path(self, main_tf):
        assert "health_check_path" in main_tf

    def test_main_tf_has_system_assigned_identity(self, main_tf):
        assert "SystemAssigned" in main_tf


# ---------------------------------------------------------------------------
# 7. Scripts (10 tests)
# ---------------------------------------------------------------------------

class TestScripts:

    @pytest.fixture(scope="class")
    def validator_content(self):
        return read_file(REPO_ROOT / "scripts" / "pipeline_validator.py")

    @pytest.fixture(scope="class")
    def checker_content(self):
        return read_file(REPO_ROOT / "scripts" / "dependency_checker.py")

    @pytest.fixture(scope="class")
    def config(self):
        return load_json(REPO_ROOT / "scripts" / "pipeline_config.json")

    def test_validator_has_pipeline_validator_class(self, validator_content):
        assert "class PipelineValidator" in validator_content

    def test_validator_has_validate_azure_devops_method(self, validator_content):
        assert "def validate_azure_devops_pipeline" in validator_content

    def test_validator_has_validate_github_actions_method(self, validator_content):
        assert "def validate_github_actions" in validator_content

    def test_validator_has_validate_terraform_method(self, validator_content):
        assert "def validate_terraform" in validator_content

    def test_validator_has_validate_dockerfiles_method(self, validator_content):
        assert "def validate_dockerfiles" in validator_content

    def test_validator_has_run_all_validations_method(self, validator_content):
        assert "def run_all_validations" in validator_content

    def test_checker_has_dependency_checker_class(self, checker_content):
        assert "class DependencyChecker" in checker_content

    def test_checker_has_check_nuget_method(self, checker_content):
        assert "def check_nuget_packages" in checker_content

    def test_checker_has_check_npm_method(self, checker_content):
        assert "def check_npm_packages" in checker_content

    def test_checker_has_check_docker_method(self, checker_content):
        assert "def check_docker_base_images" in checker_content

    def test_checker_has_generate_report_method(self, checker_content):
        assert "def generate_report" in checker_content

    def test_config_acr_name_is_correct(self, config):
        assert config.get("acr_name") == "opusbanburyacr"

    def test_config_app_service_name_is_correct(self, config):
        assert config.get("app_service_name") == "opus-banbury-app"

    def test_config_environments_list_has_dev_and_prod(self, config):
        envs = config.get("environments", [])
        assert "dev" in envs
        assert "prod" in envs

    def test_config_jira_project_key_is_ops(self, config):
        jira = config.get("jira", {})
        assert jira.get("project_key") == "OPS"

    def test_config_pipeline_stages_present(self, config):
        pipeline = config.get("pipeline", {})
        stages = pipeline.get("stages", [])
        assert len(stages) >= 4

    def test_validator_no_cloud_sdk_import(self, validator_content):
        # Verify no live cloud SDK imports are present
        assert "import boto3" not in validator_content
        assert "from azure.mgmt" not in validator_content

    def test_checker_no_cloud_sdk_import(self, checker_content):
        assert "import boto3" not in checker_content
        assert "from azure.mgmt" not in checker_content


# ---------------------------------------------------------------------------
# 8. Jira integration (6 tests)
# ---------------------------------------------------------------------------

class TestJiraIntegration:

    @pytest.fixture(scope="class")
    def webhook_config(self):
        return load_json(REPO_ROOT / "jira" / "webhook-config.json")

    @pytest.fixture(scope="class")
    def ticket_template_content(self):
        return read_file(REPO_ROOT / "jira" / "pipeline-ticket-template.md")

    def test_webhook_config_is_dict(self, webhook_config):
        assert isinstance(webhook_config, dict)

    def test_webhook_config_has_webhook_url(self, webhook_config):
        assert "webhook_url" in webhook_config

    def test_webhook_config_project_key_is_ops(self, webhook_config):
        assert webhook_config.get("project_key") == "OPS"

    def test_webhook_config_events_are_pipeline_events(self, webhook_config):
        events = webhook_config.get("events", [])
        assert len(events) >= 3
        assert "pipeline.started" in events
        assert "pipeline.completed" in events
        assert "pipeline.failed" in events

    def test_webhook_config_has_authentication(self, webhook_config):
        assert "authentication" in webhook_config

    def test_webhook_config_has_retry(self, webhook_config):
        assert "retry" in webhook_config

    def test_webhook_config_has_filters(self, webhook_config):
        filters = webhook_config.get("filters", {})
        assert isinstance(filters, dict)

    def test_ticket_template_has_pipeline_name_placeholder(self, ticket_template_content):
        assert "{{pipeline_name}}" in ticket_template_content

    def test_ticket_template_has_build_number_placeholder(self, ticket_template_content):
        assert "{{build_number}}" in ticket_template_content

    def test_ticket_template_has_status_placeholder(self, ticket_template_content):
        assert "{{status}}" in ticket_template_content

    def test_ticket_template_references_jira_ops_project(self, ticket_template_content):
        assert "OPS" in ticket_template_content

    def test_ticket_template_has_webhook_event_mapping(self, ticket_template_content):
        assert "pipeline.started" in ticket_template_content or "Webhook Event" in ticket_template_content


# ---------------------------------------------------------------------------
# 9. README completeness (8 tests)
# ---------------------------------------------------------------------------

class TestReadme:

    @pytest.fixture(scope="class")
    def readme_content(self):
        return read_file(REPO_ROOT / "README.md")

    def test_readme_has_overview_section(self, readme_content):
        assert "overview" in readme_content.lower()

    def test_readme_has_architecture_section(self, readme_content):
        assert "architecture" in readme_content.lower()

    def test_readme_has_components_section(self, readme_content):
        assert "component" in readme_content.lower()

    def test_readme_has_usage_or_prerequisites(self, readme_content):
        assert "prerequisites" in readme_content.lower() or "usage" in readme_content.lower()

    def test_readme_has_testing_section(self, readme_content):
        assert "testing" in readme_content.lower()

    def test_readme_has_github_url_for_repo(self, readme_content):
        assert "github.com/saikirangvariganti/opus-banbury-azure-cicd-poc" in readme_content

    def test_readme_mentions_azure_devops(self, readme_content):
        assert "azure devops" in readme_content.lower()

    def test_readme_mentions_terraform(self, readme_content):
        assert "terraform" in readme_content.lower()

    def test_readme_mentions_acr(self, readme_content):
        assert "acr" in readme_content.lower() or "container registry" in readme_content.lower()

    def test_readme_mentions_dotnet(self, readme_content):
        assert ".net" in readme_content.lower() or "dotnet" in readme_content.lower()

    def test_readme_substantial_length(self, readme_content):
        assert len(readme_content) > 500


# ---------------------------------------------------------------------------
# 10. requirements.txt (4 tests)
# ---------------------------------------------------------------------------

class TestRequirementsTxt:

    @pytest.fixture(scope="class")
    def req_content(self):
        return read_file(REPO_ROOT / "requirements.txt")

    def test_has_pytest(self, req_content):
        assert "pytest" in req_content.lower()

    def test_has_pyyaml(self, req_content):
        assert "pyyaml" in req_content.lower()

    def test_has_requests(self, req_content):
        assert "requests" in req_content.lower()

    def test_has_pytest_cov(self, req_content):
        assert "pytest-cov" in req_content.lower()


# ---------------------------------------------------------------------------
# 11. Directory structure (7 tests)
# ---------------------------------------------------------------------------

class TestDirectoryStructure:

    def test_azure_devops_dir_exists(self):
        assert (REPO_ROOT / "azure-devops").is_dir()

    def test_github_workflows_dir_exists(self):
        assert (REPO_ROOT / ".github" / "workflows").is_dir()

    def test_app_dotnet_dir_exists(self):
        assert (REPO_ROOT / "app" / "dotnet").is_dir()

    def test_app_react_dir_exists(self):
        assert (REPO_ROOT / "app" / "react").is_dir()

    def test_terraform_dir_exists(self):
        assert (REPO_ROOT / "terraform").is_dir()

    def test_scripts_dir_exists(self):
        assert (REPO_ROOT / "scripts").is_dir()

    def test_jira_dir_exists(self):
        assert (REPO_ROOT / "jira").is_dir()

    def test_tests_dir_exists(self):
        assert (REPO_ROOT / "tests").is_dir()


# ---------------------------------------------------------------------------
# 12. PipelineValidator functional tests (8 tests)
# ---------------------------------------------------------------------------

class TestPipelineValidatorFunctional:
    """Functional tests that actually instantiate PipelineValidator."""

    @pytest.fixture(scope="class")
    def validator(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "pipeline_validator",
            REPO_ROOT / "scripts" / "pipeline_validator.py"
        )
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.PipelineValidator(repo_root=REPO_ROOT)

    def test_validator_instantiates(self, validator):
        assert validator is not None

    def test_validate_azure_devops_returns_dict(self, validator):
        result = validator.validate_azure_devops_pipeline()
        assert isinstance(result, dict)

    def test_validate_azure_devops_passes(self, validator):
        result = validator.validate_azure_devops_pipeline()
        assert result.get("passed") is True, f"Errors: {result.get('errors')}"

    def test_validate_github_actions_returns_dict(self, validator):
        result = validator.validate_github_actions()
        assert isinstance(result, dict)

    def test_validate_github_actions_passes(self, validator):
        result = validator.validate_github_actions()
        assert result.get("passed") is True, f"Errors: {result.get('errors')}"

    def test_validate_terraform_returns_dict(self, validator):
        result = validator.validate_terraform()
        assert isinstance(result, dict)

    def test_validate_terraform_passes(self, validator):
        result = validator.validate_terraform()
        assert result.get("passed") is True, f"Errors: {result.get('errors')}"

    def test_validate_dockerfiles_returns_dict(self, validator):
        result = validator.validate_dockerfiles()
        assert isinstance(result, dict)

    def test_validate_dockerfiles_passes(self, validator):
        result = validator.validate_dockerfiles()
        assert result.get("passed") is True, f"Errors: {result.get('errors')}"

    def test_run_all_validations_returns_all_passed(self, validator):
        summary = validator.run_all_validations()
        assert summary.get("all_passed") is True, f"Summary: {summary}"


# ---------------------------------------------------------------------------
# 13. DependencyChecker functional tests (6 tests)
# ---------------------------------------------------------------------------

class TestDependencyCheckerFunctional:
    """Functional tests that actually instantiate DependencyChecker."""

    @pytest.fixture(scope="class")
    def checker(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "dependency_checker",
            REPO_ROOT / "scripts" / "dependency_checker.py"
        )
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.DependencyChecker(repo_root=REPO_ROOT)

    def test_checker_instantiates(self, checker):
        assert checker is not None

    def test_check_nuget_returns_dict(self, checker):
        result = checker.check_nuget_packages()
        assert isinstance(result, dict)

    def test_check_nuget_finds_packages(self, checker):
        result = checker.check_nuget_packages()
        assert result.get("count", 0) > 0

    def test_check_nuget_target_framework_is_net8(self, checker):
        result = checker.check_nuget_packages()
        assert result.get("target_framework") == "net8.0"

    def test_check_npm_returns_dict(self, checker):
        result = checker.check_npm_packages()
        assert isinstance(result, dict)

    def test_check_npm_finds_dependencies(self, checker):
        result = checker.check_npm_packages()
        assert result.get("total_dependency_count", 0) > 0

    def test_check_docker_base_images_returns_dict(self, checker):
        result = checker.check_docker_base_images()
        assert isinstance(result, dict)

    def test_check_docker_detects_multistage(self, checker):
        result = checker.check_docker_base_images()
        assert result.get("is_multi_stage") is True


# ---------------------------------------------------------------------------
# 14. Cross-component consistency tests (6 tests)
# ---------------------------------------------------------------------------

class TestCrossComponentConsistency:

    def test_acr_name_consistent_across_config_and_pipeline(self):
        config = load_json(REPO_ROOT / "scripts" / "pipeline_config.json")
        pipeline_yaml = get_pipeline_yaml()
        config_acr = config.get("acr_name", "").lower()
        pipeline_acr = pipeline_yaml.get("variables", {}).get("ACR_NAME", "").lower()
        assert config_acr == pipeline_acr, \
            f"ACR name mismatch: config={config_acr}, pipeline={pipeline_acr}"

    def test_app_service_name_consistent_across_config_and_pipeline(self):
        config = load_json(REPO_ROOT / "scripts" / "pipeline_config.json")
        pipeline_yaml = get_pipeline_yaml()
        config_name = config.get("app_service_name", "")
        pipeline_name = pipeline_yaml.get("variables", {}).get("APP_SERVICE_NAME", "")
        assert config_name == pipeline_name, \
            f"App service name mismatch: config={config_name}, pipeline={pipeline_name}"

    def test_jira_project_key_consistent(self):
        config = load_json(REPO_ROOT / "scripts" / "pipeline_config.json")
        webhook = load_json(REPO_ROOT / "jira" / "webhook-config.json")
        config_key = config.get("jira", {}).get("project_key")
        webhook_key = webhook.get("project_key")
        assert config_key == webhook_key == "OPS"

    def test_health_check_path_in_both_pipeline_and_terraform(self):
        pipeline_content = read_file(REPO_ROOT / "azure-devops" / "azure-pipelines.yml")
        terraform_content = read_file(REPO_ROOT / "terraform" / "main.tf")
        assert "/health" in pipeline_content
        assert "health_check_path" in terraform_content

    def test_acr_name_referenced_in_terraform_variables(self):
        tf_vars = read_file(REPO_ROOT / "terraform" / "variables.tf")
        assert "opusbanburyacr" in tf_vars

    def test_dotnet_version_consistent_pipeline_and_csproj(self):
        csproj = read_file(REPO_ROOT / "app" / "dotnet" / "App.csproj")
        pipeline = read_file(REPO_ROOT / "azure-devops" / "azure-pipelines.yml")
        assert "net8.0" in csproj
        assert "8.0" in pipeline
