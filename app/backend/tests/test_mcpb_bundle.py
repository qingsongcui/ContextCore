"""The MCP Bundle build is deterministic and matches the release version and server.json."""
import hashlib
import importlib.util
import json
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location("build_mcpb", REPO / "scripts" / "build_mcpb.py")
build_mcpb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build_mcpb)


def test_bundle_is_deterministic_and_versioned(tmp_path):
    first = build_mcpb.build(tmp_path / "a").read_bytes()
    second = build_mcpb.build(tmp_path / "b").read_bytes()
    assert first == second
    with zipfile.ZipFile(tmp_path / "a" / build_mcpb.BUNDLE_NAME) as bundle:
        assert sorted(bundle.namelist()) == ["icon.png", "manifest.json", "package.json", "server/index.js"]
        manifest = json.loads(bundle.read("manifest.json"))
    version = json.loads((REPO / "app/frontend/package.json").read_text())["version"]
    assert manifest["version"] == version
    assert manifest["server"]["entry_point"] == "server/index.js"
    assert not any(c.get("required") for c in manifest["user_config"].values())
    assert manifest["user_config"]["bearer_token"]["sensitive"] is True


def test_server_json_points_at_current_release_bundle(tmp_path):
    server = json.loads((REPO / "server.json").read_text())
    version = json.loads((REPO / "app/frontend/package.json").read_text())["version"]
    assert server["version"] == version
    (package,) = server["packages"]
    assert package["identifier"] == (
        f"https://github.com/qingsongcui/ContextCore/releases/download/v{version}/{build_mcpb.BUNDLE_NAME}")
    archive_bytes = build_mcpb.build(tmp_path).read_bytes()
    assert hashlib.sha256(archive_bytes).hexdigest() == package["fileSha256"]
