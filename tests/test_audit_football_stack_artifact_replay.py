import pytest

from scripts.audit_football_stack_artifact_replay import git_blob, source_paths, verify_paths


def test_exact_blob_and_complete_original_files(tmp_path):
    files = ["src/example.py", "data/football/EN1_2026.json.gz"]
    for name in files:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"example")
    tree = {"tree": [{"type": "blob", "path": name, "sha": git_blob(tmp_path / name)} for name in files]}
    assert source_paths(tmp_path, tree) == set(files)
    assert len(verify_paths(tmp_path, tree, files)) == 2
    (tmp_path / files[1]).write_bytes(b"modified")
    with pytest.raises(ValueError, match="blob mismatch"):
        verify_paths(tmp_path, tree, files)


def test_unexpected_or_missing_original_file_fails(tmp_path):
    tree = {"tree": [{"type": "blob", "path": "src/missing.py", "sha": "a"}]}
    with pytest.raises(ValueError, match="Incomplete"):
        source_paths(tmp_path, tree)


def test_artifact_tree_and_parent_must_match(monkeypatch, tmp_path):
    from scripts.audit_football_stack_artifact_replay import artifact_identity
    refs = {"refs/heads/artifact": "artifact", "refs/heads/artifact^{tree}": "tree",
            "refs/heads/artifact^": "parent"}
    monkeypatch.setattr("subprocess.check_output", lambda args, **kwargs: refs[args[-1]])
    tree = {"sha": "tree", "truncated": False}
    commit = {"sha": "published", "tree": {"sha": "tree"}, "parents": [{"sha": "parent"}]}
    assert artifact_identity(tmp_path, tree, commit, "refs/heads/artifact")["tree_sha"] == "tree"
    refs["refs/heads/artifact^{tree}"] = "other"
    with pytest.raises(ValueError, match="same complete tree"):
        artifact_identity(tmp_path, tree, commit, "refs/heads/artifact")
