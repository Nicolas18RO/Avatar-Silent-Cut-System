from pathlib import Path

from app.infrastructure.filesystem.job_workspace import JobWorkspace, cleanup_abandoned_workspaces


def test_workspace_create_and_cleanup(tmp_path: Path) -> None:
    workspace = JobWorkspace(tmp_path)
    workspace.create()
    assert workspace.path.exists()
    assert (workspace.path / "segments").is_dir()

    workspace.cleanup()
    assert not workspace.path.exists()


def test_cleanup_abandoned_workspaces_removes_old_jobs(tmp_path: Path) -> None:
    root = tmp_path / "SilentCut"
    root.mkdir(parents=True)
    stale = root / "job_stale"
    stale.mkdir()
    active = root / "job_active"
    active.mkdir()

    old_time = 0.0
    import os

    os.utime(stale, (old_time, old_time))

    removed = cleanup_abandoned_workspaces(root, min_age_seconds=1.0)
    assert removed == 1
    assert not stale.exists()
    assert active.exists()


def test_cleanup_abandoned_workspaces_ignores_non_job_dirs(tmp_path: Path) -> None:
    root = tmp_path / "SilentCut"
    root.mkdir(parents=True)
    (root / "other_dir").mkdir()

    removed = cleanup_abandoned_workspaces(root, min_age_seconds=0.0)
    assert removed == 0
    assert (root / "other_dir").exists()
