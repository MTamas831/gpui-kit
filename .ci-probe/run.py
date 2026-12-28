"""Run extracted Argus SVG lookup functions in a disposable Cargo project."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent


def assemble(repo, folder):
    source = (repo / "vendor/gpui/src/svg_renderer.rs").read_text(encoding="utf-8")
    fragment = source[source.index("fn font_has_char("):source.index("/// When rendering SVGs,")]
    assert "FontRef::from_index(font_data, face_index)" in fragment
    assert "fn select_emoji_font(" in fragment
    folder.mkdir(exist_ok=True)
    (folder / "Cargo.toml").write_text("""[package]
name = "argus-svg-probe"
version = "0.0.0"
edition = "2024"
publish = false

[workspace]

[lib]
path = "lib.rs"
doctest = false

[dependencies]
resvg = { version = "=0.49.0", default-features = false, features = ["text"] }
usvg = { version = "=0.49.0", default-features = false, features = ["text"] }
skrifa = { version = "=0.44.0", default-features = false, features = ["std"] }
fontdb = { version = "=0.24.0", default-features = false }
""", encoding="utf-8")
    shutil.copyfile(HERE / "probe.ttc", folder / "probe.ttc")
    # Keep compatible transitive versions from the application's lockfile when Cargo resolves the probe.
    shutil.copyfile(repo / "Cargo.lock", folder / "Cargo.lock")
    (folder / "lib.rs").write_text(
        "use skrifa::{FontRef, MetadataProvider};\n" + fragment +
        (HERE / "tests.rs").read_text(encoding="utf-8"), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("argus", type=Path, help="Patched Argus checkout")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="argus-probe-") as tmp:
        folder = Path(tmp)
        assemble(args.argus.resolve(), folder)
        subprocess.run(["cargo", "test", "--lib", "--", "--nocapture"], cwd=folder, check=True)
