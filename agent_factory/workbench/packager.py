"""
Reproducible Release Packager with Cryptographic Manifests and SHA-256 Checksums.
"""

from pathlib import Path
from typing import Dict, Any, Optional
import zipfile
import hashlib
import json
import datetime
from agent_factory.specs.schema import UniversalAgentSpec


class ReleasePackager:
    """Packages verified agent workspaces into reproducible release bundles."""

    @classmethod
    def calculate_file_sha256(cls, file_path: Path) -> str:
        hasher = hashlib.sha256()
        with open(file_path, "rb") as f:
            while chunk := f.read(65536):
                hasher.update(chunk)
        return hasher.hexdigest()

    @classmethod
    def package_release(
        cls,
        spec: UniversalAgentSpec,
        workspace_dirs: Dict[str, Path],
        releases_dir: Path,
        approval_token: str,
        eval_scores: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        releases_dir = Path(releases_dir)
        releases_dir.mkdir(parents=True, exist_ok=True)

        bundle_name = f"{spec.agent_id}-v{spec.version}.zip"
        bundle_path = releases_dir / bundle_name
        staging_dir = releases_dir / f"staging_{spec.agent_id}"

        if staging_dir.exists():
            import shutil
            shutil.rmtree(staging_dir)
        staging_dir.mkdir(parents=True, exist_ok=True)

        # 1. Copy source files, fixtures, tests (exclude __pycache__ / *.pyc for clean checksums)
        import shutil
        ignore_cache = shutil.ignore_patterns("__pycache__", "*.pyc")
        shutil.copytree(workspace_dirs["src"], staging_dir / "src", ignore=ignore_cache)
        shutil.copytree(workspace_dirs["tests"], staging_dir / "tests", ignore=ignore_cache)
        shutil.copytree(workspace_dirs["fixtures"], staging_dir / "fixtures", ignore=ignore_cache)

        # 2. Write frozen agent.yaml
        with open(staging_dir / "agent.yaml", "w", encoding="utf-8") as f:
            import yaml
            yaml.safe_dump(spec.model_dump(mode="json"), f, sort_keys=False)

        # 3. Write requirements.lock
        with open(staging_dir / "requirements.lock", "w", encoding="utf-8") as f:
            f.write("# Pinned requirements\npytest==9.1.1\n")

        # 4. Write rollback.md
        with open(staging_dir / "rollback.md", "w", encoding="utf-8") as f:
            f.write(f"""# Rollback Instructions for {spec.agent_id} v{spec.version}
To revert this release:
1. Halt active process running {spec.agent_id}.
2. Run `python -m agent_factory.cli rollback {spec.agent_id}` to restore the previous active package.
3. Verify state integrity.
""")

        # 5. Compute SHA-256 for all staging files
        checksums = {}
        for p in staging_dir.rglob("*"):
            if p.is_file():
                rel = p.relative_to(staging_dir).as_posix()
                checksums[rel] = cls.calculate_file_sha256(p)

        with open(staging_dir / "checksums.sha256", "w", encoding="utf-8") as f:
            for rel, h in sorted(checksums.items()):
                f.write(f"{h}  {rel}\n")

        # 6. Generate manifest.json (never default unrun evals to 1.0)
        resolved_evals = eval_scores if eval_scores is not None else {"status": "NOT_RUN", "passed": False}
        manifest = {
            "manifest_version": "1.0",
            "agent_id": spec.agent_id,
            "version": spec.version,
            "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "owner": spec.owner,
            "approval_token": approval_token,
            "evaluation_scores": resolved_evals,
            "file_count": len(checksums),
        }
        with open(staging_dir / "manifest.json", "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2)

        # 7. Zip staging directory into release bundle
        with zipfile.ZipFile(bundle_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for p in staging_dir.rglob("*"):
                if p.is_file():
                    zf.write(p, arcname=p.relative_to(staging_dir).as_posix())

        # Clean staging
        shutil.rmtree(staging_dir, ignore_errors=True)

        package_sha = cls.calculate_file_sha256(bundle_path)
        return {
            "bundle_path": str(bundle_path),
            "bundle_name": bundle_name,
            "sha256": package_sha,
            "manifest": manifest,
        }
