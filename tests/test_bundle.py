import base64
import importlib.util
import json
import os
import sys
import zipfile
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
_spec = importlib.util.spec_from_file_location("bundle", ROOT / "ci" / "bundle.py")
bundle = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bundle)

KEY = bytes(range(32))


def _tree(root: Path):
    (root / "models/live/a").mkdir(parents=True)
    (root / "models/live/a/m.bin").write_bytes(os.urandom(500))
    (root / "data/processed/live_v2").mkdir(parents=True)
    (root / "data/processed/live_v2/x.csv").write_text("a,b\n1,2\n")
    (root / "reports/tables").mkdir(parents=True)
    (root / "reports/tables/live_ladder.csv").write_text("r,s\n")


def _pack(tmp_path):
    src = tmp_path / "src"
    _tree(src)
    out = tmp_path / "b.bin"
    man = bundle.pack([src / "models/live", src / "data/processed/live_v2",
                       src / "reports/tables/live_ladder.csv"], out, KEY, root=src)
    return src, out, man


def test_round_trip_is_byte_identical(tmp_path):
    src, out, man = _pack(tmp_path)
    assert set(man) == {"models/live/a/m.bin", "data/processed/live_v2/x.csv",
                        "reports/tables/live_ladder.csv"}
    dest = tmp_path / "dest"
    bundle.fetch(str(out), KEY, dest)
    for rel in man:
        assert (dest / rel).read_bytes() == (src / rel).read_bytes()


def test_flipped_byte_fails_authentication(tmp_path):
    _, out, _ = _pack(tmp_path)
    blob = bytearray(out.read_bytes())
    blob[40] ^= 1
    out.write_bytes(bytes(blob))
    with pytest.raises(ValueError, match="bundle authentication failed"):
        bundle.fetch(str(out), KEY, tmp_path / "d")


def test_wrong_key_fails_authentication(tmp_path):
    _, out, _ = _pack(tmp_path)
    with pytest.raises(ValueError, match="bundle authentication failed"):
        bundle.fetch(str(out), bytes(32), tmp_path / "d")


def _crafted(tmp_path, name, content=b"x", sha=None):
    import hashlib
    zp = tmp_path / "c.zip"
    sha = sha or hashlib.sha256(content).hexdigest()
    with zipfile.ZipFile(zp, "w") as z:
        z.writestr(name, content)
        z.writestr("manifest.json", json.dumps({name: sha}))
    nonce = os.urandom(12)
    out = tmp_path / "c.bin"
    out.write_bytes(nonce + AESGCM(KEY).encrypt(nonce, zp.read_bytes(), None))
    return out


@pytest.mark.parametrize("name", ["../x", "/abs/x", "a/../../x", "C:/x"])
def test_unsafe_member_path_refused(tmp_path, name):
    out = _crafted(tmp_path, name)
    with pytest.raises(ValueError):
        bundle.fetch(str(out), KEY, tmp_path / "d")
    assert not (tmp_path / "x").exists()


def test_sha_mismatch_refused(tmp_path):
    out = _crafted(tmp_path, "models/live/f", sha="0" * 64)
    with pytest.raises(ValueError, match="sha256 mismatch: models/live/f"):
        bundle.fetch(str(out), KEY, tmp_path / "d")


def test_private_agrees_with_export_bundled():
    import export_live_branch as ex
    for p in bundle.PRIVATE:
        assert any((p + "/").startswith(b) or p == b for b in ex.BUNDLED), p
    for b in ex.BUNDLED:
        assert any((p + "/").startswith(b) or p == b for p in bundle.PRIVATE), b


def test_missing_key_exits_without_leaking(monkeypatch):
    monkeypatch.delenv("BUNDLE_KEY", raising=False)
    with pytest.raises(SystemExit):
        bundle.key_from_env()
    monkeypatch.setenv("BUNDLE_KEY", base64.b64encode(KEY).decode())
    assert bundle.key_from_env() == KEY
    monkeypatch.setenv("BUNDLE_KEY", "c2hvcnQ=")
    with pytest.raises(SystemExit) as e:
        bundle.key_from_env()
    assert "c2hvcnQ" not in str(e.value)


def test_release_url_uses_github_repository(monkeypatch):
    monkeypatch.setenv("GITHUB_REPOSITORY", "someone/elsewhere")
    assert bundle.release_url("v9") == (
        "https://github.com/someone/elsewhere/releases/download/v9/pricecast_bundle.bin")


def test_release_url_falls_back_to_default_repo(monkeypatch):
    monkeypatch.delenv("GITHUB_REPOSITORY", raising=False)
    assert bundle.DEFAULT_REPO == "M0WZ3Y/EnergyMarket-PriceCast"
    assert bundle.release_url("v9") == (
        "https://github.com/M0WZ3Y/EnergyMarket-PriceCast/releases/download/v9/pricecast_bundle.bin")


def test_seal_unseal_round_trip(tmp_path):
    src = tmp_path / "c.csv"
    src.write_bytes(b"ts,load\n1,2\n")
    enc = tmp_path / "c.csv.enc"
    bundle.seal(src, enc, KEY)
    assert b"load" not in enc.read_bytes()
    out = tmp_path / "back.csv"
    bundle.unseal(enc, out, KEY)
    assert out.read_bytes() == src.read_bytes()


def test_sealed_tamper_fails_authentication(tmp_path):
    src = tmp_path / "c.csv"
    src.write_bytes(b"abc")
    enc = tmp_path / "c.enc"
    bundle.seal(src, enc, KEY)
    blob = bytearray(enc.read_bytes())
    blob[-1] ^= 1
    enc.write_bytes(bytes(blob))
    with pytest.raises(ValueError, match="authentication failed"):
        bundle.unseal(enc, tmp_path / "o.csv", KEY)
    assert not (tmp_path / "o.csv").exists()


def test_unseal_cache_without_enc_is_a_noop(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(bundle, "REPO_ROOT", tmp_path)
    monkeypatch.setenv("BUNDLE_KEY", base64.b64encode(KEY).decode())
    bundle.main(["unseal-cache"])
    assert "no sealed cache yet" in capsys.readouterr().out
    assert not (tmp_path / "data/live_cache/entsoe_recent.csv").exists()


def test_seal_cache_cli_round_trip(tmp_path, monkeypatch):
    monkeypatch.setattr(bundle, "REPO_ROOT", tmp_path)
    monkeypatch.setenv("BUNDLE_KEY", base64.b64encode(KEY).decode())
    csv = tmp_path / "data/live_cache/entsoe_recent.csv"
    csv.parent.mkdir(parents=True)
    csv.write_bytes(b"x,y\n1,2\n")
    bundle.main(["seal-cache"])
    assert (tmp_path / "state/entsoe_recent.csv.enc").exists()
    csv.unlink()
    bundle.main(["unseal-cache"])
    assert csv.read_bytes() == b"x,y\n1,2\n"


def test_pack_exclude_and_root(tmp_path):
    src = tmp_path / "src"
    _tree(src)
    (src / "data/processed/live_v2/R5").mkdir()
    (src / "data/processed/live_v2/R5/r.csv").write_text("z\n")
    out = tmp_path / "b.bin"
    man = bundle.pack([src / "data/processed/live_v2"], out, KEY, root=src,
                      exclude=["data/processed/live_v2/R5/*"])
    assert set(man) == {"data/processed/live_v2/x.csv"}


def test_pack_cli_root_and_exclude(tmp_path, monkeypatch):
    src = tmp_path / "main"
    _tree(src)
    (src / "data/processed/live_v2/R5").mkdir()
    (src / "data/processed/live_v2/R5/r.csv").write_text("z\n")
    (src / "data/raw/live_v2").mkdir(parents=True)
    (src / "data/raw/live_v2/e.csv").write_text("q\n")
    monkeypatch.setenv("BUNDLE_KEY", base64.b64encode(KEY).decode())
    out = tmp_path / "b.bin"
    bundle.main(["pack", "--out", str(out), "--root", str(src),
                 "--exclude", "data/processed/live_v2/R5/*"])
    dest = tmp_path / "d"
    bundle.fetch(str(out), KEY, dest)
    assert (dest / "data/processed/live_v2/x.csv").exists()
    assert not (dest / "data/processed/live_v2/R5/r.csv").exists()
