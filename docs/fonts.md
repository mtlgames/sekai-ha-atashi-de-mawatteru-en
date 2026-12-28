# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| fonts/KaushanScript-Regular.ttf | github.com/google/fonts, ofl/kaushanscript | OFL 1.1 (KaushanScript-OFL.txt) | yes, as rendered glyphs | credits stills | - |
| fonts/LilitaOne-Regular.ttf | github.com/google/fonts, ofl/lilitaone | OFL 1.1 (LilitaOne-OFL.txt) | yes, as rendered glyphs | signs, banners, credits movie | - |
| fonts/PT_Sans-Narrow-Web-Bold.ttf | github.com/google/fonts, ofl/ptsansnarrow | OFL 1.1 (OFL-PTSans.txt) | yes, as rendered glyphs | small labels | - |
| fonts/Silkscreen-Regular.ttf | github.com/google/fonts, ofl/silkscreen | OFL 1.1 (Silkscreen-OFL.txt) | yes, as rendered glyphs | pixel labels (8 px grid) | - |

Dialogue, menus and the string tokens use the game's own font. `tools/fontbin.py` derives its condensed letters from the
dump at build time; no glyph of it is stored here.
