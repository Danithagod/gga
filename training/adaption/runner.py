"""Adaption Labs AutoScientist training submission & offline LoRA checkpoint downloader.

Wraps the official `adaption` Python SDK (`pip install adaption`, env var
`ADAPTION_API_KEY`) for:
1. Uploading anti-leakage-validated SFT or DAgger-to-DPO datasets.
2. Launching `client.autoscientist.create(...)` (`instruction` or `alignment`,
   with optional `alignment_dpo_fraction` and `warm_start`).
3. Streaming `.tgz` checkpoint downloads and safely verifying Hugging Face LoRA
   files (`adapter_config.json`, `adapter_model.safetensors`) for offline Kaggle vLLM.
"""

from __future__ import annotations

import argparse
import os
import tarfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from gga_core.dataset import load_trajectory_jsonl
from training.adaption.config import AdaptionTrainingConfig
from training.adaption.export import AdaptionExportSummary, export_dpo_jsonl, export_sft_jsonl


@dataclass(frozen=True)
class AdaptionRunResult:
    """Result metadata from submitting or dry-running an Adaption AutoScientist job."""

    dry_run: bool
    dataset_id: str | None
    run_id: str | None
    status: str
    resolved_model: str
    training_method: str
    export_summary: AdaptionExportSummary


def _make_client(api_key: str | None = None) -> Any:
    try:
        from adaption import Adaption
    except ImportError as exc:
        raise RuntimeError(
            "Adaption SDK is not installed. Run `pip install -e .[adaption]` "
            "(or `pip install adaption`) and set `ADAPTION_API_KEY`."
        ) from exc
    key = api_key or os.environ.get("ADAPTION_API_KEY")
    if not key:
        raise RuntimeError(
            "ADAPTION_API_KEY is not set. Export your key from Adaption Dashboard > Settings > API keys."
        )
    return Adaption(api_key=key)


def list_supported_autoscientist_models(client: Any | None = None) -> list[Any]:
    """Query `GET /api/v1/autoscientist/models` for currently trainable base models."""
    sdk = client or _make_client()
    return list(sdk.autoscientist.list_models())


def submit_autoscientist_run(
    dataset_jsonl_path: str | Path,
    config: AdaptionTrainingConfig,
    *,
    dry_run: bool = False,
    client: Any | None = None,
    export_path: str | Path | None = None,
) -> AdaptionRunResult:
    """Export canonical trajectories and submit an Adaption AutoScientist run."""
    records = load_trajectory_jsonl(dataset_jsonl_path, enforce_training_guard=True)
    out_dir = Path(config.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    staged_jsonl = (
        Path(export_path)
        if export_path is not None
        else out_dir / f"{config.arch_target}_{config.training_method}.jsonl"
    )

    if config.training_method == "alignment":
        summary = export_dpo_jsonl(
            records,
            staged_jsonl,
            arch_target=config.arch_target,
            embed_images_base64=config.embed_images_base64,
            min_recommended_pairs=config.min_recommended_dpo_pairs,
        )
    else:
        summary = export_sft_jsonl(
            records,
            staged_jsonl,
            arch_target=config.arch_target,
            embed_images_base64=config.embed_images_base64,
            min_recommended_rows=config.min_recommended_sft_rows,
        )

    if dry_run:
        return AdaptionRunResult(
            dry_run=True,
            dataset_id=None,
            run_id=None,
            status="dry_run_validated",
            resolved_model=config.base_model,
            training_method=config.training_method,
            export_summary=summary,
        )

    if summary.rows_written == 0:
        raise ValueError(
            f"Exported 0 rows for training_method={config.training_method!r}; refusing to submit."
        )

    sdk = client or _make_client()
    dataset_obj = sdk.datasets.upload_file(
        str(staged_jsonl),
        processing_mode=config.processing_mode,
        column_mapping=summary.column_mapping,
    )
    dataset_id = getattr(dataset_obj, "dataset_id", getattr(dataset_obj, "id", None))
    if config.processing_mode == "adaptive" and hasattr(sdk.datasets, "wait_for_completion"):
        sdk.datasets.wait_for_completion(dataset_id)

    create_kwargs: dict[str, Any] = {
        "dataset_id": dataset_id,
        "model": config.base_model,
        "training_method": config.training_method,
        "column_mapping": summary.column_mapping,
    }
    if config.alignment_dpo_fraction is not None and config.training_method == "alignment":
        create_kwargs["alignment_dpo_fraction"] = config.alignment_dpo_fraction
    if config.warm_start is not None:
        create_kwargs["warm_start"] = config.warm_start
    if config.target_win_rate is not None:
        create_kwargs["target_win_rate"] = config.target_win_rate
    if config.max_iterations is not None:
        create_kwargs["max_iterations"] = config.max_iterations

    run_obj = sdk.autoscientist.create(**create_kwargs)
    return AdaptionRunResult(
        dry_run=False,
        dataset_id=str(dataset_id),
        run_id=str(getattr(run_obj, "id", "")),
        status=str(getattr(run_obj, "status", "submitted")),
        resolved_model=str(getattr(run_obj, "model", config.base_model)),
        training_method=config.training_method,
        export_summary=summary,
    )


def _safe_extract_tgz(archive_path: Path, dest_dir: Path) -> list[str]:
    dest_resolved = dest_dir.resolve()
    extracted: list[str] = []
    with tarfile.open(archive_path, "r:gz") as tar:
        for member in tar.getmembers():
            target = (dest_resolved / member.name).resolve()
            if not str(target).startswith(str(dest_resolved)):
                raise ValueError(f"Unsafe path in checkpoint archive: {member.name!r}")
        tar.extractall(path=dest_resolved, filter="data")
        extracted = [m.name for m in tar.getmembers() if m.isfile()]
    return extracted


def download_and_extract_checkpoint(
    run_id: str,
    output_dir: str | Path,
    *,
    client: Any | None = None,
) -> dict[str, Any]:
    """Stream `.tgz` from AutoScientist, safely extract, and verify LoRA adapter files."""
    sdk = client or _make_client()
    run = sdk.autoscientist.get(run_id)
    if getattr(run, "status", None) != "succeeded":
        raise RuntimeError(f"Run {run_id!r} is not complete (status={getattr(run, 'status', None)!r}).")
    if not getattr(run, "download_available", False):
        raise RuntimeError(f"Checkpoint download is not available for run {run_id!r}.")

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    archive_path = out / f"{run_id}.tgz"
    with sdk.autoscientist.with_streaming_response.download(run_id) as resp:
        resp.stream_to_file(str(archive_path))

    extract_dir = out / run_id
    extract_dir.mkdir(parents=True, exist_ok=True)
    files = _safe_extract_tgz(archive_path, extract_dir)
    basenames = {Path(f).name for f in files}
    return {
        "run_id": run_id,
        "archive_path": str(archive_path),
        "extract_dir": str(extract_dir),
        "files": files,
        "has_adapter_config": "adapter_config.json" in basenames,
        "has_adapter_safetensors": "adapter_model.safetensors" in basenames,
    }


def main(argv: list[str] | None = None) -> dict[str, Any]:
    parser = argparse.ArgumentParser(
        description="Export GGA trajectories and launch an Adaption Labs AutoScientist run."
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("training/adaption/configs/arch2_s1_sft.yaml"),
    )
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    cfg = AdaptionTrainingConfig.from_yaml(args.config)
    result = submit_autoscientist_run(args.dataset, cfg, dry_run=args.dry_run)
    return {
        "dry_run": result.dry_run,
        "dataset_id": result.dataset_id,
        "run_id": result.run_id,
        "status": result.status,
        "resolved_model": result.resolved_model,
        "training_method": result.training_method,
        "export_summary": result.export_summary.__dict__,
    }


if __name__ == "__main__":
    print(main())
