"""Generate an integration test in the runner's disposable checkout."""
from pathlib import Path
import re
import sys

component = Path(sys.argv[1]) / "crates/component"
source = (component / "src/theme/color.rs").read_text(encoding="utf-8")
families = re.findall(r"^color_methods!\(([a-z]+)\);", source, re.MULTILINE)
scales = re.findall(r"color_method!\(\$color, (\d+)\);", source)
assert len(set(families)) == len(families) == 22
assert len(set(scales)) == len(scales) == 11
test = component / "tests/verify_color_macros.rs"
test.parent.mkdir(exist_ok=True)
with test.open("x", encoding="utf-8") as out:
    print("use gpui_component::theme::*;", file=out)
    print("#[test]\nfn all_242_colors_match_scale_lookup() {", file=out)
    for name in families:
        for scale in scales:
            print(f"    assert_eq!({name}_{scale}(), {name}({scale}));", file=out)
        print(f"    assert_eq!({name}(42), black());", file=out)
    print("}", file=out)
