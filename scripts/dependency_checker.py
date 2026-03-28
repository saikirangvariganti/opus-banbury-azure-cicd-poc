"""
Dependency Checker for Opus Banbury Azure CI/CD POC
Checks NuGet packages, npm packages, and Docker base image versions.
All operations are read-only (no network calls, no side effects).
"""

import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime

try:
    import xml.etree.ElementTree as ET
    XML_AVAILABLE = True
except ImportError:
    XML_AVAILABLE = False


class DependencyChecker:
    """Checks dependency configurations for the Opus Banbury POC."""

    def __init__(self, repo_root: Optional[Path] = None):
        self.repo_root = repo_root or Path(__file__).parent.parent
        self.report_data: Dict[str, Any] = {
            "generated_at": datetime.utcnow().isoformat(),
            "project": "opus-banbury-azure-cicd-poc",
            "checks": {},
        }

    def check_nuget_packages(self, csproj_path: Optional[Path] = None) -> Dict[str, Any]:
        """
        Parse a .csproj file and return all NuGet package references with versions.
        Read-only: does not install or modify packages.

        Args:
            csproj_path: Path to the .csproj file. Defaults to app/dotnet/App.csproj.

        Returns:
            Dict with 'packages' list, 'target_framework', 'errors', and 'count'.
        """
        result = {
            "packages": [],
            "target_framework": None,
            "sdk": None,
            "errors": [],
            "count": 0,
            "source_file": None,
        }

        if csproj_path is None:
            csproj_path = self.repo_root / "app" / "dotnet" / "App.csproj"

        result["source_file"] = str(csproj_path)

        if not csproj_path.exists():
            result["errors"].append(f"File not found: {csproj_path}")
            self.report_data["checks"]["nuget"] = result
            return result

        content = csproj_path.read_text(encoding="utf-8")

        if not XML_AVAILABLE:
            result["errors"].append("xml.etree.ElementTree not available")
            self.report_data["checks"]["nuget"] = result
            return result

        try:
            root = ET.fromstring(content)
        except ET.ParseError as e:
            result["errors"].append(f"XML parse error: {e}")
            self.report_data["checks"]["nuget"] = result
            return result

        # Extract SDK from Project element
        sdk = root.get("Sdk")
        result["sdk"] = sdk

        # Extract TargetFramework
        for prop_group in root.findall(".//PropertyGroup"):
            tf = prop_group.find("TargetFramework")
            if tf is not None and tf.text:
                result["target_framework"] = tf.text

        # Extract PackageReference elements
        packages = []
        for pkg_ref in root.findall(".//PackageReference"):
            pkg_name = pkg_ref.get("Include", "")
            pkg_version = pkg_ref.get("Version", "")
            if pkg_name:
                packages.append({
                    "name": pkg_name,
                    "version": pkg_version,
                    "is_azure": pkg_name.startswith("Azure.") or "Azure" in pkg_name,
                    "is_aspnet": "AspNetCore" in pkg_name or "Microsoft.AspNetCore" in pkg_name,
                })

        result["packages"] = packages
        result["count"] = len(packages)
        self.report_data["checks"]["nuget"] = result
        return result

    def check_npm_packages(self, package_json_path: Optional[Path] = None) -> Dict[str, Any]:
        """
        Parse a package.json file and return all npm dependencies with versions.
        Read-only: does not install or modify packages.

        Args:
            package_json_path: Path to package.json. Defaults to app/react/package.json.

        Returns:
            Dict with 'dependencies', 'dev_dependencies', 'scripts', 'errors', and 'count'.
        """
        result = {
            "name": None,
            "version": None,
            "dependencies": {},
            "dev_dependencies": {},
            "scripts": {},
            "errors": [],
            "total_dependency_count": 0,
            "source_file": None,
        }

        if package_json_path is None:
            package_json_path = self.repo_root / "app" / "react" / "package.json"

        result["source_file"] = str(package_json_path)

        if not package_json_path.exists():
            result["errors"].append(f"File not found: {package_json_path}")
            self.report_data["checks"]["npm"] = result
            return result

        content = package_json_path.read_text(encoding="utf-8")

        try:
            pkg = json.loads(content)
        except json.JSONDecodeError as e:
            result["errors"].append(f"JSON parse error: {e}")
            self.report_data["checks"]["npm"] = result
            return result

        result["name"] = pkg.get("name")
        result["version"] = pkg.get("version")
        result["scripts"] = pkg.get("scripts", {})
        result["dependencies"] = pkg.get("dependencies", {})
        result["dev_dependencies"] = pkg.get("devDependencies", {})
        result["total_dependency_count"] = len(result["dependencies"]) + len(result["dev_dependencies"])

        # Check for required scripts
        required_scripts = ["build", "test"]
        for script in required_scripts:
            if script not in result["scripts"]:
                result["errors"].append(f"Required npm script '{script}' not found")

        self.report_data["checks"]["npm"] = result
        return result

    def check_docker_base_images(self, dockerfile_path: Optional[Path] = None) -> Dict[str, Any]:
        """
        Parse a Dockerfile and extract all FROM instructions (base images).
        Read-only: does not pull or modify images.

        Args:
            dockerfile_path: Path to Dockerfile. If None, checks all Dockerfiles in app/.

        Returns:
            Dict with 'base_images' list, 'stage_count', 'is_multi_stage', 'errors'.
        """
        result = {
            "base_images": [],
            "stage_count": 0,
            "is_multi_stage": False,
            "errors": [],
            "checked_files": [],
        }

        if dockerfile_path is not None:
            dockerfile_paths = [dockerfile_path]
        else:
            dockerfile_paths = list((self.repo_root / "app").rglob("Dockerfile"))

        if not dockerfile_paths:
            result["errors"].append("No Dockerfiles found under app/")
            self.report_data["checks"]["docker"] = result
            return result

        for df_path in dockerfile_paths:
            if not df_path.exists():
                result["errors"].append(f"Dockerfile not found: {df_path}")
                continue

            content = df_path.read_text(encoding="utf-8")
            result["checked_files"].append(str(df_path))

            from_lines = []
            for line in content.splitlines():
                stripped = line.strip()
                if stripped.upper().startswith("FROM"):
                    from_lines.append(stripped)

            for from_line in from_lines:
                # Parse: FROM image:tag AS alias
                parts = from_line.split()
                image = parts[1] if len(parts) > 1 else "unknown"
                alias = parts[3] if len(parts) > 3 and parts[2].upper() == "AS" else None

                # Skip scratch and other non-registry images
                is_official = not image.startswith("scratch") and "." in image or "/" in image or ":" in image

                result["base_images"].append({
                    "file": str(df_path.name),
                    "image": image,
                    "alias": alias,
                    "full_instruction": from_line,
                    "is_microsoft": "mcr.microsoft.com" in image,
                    "is_node": image.startswith("node:") or image.startswith("node "),
                    "is_nginx": "nginx" in image,
                })

            result["stage_count"] += len(from_lines)

        result["is_multi_stage"] = result["stage_count"] > len(dockerfile_paths)
        self.report_data["checks"]["docker"] = result
        return result

    def generate_report(self) -> Dict[str, Any]:
        """
        Run all dependency checks and produce a consolidated report.
        Returns a complete report dict with all findings.
        """
        print("Running Opus Banbury Dependency Checker...")
        print("=" * 60)

        print("\nChecking NuGet packages (.csproj)...")
        nuget = self.check_nuget_packages()
        print(f"  Target Framework: {nuget.get('target_framework', 'unknown')}")
        print(f"  SDK: {nuget.get('sdk', 'unknown')}")
        print(f"  Packages found: {nuget.get('count', 0)}")
        if nuget.get("errors"):
            for err in nuget["errors"]:
                print(f"  ERROR: {err}")

        print("\nChecking npm packages (package.json)...")
        npm = self.check_npm_packages()
        print(f"  Package name: {npm.get('name', 'unknown')}")
        print(f"  Total dependencies: {npm.get('total_dependency_count', 0)}")
        print(f"  Scripts: {list(npm.get('scripts', {}).keys())}")
        if npm.get("errors"):
            for err in npm["errors"]:
                print(f"  ERROR: {err}")

        print("\nChecking Docker base images...")
        docker = self.check_docker_base_images()
        print(f"  Total FROM instructions: {docker.get('stage_count', 0)}")
        print(f"  Multi-stage: {docker.get('is_multi_stage', False)}")
        for img in docker.get("base_images", []):
            print(f"  [{img['file']}] {img['image']} (alias: {img.get('alias', 'none')})")
        if docker.get("errors"):
            for err in docker["errors"]:
                print(f"  ERROR: {err}")

        self.report_data["summary"] = {
            "nuget_packages": nuget.get("count", 0),
            "npm_dependencies": npm.get("total_dependency_count", 0),
            "docker_base_images": docker.get("stage_count", 0),
            "is_multi_stage_docker": docker.get("is_multi_stage", False),
            "total_errors": (
                len(nuget.get("errors", []))
                + len(npm.get("errors", []))
                + len(docker.get("errors", []))
            ),
        }

        print("\n" + "=" * 60)
        print(f"Report generated at: {self.report_data['generated_at']}")
        print(f"Total errors: {self.report_data['summary']['total_errors']}")

        return self.report_data


if __name__ == "__main__":
    checker = DependencyChecker()
    report = checker.generate_report()
    print("\nFull report:")
    print(json.dumps(report, indent=2, default=str))
