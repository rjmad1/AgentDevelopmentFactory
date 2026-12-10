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
        project_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        releases_dir = Path(releases_dir)
        releases_dir.mkdir(parents=True, exist_ok=True)

        bundle_name = (
            f"{spec.agent_id}-{project_id}-v{spec.version}.zip"
            if project_id
            else f"{spec.agent_id}-v{spec.version}.zip"
        )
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

        # 2. Write frozen agent.yaml and guardrails.yaml
        import yaml
        with open(staging_dir / "agent.yaml", "w", encoding="utf-8", newline="\n") as f:
            yaml.safe_dump(spec.model_dump(mode="json"), f, sort_keys=False)

        guardrails_policy = {
            "agent": spec.agent_id,
            "version": spec.version,
            "risk_tier": str(spec.risk_tier.value if hasattr(spec.risk_tier, "value") else spec.risk_tier),
            "mode": spec.policy.mode,
            "data_classification": spec.policy.data_classification,
            "permitted_tools": spec.policy.permitted_tools,
            "approval_required": getattr(spec.policy, "approval_required", []),
            "spend_ceiling_usd": spec.limits.paid_spend_ceiling,
        }
        with open(staging_dir / "guardrails.yaml", "w", encoding="utf-8", newline="\n") as f:
            yaml.safe_dump(guardrails_policy, f, sort_keys=False)

        # 3. Write requirements.lock & README_SETUP.md
        with open(staging_dir / "requirements.lock", "w", encoding="utf-8", newline="\n") as f:
            f.write("# Pinned requirements\npytest==9.1.1\npyyaml>=6.0\n")

        with open(staging_dir / "README_SETUP.md", "w", encoding="utf-8", newline="\n") as f:
            f.write(f"""# {spec.agent_id} (v{spec.version}) — Portable Agent Pack

## Quick Start
1. Verify checksums: `sha256sum -c checksums.sha256`
2. Run acceptance tests: `python -m pytest tests/test_agent.py -v`
3. Execute agent locally: `python -m src <input_path> ./artifacts`

## Policy Summary
- **Risk Tier:** {guardrails_policy['risk_tier']}
- **Mode:** {guardrails_policy['mode']}
- **Data Classification:** {guardrails_policy['data_classification']}
- **Approval Required:** {', '.join(guardrails_policy['approval_required']) or 'None'}
""")

        # 4. Write rollback.md (standalone, zero external factory CLI dependency)
        with open(staging_dir / "rollback.md", "w", encoding="utf-8", newline="\n") as f:
            f.write(f"""# Rollback Instructions for {spec.agent_id} v{spec.version}

To revert this release in any target environment:
1. Stop the active agent process for `{spec.agent_id}`.
2. Restore the previous release `.zip` archive and verify `sha256sum -c checksums.sha256`.
3. Re-run `python -m pytest tests/test_agent.py -v` on the restored revision.
""")

        # 5. Compute SHA-256 for all staging files using LF-normalized checksums.sha256
        checksums = {}
        for p in staging_dir.rglob("*"):
            if p.is_file():
                rel = p.relative_to(staging_dir).as_posix()
                checksums[rel] = cls.calculate_file_sha256(p)

        with open(staging_dir / "checksums.sha256", "w", encoding="utf-8", newline="\n") as f:
            for rel, h in sorted(checksums.items()):
                f.write(f"{h}  {rel}\n")

        # Self-verify checksums prior to packaging (Gate 9)
        for rel, expected_hash in checksums.items():
            actual_hash = cls.calculate_file_sha256(staging_dir / rel)
            if actual_hash != expected_hash:
                raise RuntimeError(f"Checksum self-verification failed for {rel}")

        # 6. Generate manifest.json (never default unrun evals to 1.0; track exact zip file count)
        resolved_evals = eval_scores if eval_scores is not None else {"status": "NOT_RUN", "passed": False}
        total_zip_files = len(checksums) + 2  # staging files + checksums.sha256 + manifest.json
        manifest = {
            "manifest_version": "1.0",
            "agent_id": spec.agent_id,
            "version": spec.version,
            "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "owner": spec.owner,
            "approval_token": approval_token,
            "evaluation_scores": resolved_evals,
            "checksummed_file_count": len(checksums),
            "file_count": total_zip_files,
        }
        with open(staging_dir / "manifest.json", "w", encoding="utf-8", newline="\n") as f:
            json.dump(manifest, f, indent=2)
        if "root" in workspace_dirs:
            ws_manifest_path = Path(workspace_dirs["root"]) / "manifest.json"
            ws_manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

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
            "file_count": total_zip_files,
            "manifest": manifest,
        }
