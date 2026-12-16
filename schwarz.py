#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Black background and white text for Nokia's own MeeGo Touch apps.

Builds the theme "blanco-schwarz" on the phone from the stylesheets that
are installed there, so nothing of Nokia's theme is redistributed:

    python schwarz.py [--out /usr/share/themes/blanco-schwarz]

The theme inherits blanco and only adds one stylesheet per Nokia app
(meegotouch/<app>/style/<app>.css). MeeGo Touch appends an application's
stylesheet after all library stylesheets, so the rules in it win for that
application only; every other app (third-party, QML, your own) looks
exactly as with blanco.

Each generated stylesheet repeats every rule of the libraries and of the
app itself that sets a light background, dark text or a light background
image, with:
  * page and other light backgrounds -> #000000
  * primary text (COLOR_FOREGROUND and dark literal colours) -> #ffffff
  * secondary text (COLOR_SECONDARY_FOREGROUND, any grey) -> #ffffff
    (placeholder and disabled text keep their grey)
  * background images that have an "-inverted" twin in the theme -> the twin
Coloured accents, warnings and links stay as they are.

Python 2.6 (the N9's python), no third-party modules.
"""
import os
import re
import sys

THEMES = os.environ.get("THEMES", "/usr/share/themes")
CHAIN = ["base", "blanco"]                  # inheritance, bottom first
NAME = "blanco-schwarz"

WHITE = "#ffffff"
LIGHT = WHITE                               # secondary text: white too (user choice)
BLACK = "#000000"

# Application assemblies = the name an app passes to MApplication, which is
# the directory name of its stylesheet in the theme (binary names added
# where they differ, an extra file does no harm).
APPS = [
    "accounts-ui",                  # Accounts
    "calc",                         # Calculator
    "organiser",                    # Calendar
    "call-history",                 # Phone
    "clock",                        # Clock
    "contacts",                     # Contacts
    "duicontrolpanel",              # Settings (applets are libraries)
    "mail", "fenix",                # Mail
    "messaging-ui",                 # Messaging
    "notes",                        # Notes
    "office-tools",                 # Documents
    "search",                       # Search
    "synchronization", "sync-ui",   # Sync
    "transfer-ui", "share-ui",      # Transfers, Share
    "userguide",                    # User guide
    "grob",                         # Browser (its chrome, not web pages)
    "package-manager-ui",           # Installer
    "certificate_install",
    "signon-ui",
    "backup",
]

# Light images without an "-inverted" twin that sit behind text which is
# white now: written as darker copies into the theme (same name, same path),
# which then wins over blanco's. Factor scales every RGB channel.
DARKEN = [
    ("messaging-ui", "meegotouch-messaging-conversation-bubble-outgoing%d-%s" % (n, st), 0.22)
    for n in (1, 2, 3) for st in ("normal", "pressed")
]

# Image folders that only Nokia's apps use. Grey images in them are inverted
# (light areas -> dark, dark lines and glyphs -> light) when they have no
# "-inverted" twin: the calendar's month grid and week view, headers, the
# clock and calculator graphics ... Coloured images stay as they are.
INVERT_DIRS = [
    "accounts-ui", "calc", "calendar", "clock", "contacts", "fenix",
    "messaging-ui", "notes", "search", "synchronization-ui",
]

# Global colour constants and what they become.
CONST_MAP = {
    "$COLOR_FOREGROUND": WHITE,
    "$COLOR_SECONDARY_FOREGROUND": LIGHT,
    "$COLOR_INVERTED_SECONDARY_FOREGROUND": LIGHT,
    "$COLOR_INFOLABEL": LIGHT,
    "$COLOR_BACKGROUND": BLACK,
    "$COLOR_BUTTON_FOREGROUND": WHITE,      # buttons get their inverted images
    "$COLOR_BUTTON_SECONDARY_FOREGROUND": LIGHT,
}


def read(path):
    f = open(path)
    try:
        return f.read()
    finally:
        f.close()


def global_constants():
    names = set()
    for level in CHAIN:
        p = os.path.join(THEMES, level, "meegotouch", "constants.ini")
        if os.path.exists(p):
            for line in read(p).splitlines():
                m = re.match(r"\s*([A-Za-z0-9_]+)\s*=", line)
                if m:
                    names.add("$" + m.group(1))
    return names


def theme_images():
    if os.environ.get("IMAGES"):                # test off the phone
        return set(read(os.environ["IMAGES"]).split())
    names = set()
    for level in CHAIN:
        top = os.path.join(THEMES, level, "meegotouch")
        for root, dirs, files in os.walk(top):
            if "images" not in root and "/svg" not in root:
                continue
            for f in files:
                names.add(os.path.splitext(f)[0])
    return names


COMMENT = re.compile(r"/\*.*?\*/", re.S)
LINE_COMMENT = re.compile(r"(^|\s)//[^\n]*")     # MeeGo CSS also takes // ...


def strip_comments(text):
    return LINE_COMMENT.sub(r"\1", COMMENT.sub("", text))


CONST_DEF = re.compile(r"@const\s+([A-Za-z0-9_]+)\s*:\s*([^;]+);")


def local_constants(files):
    """@const NAME: value; of a style directory (its files import each other)."""
    found = {}
    for f in files:
        for name, value in CONST_DEF.findall(strip_comments(read(f))):
            found.setdefault("$" + name, " ".join(value.split()))
    return found


def resolve(value, local):
    """Replace file-local constants by their value (our file cannot see them)."""
    for _ in range(3):
        refs = re.findall(r"\$[A-Za-z0-9_]+", value)
        hit = False
        for r in sorted(set(refs), key=len, reverse=True):
            if r in local:
                value = re.sub(re.escape(r) + r"(?![A-Za-z0-9_])", local[r], value)
                hit = True
        if not hit:
            break
    return value


def rules(text):
    """(selector, [(property, value)]) for every top-level block."""
    text = strip_comments(text)
    text = re.sub(r"@[a-z]+[^;{]*;", "", text)     # @import / @const lines
    out = []
    for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", text):
        sel = " ".join(m.group(1).split())
        decls = []
        for part in m.group(2).split(";"):
            if ":" not in part:
                continue
            k, v = part.split(":", 1)
            k = k.strip()
            v = " ".join(v.split())
            if k:
                decls.append((k, v))
        out.append((sel, decls))
    return out


def lum(hexcol):
    h = hexcol.lstrip("#")
    if len(h) != 6:
        return None, None
    r, g, b = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    l = 0.299 * r + 0.587 * g + 0.114 * b
    sat = max(r, g, b) - min(r, g, b)
    return l, sat


def map_literal(prop, value):
    """Dark text -> white/light grey, light backgrounds -> black."""
    m = re.match(r"^#[0-9A-Fa-f]{6}$", value)
    if not m:
        return None
    l, sat = lum(value)
    if sat > 0.15:                      # coloured: accent, warning, link
        return None
    if "background" in prop:
        return BLACK if l > 0.75 else None
    if "color" in prop:
        # placeholder and disabled text stay grey, so they still read as such
        if "prompt" in prop or "disabled" in prop:
            return None
        if l < 0.95:
            return WHITE
    return None


def inverted_twin(token, images):
    if token in images and "inverted" not in token:
        cands = []
        if "-background" in token:
            cands.append(token.replace("-background", "-inverted-background", 1))
            cands.append(token.replace("-background", "-background-inverted", 1))
        cands.append(token + "-inverted")
        for c in cands:
            if c in images:
                return c
    return None


def convert(sel, decls, consts, images, local=None):
    """The declarations of one rule that change, or []."""
    if "inverted" in sel.lower():
        return []
    changed = []
    for prop, value in decls:
        # file-local constants resolved first, but a rule is only taken over
        # when a colour or an image really changes: sizes and margins stay
        # with the libraries (1.3 copied hundreds of them, and Contacts and
        # Phone no longer opened)
        value = resolve(value, local or {})
        new = value
        for c, rep in CONST_MAP.items():
            if re.search(re.escape(c) + r"(?![A-Z_])", new):
                new = re.sub(re.escape(c) + r"(?![A-Z_])", rep, new)
        lit = map_literal(prop, new)
        if lit:
            new = lit
        if "image" in prop or prop.endswith("background"):
            parts = new.split(" ")
            for i, t in enumerate(parts):
                twin = inverted_twin(t, images)
                if twin:
                    parts[i] = twin
            new = " ".join(parts)
        if new == value:
            continue
        # every remaining constant must be a global one, or the parser of
        # this file would not know it
        refs = re.findall(r"\$[A-Z0-9_]+", new)
        if [r for r in refs if r not in consts]:
            continue
        changed.append((prop, new))
    return changed


def library_dirs():
    found = []
    for level in CHAIN:
        top = os.path.join(THEMES, level, "meegotouch")
        if not os.path.isdir(top):
            continue
        for d in sorted(os.listdir(top)):
            if d.startswith("lib") and os.path.isdir(os.path.join(top, d, "style")):
                found.append(os.path.join(top, d, "style"))
    return found


def css_files(styledir):
    out = []
    for root, dirs, files in os.walk(styledir):
        dirs.sort()
        for f in sorted(files):
            if f.endswith(".css"):
                out.append(os.path.join(root, f))
    return out


def darken_images(out):
    """Darker copies of the DARKEN images (needs PySide, as on the N9)."""
    try:
        from PySide.QtGui import QImage, qRgba, qRed, qGreen, qBlue, qAlpha
    except ImportError:
        print("PySide missing: own message bubbles stay light")
        return
    done = 0
    for sub, name, factor in DARKEN:
        src = None
        for level in reversed(CHAIN):
            p = os.path.join(THEMES, level, "meegotouch", "images", sub, name + ".png")
            if os.path.exists(p):
                src = p
                break
        if not src:
            continue
        im = QImage(src).convertToFormat(QImage.Format_ARGB32)
        for y in range(im.height()):
            for x in range(im.width()):
                c = im.pixel(x, y)
                im.setPixel(x, y, qRgba(int(qRed(c) * factor), int(qGreen(c) * factor),
                                        int(qBlue(c) * factor), qAlpha(c)))
        target = os.path.join(out, "meegotouch", "images", sub)
        if not os.path.isdir(target):
            os.makedirs(target)
        im.save(os.path.join(target, name + ".png"))
        done += 1
    print("darkened images: %d" % done)


def invert_grey_images(out, images, darkened):
    """Inverted copies of the grey images in INVERT_DIRS (PySide)."""
    try:
        from PySide.QtGui import QImage, qRed, qGreen, qBlue, qAlpha
    except ImportError:
        print("PySide missing: app images stay light")
        return
    done = 0
    for d in INVERT_DIRS:
        for level in CHAIN:                       # blanco last, it wins
            top = os.path.join(THEMES, level, "meegotouch", "images", d)
            if not os.path.isdir(top):
                continue
            for root, dirs, files in os.walk(top):
                for f in files:
                    name, ext = os.path.splitext(f)
                    if ext != ".png" or "inverted" in name or "mask" in name or name in darkened:
                        continue
                    if inverted_twin(name, images):
                        continue                  # the CSS swaps to the twin
                    im = QImage(os.path.join(root, f))
                    if im.isNull():
                        continue
                    im = im.convertToFormat(QImage.Format_ARGB32)
                    w, h = im.width(), im.height()
                    step = max(1, int((w * h / 2000.0) ** 0.5))
                    n = opaque = 0
                    lum_sum = sat_sum = 0.0
                    for y in range(0, h, step):
                        for x in range(0, w, step):
                            c = im.pixel(x, y)
                            n += 1
                            if qAlpha(c) < 128:
                                continue
                            opaque += 1
                            r, g, b = qRed(c), qGreen(c), qBlue(c)
                            lum_sum += (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
                            sat_sum += (max(r, g, b) - min(r, g, b)) / 255.0
                    if not opaque:
                        continue
                    lum = lum_sum / opaque
                    sat = sat_sum / opaque
                    cover = opaque / float(n)
                    light_area = lum > 0.5
                    dark_glyph = lum < 0.35 and cover < 0.5
                    if sat > 0.08 or not (light_area or dark_glyph):
                        continue
                    im.invertPixels(QImage.InvertRgb)
                    rel = os.path.relpath(root, os.path.join(THEMES, level, "meegotouch", "images"))
                    target = os.path.join(out, "meegotouch", "images", rel)
                    if not os.path.isdir(target):
                        os.makedirs(target)
                    im.save(os.path.join(target, f))
                    done += 1
    print("inverted images: %d" % done)


def block(sel, decls):
    body = "".join("    %s: %s;\n" % (k, v) for k, v in decls)
    return "%s {\n%s}\n" % (sel, body)


def main():
    out = os.path.join(THEMES, NAME)
    if "--out" in sys.argv:
        out = sys.argv[sys.argv.index("--out") + 1]
    consts = global_constants()
    images = theme_images()

    lib_rules = []
    for d in library_dirs():
        files = css_files(d)
        local = local_constants(files)
        for f in files:
            for sel, decls in rules(read(f)):
                ch = convert(sel, decls, consts, images, local)
                if ch:
                    lib_rules.append(block(sel, ch))
    print("library rules changed: %d" % len(lib_rules))

    if not os.path.isdir(out):
        os.makedirs(out)
    idx = open(os.path.join(out, "index.theme"), "w")
    idx.write("[Desktop Entry]\nType=X-MeeGoTouch-Metatheme\nName=Blanco schwarz\n"
              "Encoding=UTF-8\n\n[X-MeeGoTouch-Metatheme]\nX-Inherits=blanco\n"
              "X-Icon=\"icon-l-meegotouchtheme-blanco\"\nX-Visible=true\n")
    idx.close()

    darken_images(out)
    invert_grey_images(out, images, set(n for _, n, _ in DARKEN))

    for app in APPS:
        own = []
        for level in CHAIN:
            d = os.path.join(THEMES, level, "meegotouch", app, "style")
            if os.path.isdir(d):
                files = css_files(d)
                local = local_constants(files)
                for f in files:
                    for sel, decls in rules(read(f)):
                        ch = convert(sel, decls, consts, images, local)
                        if ch:
                            own.append(block(sel, ch))
        target = os.path.join(out, "meegotouch", app, "style")
        if not os.path.isdir(target):
            os.makedirs(target)
        f = open(os.path.join(target, app + ".css"), "w")
        f.write("/* generated by schwarz.py: black background, white text */\n")
        f.write("".join(lib_rules))
        f.write("/* the app's own rules */\n")
        f.write("".join(own))
        f.close()
        print("%-22s %d own rules" % (app, len(own)))


if __name__ == "__main__":
    main()
