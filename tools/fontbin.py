"""USRDIR/FONT/FONT.BIN: the game's proportional bitmap font, keyed by UTF-16 code unit.

Layout: 16 RGBA palette entries (0x40), u16 cell width, u16 cell height (16, 20), then at 0x44 a table of 65536
u32 file offsets (0 = no glyph). A glyph is an 8-byte header (w, h, x offset, y offset, advance, 3 more
bytes), then w * h 4bpp pixels packed with no row padding, low nibble first.

`python tools/fontbin.py "text" out.png` renders a string as the game would.
"""
import pathlib
import struct
import sys

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent


class Font:
    def __init__(self, data=None):
        if data is None:
            data = next((ROOT / "work/unpacked/FONT").glob("FONT.BIN*")).read_bytes()
        self.data = data
        self.palette = [tuple(data[i * 4:i * 4 + 4]) for i in range(16)]
        self.table = struct.unpack_from("<65536I", data, 0x44)

    def glyph(self, ch):
        """(w, h, x, y, advance, rows of palette indices) or None."""
        o = self.table[ord(ch)]
        if not o:
            return None
        w, h, x, y, adv = self.data[o:o + 5]
        rows = [[self.data[o + 8 + (r * w + c) // 2] >> (4 * ((r * w + c) & 1)) & 15 for c in range(w)]
                for r in range(h)]
        return w, h, x, y, adv, rows

    def width(self, text):
        return sum(self.data[self.table[ord(c)] + 4] for c in text if self.table[ord(c)])

    def pairs(self, pairs):
        """Build 16px or narrower UTF-16 ligatures in vacant private-use slots.

        Scale each component separately to keep the join clear. Palette indices
        are ordered transparent -> black outline -> white foreground.
        """
        if len(set(pairs.values())) != len(pairs):
            raise ValueError("duplicate glyph destination")
        out = bytearray(self.data)
        for pair, char in pairs.items():
            if (len(pair) != 2 or not all("!" <= c <= "~" for c in pair)
                    or not 0xE000 <= ord(char) <= 0xF8FF or self.table[ord(char)]):
                raise ValueError((pair, char))
            advances = [self.width(c) for c in pair]
            advance = min(16, sum(advances))
            cut = round(advance * advances[0] / sum(advances))
            pixels = bytearray(advance * 20 // 2)
            for ch, start, stop in ((pair[0], 0, cut), (pair[1], cut, advance)):
                width, height, _, y, _, rows = self.glyph(ch)
                for r, row in enumerate(rows):
                    for x in range(stop - start):
                        # Average the source interval, with fractional edge coverage.
                        span = stop - start
                        value = round(sum(row[s // span] for s in range(x * width, (x+1) * width)) / width)
                        p = (y + r) * advance + start + x
                        pixels[p // 2] |= value << (4 * (p % 2))
            struct.pack_into("<I", out, 0x44 + 4 * ord(char), len(out))
            out.extend(bytes((advance, 20, 0, 0, advance, 0, 0, 0)) + pixels)
        return bytes(out)

    def condensed(self, first, scale):
        """The printable ASCII glyphs squeezed to `scale` of their width, at code points first + (code - 0x20)."""
        out = bytearray(self.data)
        for code in range(0x21, 0x7F):
            glyph = self.glyph(chr(code))
            if self.table[first + code - 0x20]:
                raise ValueError(f"U+{first + code - 0x20:04X} is taken")
            w, h, x, y, adv, rows = glyph
            narrow = max(1, round(w * scale))
            pixels = bytearray((narrow * h + 1) // 2)
            for r, row in enumerate(rows):
                for c in range(narrow):
                    value = 0
                    for s in range(w):  # area average over the source interval
                        value += row[s] * max(0, min((c + 1) * w, (s + 1) * narrow) - max(c * w, s * narrow))
                    p = r * narrow + c
                    pixels[p // 2] |= round(value / w) << (4 * (p % 2))
            out += bytes(-len(out) % 4)
            struct.pack_into("<I", out, 0x44 + 4 * (first + code - 0x20), len(out))
            out += bytes((narrow, h, round(x * scale), y, max(1, round(adv * scale)), 0, 0, 0)) + pixels
        struct.pack_into("<I", out, 0x44 + 4 * first, self.table[0x20])  # the space keeps its glyph
        return bytes(out)

    def render(self, text):
        img = Image.new("RGBA", (self.width(text) + 16, 24), (90, 90, 90, 255))
        pen = 0
        for ch in text:
            g = self.glyph(ch)
            if not g:
                continue
            w, h, x, y, adv, rows = g
            cell = Image.new("RGBA", (w, h))
            cell.putdata([self.palette[v] for row in rows for v in row])
            img.alpha_composite(cell, (pen + x, y))
            pen += adv
        return img


if __name__ == "__main__":
    Font().render(sys.argv[1]).save(sys.argv[2])
