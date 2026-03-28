"""
Pipeline Validator for Opus Banbury Azure CI/CD POC
Validates Azure DevOps pipelines, GitHub Actions workflows, Terraform, and Dockerfiles.
All operations are read-only (no side effects).
"""

import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Any

try:
    import yaml
    YAML_AVAILABLE = True
except ImportError:
    YAML_AVAILABLE = False


class PipelineValidator:
    """Validates CI/CD pipeline configurations for the Opus Banbury POC."""

    def __init__(self, repo_root: Optional[Path] = None):
        self.repo_root = repo_root or Path(__file__).parent.parent
        self.results: Dict[str, Any] = {}

    def validate_azure_devops_pipeline(self) -> Dict[str, Any]:
        """
        Validate the Azure DevOps pipeline YAML file.
        Checks: existence, valid YAML, required stages, variables, triggers.
        Returns a dict with 'passed', 'errors', and 'warnings'.
        """
        result = {"passed": False, "errors": [], "warnings": [], "details": {}}
        pipeline_path = self.repo_root / "azure-devops" / "azure-pipelines.yml"

        if not pipeline_path.exists():
            result["errors"].append(f"Pipeline file not found: {pipeline_path}")
            self.results["azure_devops"] = result
            return result

        content = pipeline_path.read_text(encoding="utf-8")

        if not YAML_AVAILABLE:
            result["warnings"].append("PyYAML not installed — skipping YAML parse validation")
            result["passed"] = True
            self.results["azure_devops"] = result
            return result

        try:
            pipeline = yaml.safe_load(content)
        except yaml.YAMLError as e:
            result["errors"].append(f"Invalid YAML: {e}")
            self.results["azure_devops"] = result
            return result

        if pipeline is None:
            result["errors"].append("Pipeline YAML is empty")
            self.results["azure_devops"] = result
            return result

        # Check trigger or pr key
        has_trigger = "trigger" in pipeline or "pr" in pipeline
        if not has_trigger:
            result["warnings"].append("No trigger or pr key found — pipeline may never run")

        # Check variables
        if "variables" not in pipeline:
            result["warnings"].append("No variables section found")
        else:
            variables = pipeline.get("variables", {})
            required_vars = ["ACR_NAME", "APP_SERVICE_NAME", "IMAGE_TAG", "DOTNET_VERSION"]
            for var in required_vars:
                if var not in variables:
                    result["warnings"].append(f"Expected variable '{var}' not found")

        # Check stages
        stages = pipeline.get("stages", [])
        if not stages:
            result["errors"].append("No stages defined in pipeline")
            self.results["azure_devops"] = result
            return result

        stage_names = [s.get("stage", "") for s in stages]
        result["details"]["stage_count"] = len(stages)
        result["details"]["stage_names"] = stage_names

        required_stages = ["Build", "Test", "Docker"]
        for req in required_stages:
            if not any(req.lower() in name.lower() for name in stage_names):
                result["errors"].append(f"Required stage '{req}' not found. Found: {stage_names}")

        # Check deploy stages
        deploy_stages = [n for n in stage_names if "deploy" in n.lower() or "prod" in n.lower()]
        if len(deploy_stages) < 2:
            result["warnings"].append(f"Expected at least 2 deploy stages (dev + prod), found: {deploy_stages}")

        result["passed"] = len(result["errors"]) == 0
        self.results["azure_devops"] = result
        return result

    def validate_github_actions(self) -> Dict[str, Any]:
        """
        Validate the GitHub Actions workflow YAML file.
        Checks: existence, valid YAML, on trigger, jobs, environment for prod.
        Returns a dict with 'passed', 'errors', and 'warnings'.
        """
        result = {"passed": False, "errors": [], "warnings": [], "details": {}}
        workflow_path = self.repo_root / ".github" / "workflows" / "ci-cd.yml"

        if not workflow_path.exists():
            result["errors"].append(f"Workflow file not found: {workflow_path}")
            self.results["github_actions"] = result
            return result

        content = workflow_path.read_text(encoding="utf-8")

        if not YAML_AVAILABLE:
            result["warnings"].append("PyYAML not installed — skipping YAML parse validation")
            result["passed"] = True
            self.results["github_actions"] = result
            return result

        try:
            workflow = yaml.safe_load(content)
        except yaml.YAMLError as e:
            result["errors"].append(f"Invalid YAML: {e}")
            self.results["github_actions"] = result
            return result

        if workflow is None:
            result["errors"].append("Workflow YAML is empty")
            self.results["github_actions"] = result
            return result

        # Check 'on' trigger (PyYAML parses 'on' as True)
        on_trigger = workflow.get("on", workflow.get(True, None))
        if on_trigger is None:
            result["errors"].append("No 'on' trigger defined in workflow")

        # Check jobs
        jobs = workflow.get("jobs", {})
        if not jobs:
            result["errors"].append("No jobs defined in workflow")
            self.results["github_actions"] = result
            return result

        job_names = list(jobs.keys())
        result["details"]["job_count"] = len(jobs)
        result["details"]["job_names"] = job_names

        required_jobs = ["build", "docker"]
        for req in required_jobs:
            if not any(req.lower() in name.lower() for name in job_names):
                result["errors"].append(f"Required job '{req}' not found. Found: {job_names}")

        # Check deploy jobs
        deploy_jobs = [n for n in job_names if "deploy" in n.lower()]
        if len(deploy_jobs) < 2:
            result["warnings"].append(f"Expected at least 2 deploy jobs (dev + prod), found: {deploy_jobs}")

        # Check production environment
        for job_name, job_config in jobs.items():
            if "prod" in job_name.lower():
                env = job_config.get("environment", None)
                if env is None:
                    result["warnings"].append(f"Production job '{job_name}' has no environment defined (approval gates may be missing)")

        result["passed"] = len(result["errors"]) == 0
        self.results["github_actions"] = result
        return result

    def validate_terraform(self) -> Dict[str, Any]:
        """
        Validate Terraform configuration files.
        Checks: existence of main.tf, variables.tf, outputs.tf; required resources.
        Returns a dict with 'passed', 'errors', and 'warnings'.
        """
        result = {"passed": False, "errors": [], "warnings": [], "details": {}}
        tf_dir = self.repo_root / "terraform"

        required_files = ["main.tf", "variables.tf", "outputs.tf"]
        for fname in required_files:
            fpath = tf_dir / fname
            if not fpath.exists():
                result["errors"].append(f"Missing Terraform file: {fpath}")

        if result["errors"]:
            self.results["terraform"] = result
            return result

        main_content = (tf_dir / "main.tf").read_text(encoding="utf-8")
        variables_content = (tf_dir / "variables.tf").read_text(encoding="utf-8")
        outputs_content = (tf_dir / "outputs.tf").read_text(encoding="utf-8")

        # Check terraform block
        if "terraform {" not in main_content:
            result["errors"].append("No terraform{} block found in main.tf")

        # Check required resources
        required_resources = [
            ("azurerm_container_registry", "Azure Container Registry"),
            ("azurerm_key_vault", "Azure Key Vault"),
        ]
        for resource_type, friendly_name in required_resources:
            if resource_type not in main_content:
                result["errors"].append(f"Resource '{resource_type}' ({friendly_name}) not found in main.tf")

        # Check app service (either old or new resource name)
        if "azurerm_app_service" not in main_content and "azurerm_linux_web_app" not in main_content:
            result["errors"].append("No app service resource found in main.tf")

        # Check variables
        required_variables = ["environment", "location", "app_service_name", "acr_name"]
        for var in required_variables:
            if f'variable "{var}"' not in variables_content:
                result["warnings"].append(f"Expected variable '{var}' not found in variables.tf")

        # Check outputs
        required_outputs = ["app_service_url", "acr_login_server", "key_vault_uri"]
        for out in required_outputs:
            if out not in outputs_content:
                result["warnings"].append(f"Expected output '{out}' not found in outputs.tf")

        result["passed"] = len(result["errors"]) == 0
        self.results["terraform"] = result
        return result

    def validate_dockerfiles(self) -> Dict[str, Any]:
        """
        Validate Dockerfiles for .NET API and React frontend.
        Checks: existence, multi-stage builds, base images, EXPOSE, CMD/ENTRYPOINT.
        Returns a dict with 'passed', 'errors', and 'warnings'.
        """
        result = {"passed": False, "errors": [], "warnings": [], "details": {}}

        dockerfiles = {
            "dotnet": self.repo_root / "app" / "dotnet" / "Dockerfile",
            "react": self.repo_root / "app" / "react" / "Dockerfile",
        }

        for name, path in dockerfiles.items():
            if not path.exists():
                result["errors"].append(f"Dockerfile not found for {name}: {path}")
                continue

            content = path.read_text(encoding="utf-8")
            from_lines = [line for line in content.splitlines() if line.strip().upper().startswith("FROM")]
            result["details"][f"{name}_from_count"] = len(from_lines)

            if len(from_lines) < 2:
                result["warnings"].append(f"{name} Dockerfile is not multi-stage (only {len(from_lines)} FROM instruction(s))")

            if name == "dotnet":
                if "mcr.microsoft.com/dotnet" not in content:
                    result["errors"].append("dotnet Dockerfile missing Microsoft .NET base image")
                if "EXPOSE" not in content:
                    result["warnings"].append("dotnet Dockerfile missing EXPOSE instruction")

            if name == "react":
                if "node:" not in content and "node " not in content:
                    result["errors"].append("react Dockerfile missing node base image")
                if "nginx" not in content.lower():
                    result["warnings"].append("react Dockerfile missing nginx serving layer")

            has_entrypoint = "ENTRYPOINT" in content or "CMD" in content
            if not has_entrypoint:
                result["errors"].append(f"{name} Dockerfile missing CMD or ENTRYPOINT")

        result["passed"] = len(result["errors"]) == 0
        self.results["dockerfiles"] = result
        return result

    def run_all_validations(self) -> Dict[str, Any]:
        """
        Run all validators and return a consolidated summary report.
        Returns a dict with per-validator results and an overall 'all_passed' flag.
        """
        print("Running Opus Banbury Pipeline Validator...")
        print("=" * 60)

        validators = [
            ("Azure DevOps Pipeline", self.validate_azure_devops_pipeline),
            ("GitHub Actions", self.validate_github_actions),
            ("Terraform", self.validate_terraform),
            ("Dockerfiles", self.validate_dockerfiles),
        ]

        summary = {
            "all_passed": True,
            "total_validators": len(validators),
            "passed_count": 0,
            "failed_count": 0,
            "results": {},
        }

        for name, validator_fn in validators:
            print(f"\nValidating: {name}")
            result = validator_fn()
            summary["results"][name] = result

            status = "PASSED" if result["passed"] else "FAILED"
            print(f"  Status: {status}")

            if result["errors"]:
                print(f"  Errors ({len(result['errors'])}):")
                for err in result["errors"]:
                    print(f"    - {err}")

            if result["warnings"]:
                print(f"  Warnings ({len(result['warnings'])}):")
                for warn in result["warnings"]:
                    print(f"    - {warn}")

            if result["passed"]:
                summary["passed_count"] += 1
            else:
                summary["failed_count"] += 1
                summary["all_passed"] = False

        print("\n" + "=" * 60)
        print(f"Summary: {summary['passed_count']}/{summary['total_validators']} validators passed")
        print(f"Overall: {'ALL PASSED' if summary['all_passed'] else 'SOME FAILED'}")

        return summary


if __name__ == "__main__":
    validator = PipelineValidator()
    report = validator.run_all_validations()
    print("\nFull report:")
    print(json.dumps(report, indent=2, default=str))
