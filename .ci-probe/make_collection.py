"""Optional regeneration with fonttools. No external fonts or network required."""
from pathlib import Path
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTCollection


def face(family, codepoint):
    builder = FontBuilder(1000, isTTF=True)
    names = [".notdef", "sample"]
    builder.setupGlyphOrder(names)
    builder.setupCharacterMap({codepoint: "sample"})
    pen = TTGlyphPen(None)
    pen.moveTo((100, 100))
    pen.lineTo((100, 600))
    pen.lineTo((500, 600))
    pen.lineTo((500, 100))
    pen.closePath()
    builder.setupGlyf({".notdef": TTGlyphPen(None).glyph(), "sample": pen.glyph()})
    builder.setupHorizontalMetrics({name: (600, 100) for name in names})
    builder.setupHorizontalHeader(ascent=800, descent=-200)
    builder.setupNameTable({"familyName": family, "styleName": "Regular",
                            "fullName": family + " Regular", "psName": family + "-Regular",
                            "uniqueFontIdentifier": "SVGProbe-" + family})
    builder.setupOS2(sTypoAscender=800, sTypoDescender=-200, usWinAscent=800, usWinDescent=200)
    builder.setupPost()
    builder.font.recalcTimestamp = False
    builder.font["head"].created = builder.font["head"].modified = 3800000000
    return builder.font


def check(path):
    fonts = TTCollection(path)
    assert len(fonts.fonts) == 2
    for i, (name, code) in enumerate([("ProbeAlpha", 65), ("ProbeEmoji", 0x1F600)]):
        font = fonts.fonts[i]
        assert font["name"].getBestFamilyName() == name
        assert font.getBestCmap() == {code: "sample"}
        assert font.getGlyphID("sample") != 0
        assert (4, 12)[i] in {table.format for table in font["cmap"].tables}
    print("Two-face TTC passed: U+0041 only at index 0, U+1F600 only at index 1")


if __name__ == "__main__":
    path = Path(__file__).with_name("probe.ttc")
    collection = TTCollection()
    collection.fonts = [face("ProbeAlpha", 65), face("ProbeEmoji", 0x1F600)]
    collection.save(path)
    check(path)
