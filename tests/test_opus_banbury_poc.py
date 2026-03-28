"""
Opus Banbury Azure CI/CD POC — Test Suite
85+ self-contained pytest tests validating all POC components.
"""

import pytest
from pathlib import Path
import json
import yaml
import re

REPO_ROOT = Path(__file__).parent.parent

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def read_file(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def load_yaml(path: Path):
    return yaml.safe_load(read_file(path))


def load_json(path: Path):
    return json.loads(read_file(path))


# ---------------------------------------------------------------------------
# 1. Azure DevOps Pipeline (10 tests)
# ---------------------------------------------------------------------------

class TestAzureDevOpsPipeline:

    @pytest.fixture(scope="class")
    def pipeline_path(self):
        return REPO_ROOT / "azure-devops" / "azure-pipelines.yml"

    @pytest.fixture(scope="class")
    def pipeline(self, pipeline_path):
        return yaml.safe_load(read_file(pipeline_path))

    def test_pipeline_file_exists(self, pipeline_path):
        assert pipeline_path.exists(), f"azure-pipelines.yml not found at {pipeline_path}"

    def test_pipeline_valid_yaml(self, pipeline_path):
        content = read_file(pipeline_path)
        parsed = yaml.safe_load(content)
        assert parsed is not None, "azure-pipelines.yml parsed to None — empty file?"

    def test_pipeline_has_stages(self, pipeline):
        stages = pipeline.get("stages", [])
        assert len(stages) > 0, "No stages defined in azure-pipelines.yml"

    def test_pipeline_has_build_stage(self, pipeline):
        stages = pipeline.get("stages", [])
        names = [s.get("stage", "") for s in stages]
        assert any("build" in n.lower() for n in names), f"No Build stage found. Stages: {names}"

    def test_pipeline_has_test_stage(self, pipeline):
        stages = pipeline.get("stages", [])
        names = [s.get("stage", "") for s in stages]
        assert any("test" in n.lower() for n in names), f"No Test stage found. Stages: {names}"

    def test_pipeline_has_docker_stage(self, pipeline):
        stages = pipeline.get("stages", [])
        names = [s.get("stage", "") for s in stages]
        assert any("docker" in n.lower() for n in names), f"No Docker stage found. Stages: {names}"

    def test_pipeline_has_deploy_dev_stage(self, pipeline):
        stages = pipeline.get("stages", [])
        names = [s.get("stage", "") for s in stages]
        assert any("dev" in n.lower() or "deploy" in n.lower() for n in names), \
            f"No Deploy-Dev stage found. Stages: {names}"

    def test_pipeline_has_deploy_prod_stage(self, pipeline):
        stages = pipeline.get("stages", [])
        names = [s.get("stage", "") for s in stages]
        assert any("prod" in n.lower() for n in names), f"No Deploy-Prod stage found. Stages: {names}"

    def test_pipeline_has_variables_section(self, pipeline):
        assert "variables" in pipeline, "No variables section in azure-pipelines.yml"

    def test_pipeline_has_trigger_or_pr_key(self, pipeline):
        has_trigger = "trigger" in pipeline or "pr" in pipeline
        assert has_trigger, "Pipeline has neither 'trigger' nor 'pr' key defined"


# ---------------------------------------------------------------------------
# 2. GitHub Actions (10 tests)
# ---------------------------------------------------------------------------

class TestGitHubActions:

    @pytest.fixture(scope="class")
    def workflow_path(self):
        return REPO_ROOT / ".github" / "workflows" / "ci-cd.yml"

    @pytest.fixture(scope="class")
    def workflow(self, workflow_path):
        return yaml.safe_load(read_file(workflow_path))

    def test_workflow_file_exists(self, workflow_path):
        assert workflow_path.exists(), f"ci-cd.yml not found at {workflow_path}"

    def test_workflow_valid_yaml(self, workflow_path):
        content = read_file(workflow_path)
        parsed = yaml.safe_load(content)
        assert parsed is not None, "ci-cd.yml parsed to None — empty file?"

    def test_workflow_has_on_trigger(self, workflow):
        # PyYAML parses 'on' as True (boolean) in some versions
        on_trigger = workflow.get("on", workflow.get(True, None))
        assert on_trigger is not None, "No 'on' trigger key found in ci-cd.yml"

    def test_workflow_has_jobs(self, workflow):
        jobs = workflow.get("jobs", {})
        assert len(jobs) > 0, "No jobs defined in ci-cd.yml"

    def test_workflow_has_build_job(self, workflow):
        jobs = workflow.get("jobs", {})
        names = list(jobs.keys())
        assert any("build" in n.lower() for n in names), f"No 'build' job found. Jobs: {names}"

    def test_workflow_has_docker_job(self, workflow):
        jobs = workflow.get("jobs", {})
        names = list(jobs.keys())
        assert any("docker" in n.lower() for n in names), f"No 'docker' job found. Jobs: {names}"

    def test_workflow_has_deploy_dev_job(self, workflow):
        jobs = workflow.get("jobs", {})
        names = list(jobs.keys())
        assert any("dev" in n.lower() and "deploy" in n.lower() for n in names), \
            f"No 'deploy-dev' job found. Jobs: {names}"

    def test_workflow_has_deploy_prod_job(self, workflow):
        jobs = workflow.get("jobs", {})
        names = list(jobs.keys())
        assert any("prod" in n.lower() for n in names), f"No prod deploy job found. Jobs: {names}"

    def test_workflow_deploy_prod_has_environment(self, workflow):
        jobs = workflow.get("jobs", {})
        prod_jobs = {k: v for k, v in jobs.items() if "prod" in k.lower()}
        assert len(prod_jobs) > 0, "No production job found"
        for name, job_config in prod_jobs.items():
            env = job_config.get("environment", None)
            assert env is not None, f"Production job '{name}' has no 'environment' key (approval gate missing)"

    def test_workflow_has_checkout_step_reference(self, workflow):
        content = read_file(REPO_ROOT / ".github" / "workflows" / "ci-cd.yml")
        assert "actions/checkout" in content, "No actions/checkout step found in ci-cd.yml"


# ---------------------------------------------------------------------------
# 3. Dockerfiles (8 tests)
# ---------------------------------------------------------------------------

class TestDockerfiles:

    @pytest.fixture(scope="class")
    def dotnet_dockerfile_path(self):
        return REPO_ROOT / "app" / "dotnet" / "Dockerfile"

    @pytest.fixture(scope="class")
    def react_dockerfile_path(self):
        return REPO_ROOT / "app" / "react" / "Dockerfile"

    @pytest.fixture(scope="class")
    def dotnet_content(self, dotnet_dockerfile_path):
        return read_file(dotnet_dockerfile_path)

    @pytest.fixture(scope="class")
    def react_content(self, react_dockerfile_path):
        return read_file(react_dockerfile_path)

    def test_dotnet_dockerfile_exists(self, dotnet_dockerfile_path):
        assert dotnet_dockerfile_path.exists(), "app/dotnet/Dockerfile not found"

    def test_react_dockerfile_exists(self, react_dockerfile_path):
        assert react_dockerfile_path.exists(), "app/react/Dockerfile not found"

    def test_dotnet_dockerfile_has_microsoft_base_image(self, dotnet_content):
        assert "mcr.microsoft.com/dotnet" in dotnet_content, \
            "dotnet Dockerfile must use mcr.microsoft.com/dotnet base image"

    def test_dotnet_dockerfile_is_multistage(self, dotnet_content):
        from_lines = [l for l in dotnet_content.splitlines() if l.strip().upper().startswith("FROM")]
        assert len(from_lines) >= 2, \
            f"dotnet Dockerfile should have at least 2 FROM instructions (multi-stage). Found: {len(from_lines)}"

    def test_dotnet_dockerfile_has_expose(self, dotnet_content):
        assert "EXPOSE" in dotnet_content, "dotnet Dockerfile missing EXPOSE instruction"

    def test_react_dockerfile_has_node_base(self, react_content):
        assert "node:" in react_content or "node " in react_content.lower(), \
            "react Dockerfile must use a node base image"

    def test_react_dockerfile_has_nginx(self, react_content):
        assert "nginx" in react_content.lower(), \
            "react Dockerfile should serve via nginx in the final stage"

    def test_both_dockerfiles_have_cmd_or_entrypoint(self, dotnet_content, react_content):
        assert "CMD" in dotnet_content or "ENTRYPOINT" in dotnet_content, \
            "dotnet Dockerfile missing CMD or ENTRYPOINT"
        assert "CMD" in react_content or "ENTRYPOINT" in react_content, \
            "react Dockerfile missing CMD or ENTRYPOINT"


# ---------------------------------------------------------------------------
# 4. Application files (6 tests)
# ---------------------------------------------------------------------------

class TestAppFiles:

    def test_program_cs_exists(self):
        path = REPO_ROOT / "app" / "dotnet" / "Program.cs"
        assert path.exists(), "app/dotnet/Program.cs not found"

    def test_app_csproj_exists(self):
        path = REPO_ROOT / "app" / "dotnet" / "App.csproj"
        assert path.exists(), "app/dotnet/App.csproj not found"

    def test_package_json_exists(self):
        path = REPO_ROOT / "app" / "react" / "package.json"
        assert path.exists(), "app/react/package.json not found"

    def test_program_cs_has_endpoints_or_routing(self):
        path = REPO_ROOT / "app" / "dotnet" / "Program.cs"
        content = read_file(path)
        has_routing = "UseRouting" in content or "MapGet" in content or "MapPost" in content or "app.Map" in content
        assert has_routing, "Program.cs should define endpoints or call UseRouting"

    def test_app_csproj_has_target_framework(self):
        path = REPO_ROOT / "app" / "dotnet" / "App.csproj"
        content = read_file(path)
        assert "TargetFramework" in content, "App.csproj missing TargetFramework element"

    def test_package_json_is_valid_json(self):
        path = REPO_ROOT / "app" / "react" / "package.json"
        content = read_file(path)
        pkg = json.loads(content)
        assert isinstance(pkg, dict), "package.json must be a JSON object"


# ---------------------------------------------------------------------------
# 5. Terraform (8 tests)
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

    def test_main_tf_exists(self):
        assert (REPO_ROOT / "terraform" / "main.tf").exists(), "terraform/main.tf not found"

    def test_variables_tf_exists(self):
        assert (REPO_ROOT / "terraform" / "variables.tf").exists(), "terraform/variables.tf not found"

    def test_outputs_tf_exists(self):
        assert (REPO_ROOT / "terraform" / "outputs.tf").exists(), "terraform/outputs.tf not found"

    def test_main_tf_has_terraform_block(self, main_tf):
        assert "terraform {" in main_tf or "terraform{" in main_tf, \
            "terraform/main.tf missing terraform{} block"

    def test_main_tf_has_app_service(self, main_tf):
        has_app_service = "azurerm_app_service" in main_tf or "azurerm_linux_web_app" in main_tf
        assert has_app_service, "terraform/main.tf missing azurerm_app_service or azurerm_linux_web_app resource"

    def test_main_tf_has_container_registry(self, main_tf):
        assert "azurerm_container_registry" in main_tf, \
            "terraform/main.tf missing azurerm_container_registry resource"

    def test_variables_tf_has_environment(self, variables_tf):
        assert 'variable "environment"' in variables_tf, \
            'terraform/variables.tf missing variable "environment"'

    def test_outputs_tf_has_app_service_url(self, outputs_tf):
        assert "app_service" in outputs_tf, \
            "terraform/outputs.tf missing app_service output"


# ---------------------------------------------------------------------------
# 6. Scripts (14 tests)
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

    def test_pipeline_validator_exists(self):
        assert (REPO_ROOT / "scripts" / "pipeline_validator.py").exists()

    def test_dependency_checker_exists(self):
        assert (REPO_ROOT / "scripts" / "dependency_checker.py").exists()

    def test_pipeline_config_json_exists(self):
        assert (REPO_ROOT / "scripts" / "pipeline_config.json").exists()

    def test_pipeline_validator_has_class(self, validator_content):
        assert "class PipelineValidator" in validator_content, \
            "pipeline_validator.py missing class PipelineValidator"

    def test_pipeline_validator_has_validate_azure_devops(self, validator_content):
        assert "def validate_azure_devops_pipeline" in validator_content, \
            "PipelineValidator missing validate_azure_devops_pipeline method"

    def test_pipeline_validator_has_validate_github_actions(self, validator_content):
        assert "def validate_github_actions" in validator_content, \
            "PipelineValidator missing validate_github_actions method"

    def test_pipeline_validator_has_run_all_validations(self, validator_content):
        assert "def run_all_validations" in validator_content, \
            "PipelineValidator missing run_all_validations method"

    def test_dependency_checker_has_class(self, checker_content):
        assert "class DependencyChecker" in checker_content, \
            "dependency_checker.py missing class DependencyChecker"

    def test_dependency_checker_has_check_nuget(self, checker_content):
        assert "def check_nuget_packages" in checker_content, \
            "DependencyChecker missing check_nuget_packages method"

    def test_dependency_checker_has_generate_report(self, checker_content):
        assert "def generate_report" in checker_content, \
            "DependencyChecker missing generate_report method"

    def test_pipeline_config_is_valid_json(self, config):
        assert isinstance(config, dict), "pipeline_config.json must be a JSON object"

    def test_pipeline_config_has_acr_name(self, config):
        assert "acr_name" in config, "pipeline_config.json missing 'acr_name'"

    def test_pipeline_config_has_app_service_name(self, config):
        assert "app_service_name" in config, "pipeline_config.json missing 'app_service_name'"

    def test_pipeline_config_has_environments(self, config):
        assert "environments" in config, "pipeline_config.json missing 'environments'"

    def test_scripts_dir_has_expected_files(self):
        scripts_dir = REPO_ROOT / "scripts"
        all_files = list(scripts_dir.iterdir())
        py_files = [f for f in all_files if f.suffix == ".py"]
        json_files = [f for f in all_files if f.suffix == ".json"]
        assert len(py_files) >= 2, f"Expected at least 2 .py files in scripts/, found: {len(py_files)}"
        assert len(json_files) >= 1, f"Expected at least 1 .json file in scripts/, found: {len(json_files)}"


# ---------------------------------------------------------------------------
# 7. Jira integration (5 tests)
# ---------------------------------------------------------------------------

class TestJiraIntegration:

    @pytest.fixture(scope="class")
    def webhook_config(self):
        return load_json(REPO_ROOT / "jira" / "webhook-config.json")

    def test_webhook_config_exists(self):
        assert (REPO_ROOT / "jira" / "webhook-config.json").exists(), \
            "jira/webhook-config.json not found"

    def test_pipeline_ticket_template_exists(self):
        assert (REPO_ROOT / "jira" / "pipeline-ticket-template.md").exists(), \
            "jira/pipeline-ticket-template.md not found"

    def test_webhook_config_is_valid_json(self, webhook_config):
        assert isinstance(webhook_config, dict), "webhook-config.json must be a JSON object"

    def test_webhook_config_has_webhook_url(self, webhook_config):
        assert "webhook_url" in webhook_config, "webhook-config.json missing 'webhook_url'"

    def test_webhook_config_has_project_key(self, webhook_config):
        assert "project_key" in webhook_config, "webhook-config.json missing 'project_key'"


# ---------------------------------------------------------------------------
# 8. README (6 tests)
# ---------------------------------------------------------------------------

class TestReadme:

    @pytest.fixture(scope="class")
    def readme_path(self):
        return REPO_ROOT / "README.md"

    @pytest.fixture(scope="class")
    def readme_content(self, readme_path):
        return read_file(readme_path)

    def test_readme_exists(self, readme_path):
        assert readme_path.exists(), "README.md not found at repo root"

    def test_readme_has_overview(self, readme_content):
        assert "overview" in readme_content.lower() or "Overview" in readme_content, \
            "README.md missing Overview section"

    def test_readme_has_architecture(self, readme_content):
        assert "architecture" in readme_content.lower() or "Architecture" in readme_content, \
            "README.md missing Architecture section"

    def test_readme_has_cicd_or_usage_section(self, readme_content):
        has_cicd = "ci/cd" in readme_content.lower() or "usage" in readme_content.lower() or "pipeline" in readme_content.lower()
        assert has_cicd, "README.md missing CI/CD or Usage section"

    def test_readme_has_testing_section(self, readme_content):
        assert "testing" in readme_content.lower() or "test" in readme_content.lower(), \
            "README.md missing Testing section"

    def test_readme_has_github_url(self, readme_content):
        assert "github.com/saikirangvariganti/opus-banbury-azure-cicd-poc" in readme_content, \
            "README.md missing GitHub URL for this repository"

    def test_readme_substantial_content(self, readme_content):
        assert len(readme_content) > 200, \
            f"README.md is too short ({len(readme_content)} chars), expected > 200"


# ---------------------------------------------------------------------------
# 9. requirements.txt (4 tests)
# ---------------------------------------------------------------------------

class TestRequirements:

    @pytest.fixture(scope="class")
    def req_content(self):
        return read_file(REPO_ROOT / "requirements.txt")

    def test_requirements_exists(self):
        assert (REPO_ROOT / "requirements.txt").exists(), "requirements.txt not found"

    def test_requirements_has_pytest(self, req_content):
        assert "pytest" in req_content.lower(), "requirements.txt missing pytest"

    def test_requirements_has_pyyaml(self, req_content):
        assert "pyyaml" in req_content.lower(), "requirements.txt missing pyyaml"

    def test_requirements_has_requests(self, req_content):
        assert "requests" in req_content.lower(), "requirements.txt missing requests"


# ---------------------------------------------------------------------------
# 10. Integration tests (14+ tests)
# ---------------------------------------------------------------------------

class TestIntegration:

    def test_azure_devops_dir_exists(self):
        assert (REPO_ROOT / "azure-devops").is_dir(), "azure-devops/ directory not found"

    def test_github_workflows_dir_exists(self):
        assert (REPO_ROOT / ".github" / "workflows").is_dir(), ".github/workflows/ directory not found"

    def test_app_dotnet_dir_exists(self):
        assert (REPO_ROOT / "app" / "dotnet").is_dir(), "app/dotnet/ directory not found"

    def test_app_react_dir_exists(self):
        assert (REPO_ROOT / "app" / "react").is_dir(), "app/react/ directory not found"

    def test_terraform_dir_exists(self):
        assert (REPO_ROOT / "terraform").is_dir(), "terraform/ directory not found"

    def test_scripts_dir_exists(self):
        assert (REPO_ROOT / "scripts").is_dir(), "scripts/ directory not found"

    def test_jira_dir_exists(self):
        assert (REPO_ROOT / "jira").is_dir(), "jira/ directory not found"

    def test_azure_devops_pipeline_has_at_least_four_stages(self):
        pipeline = load_yaml(REPO_ROOT / "azure-devops" / "azure-pipelines.yml")
        stages = pipeline.get("stages", [])
        assert len(stages) >= 4, f"Expected >= 4 stages, found {len(stages)}: {[s.get('stage') for s in stages]}"

    def test_github_actions_has_at_least_four_jobs(self):
        workflow = load_yaml(REPO_ROOT / ".github" / "workflows" / "ci-cd.yml")
        jobs = workflow.get("jobs", {})
        assert len(jobs) >= 4, f"Expected >= 4 jobs, found {len(jobs)}: {list(jobs.keys())}"

    def test_terraform_dir_has_three_root_files(self):
        tf_dir = REPO_ROOT / "terraform"
        tf_files = [f for f in tf_dir.iterdir() if f.suffix == ".tf"]
        assert len(tf_files) >= 3, f"Expected >= 3 .tf files, found {len(tf_files)}"

    def test_scripts_has_two_py_files_and_one_json(self):
        scripts_dir = REPO_ROOT / "scripts"
        py_files = [f for f in scripts_dir.iterdir() if f.suffix == ".py"]
        json_files = [f for f in scripts_dir.iterdir() if f.suffix == ".json"]
        assert len(py_files) >= 2, f"Expected >= 2 .py files in scripts/, found {len(py_files)}"
        assert len(json_files) >= 1, f"Expected >= 1 .json file in scripts/, found {len(json_files)}"

    def test_pipeline_config_environments_is_list(self):
        config = load_json(REPO_ROOT / "scripts" / "pipeline_config.json")
        envs = config.get("environments")
        assert isinstance(envs, list), f"'environments' in pipeline_config.json must be a list, got: {type(envs)}"

    def test_pipeline_config_environments_has_three_items(self):
        config = load_json(REPO_ROOT / "scripts" / "pipeline_config.json")
        envs = config.get("environments", [])
        assert len(envs) >= 3, f"Expected >= 3 environments, found {len(envs)}: {envs}"

    def test_jira_dir_has_two_files(self):
        jira_dir = REPO_ROOT / "jira"
        jira_files = list(jira_dir.iterdir())
        assert len(jira_files) >= 2, f"Expected >= 2 files in jira/, found {len(jira_files)}"

    def test_total_file_count_exceeds_twenty(self):
        all_files = [f for f in REPO_ROOT.rglob("*") if f.is_file()]
        assert len(all_files) > 20, f"Expected > 20 files in repo, found {len(all_files)}"

    def test_pipeline_variables_include_acr_name(self):
        pipeline = load_yaml(REPO_ROOT / "azure-devops" / "azure-pipelines.yml")
        variables = pipeline.get("variables", {})
        assert "ACR_NAME" in variables, f"ACR_NAME not found in pipeline variables. Keys: {list(variables.keys())}"

    def test_pipeline_variables_include_dotnet_version(self):
        pipeline = load_yaml(REPO_ROOT / "azure-devops" / "azure-pipelines.yml")
        variables = pipeline.get("variables", {})
        assert "DOTNET_VERSION" in variables, \
            f"DOTNET_VERSION not found in pipeline variables. Keys: {list(variables.keys())}"

    def test_github_actions_has_env_block(self):
        workflow = load_yaml(REPO_ROOT / ".github" / "workflows" / "ci-cd.yml")
        assert "env" in workflow, "GitHub Actions workflow missing top-level 'env' block"

    def test_dotnet_csproj_uses_sdk_web(self):
        content = read_file(REPO_ROOT / "app" / "dotnet" / "App.csproj")
        assert "Microsoft.NET.Sdk.Web" in content, \
            "App.csproj must use SDK=Microsoft.NET.Sdk.Web"

    def test_terraform_outputs_has_acr_login_server(self):
        content = read_file(REPO_ROOT / "terraform" / "outputs.tf")
        assert "acr_login_server" in content, "terraform/outputs.tf missing 'acr_login_server' output"

    def test_terraform_outputs_has_key_vault_uri(self):
        content = read_file(REPO_ROOT / "terraform" / "outputs.tf")
        assert "key_vault_uri" in content, "terraform/outputs.tf missing 'key_vault_uri' output"

    def test_jira_webhook_config_has_events(self):
        config = load_json(REPO_ROOT / "jira" / "webhook-config.json")
        events = config.get("events", [])
        assert isinstance(events, list) and len(events) > 0, \
            "jira/webhook-config.json 'events' must be a non-empty list"

    def test_readme_mentions_terraform(self):
        content = read_file(REPO_ROOT / "README.md")
        assert "terraform" in content.lower(), "README.md does not mention Terraform"

    def test_readme_mentions_acr(self):
        content = read_file(REPO_ROOT / "README.md")
        assert "acr" in content.lower() or "container registry" in content.lower(), \
            "README.md does not mention Azure Container Registry"

    def test_dependency_checker_has_check_npm_method(self):
        content = read_file(REPO_ROOT / "scripts" / "dependency_checker.py")
        assert "def check_npm_packages" in content, \
            "DependencyChecker missing check_npm_packages method"

    def test_dependency_checker_has_check_docker_method(self):
        content = read_file(REPO_ROOT / "scripts" / "dependency_checker.py")
        assert "def check_docker_base_images" in content, \
            "DependencyChecker missing check_docker_base_images method"

    def test_pipeline_validator_has_validate_terraform_method(self):
        content = read_file(REPO_ROOT / "scripts" / "pipeline_validator.py")
        assert "def validate_terraform" in content, \
            "PipelineValidator missing validate_terraform method"

    def test_pipeline_validator_has_validate_dockerfiles_method(self):
        content = read_file(REPO_ROOT / "scripts" / "pipeline_validator.py")
        assert "def validate_dockerfiles" in content, \
            "PipelineValidator missing validate_dockerfiles method"
