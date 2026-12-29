"""Draw the app's private, static wallpaper and glass panels at the current scale."""
from functools import lru_cache
from math import exp, sin, pi

from PIL import Image, ImageDraw, ImageFilter, ImageColor

LANCZOS = getattr(Image, "Resampling", Image).LANCZOS


def mix(a, b, portion):
    return tuple(round(x + (y - x) * portion) for x, y in zip(a, b))


def tint(a, b, ratio):
    return "#%02x%02x%02x" % mix(ImageColor.getrgb(a), ImageColor.getrgb(b), ratio)


def sail(size):
    icon = Image.new("RGBA", (144, 144))
    pen = ImageDraw.Draw(icon)
    pen.rounded_rectangle((1, 1, 143, 143), 39, fill="#2566ef", outline="#91c8ff", width=3)
    pen.polygon([(18, 94), (68, 26), (60, 86)], "#a6edff")
    pen.polygon([(70, 86), (74, 18), (99, 78)], "white")
    pen.polygon([(104, 78), (112, 46), (124, 74)], "#ffcb7d")
    pen.polygon([(20, 102), (124, 80), (106, 99), (38, 114)], "white")
    pen.line([(33, 120), (51, 121), (95, 112), (113, 112)], "#a2f0ff", width=4)
    return icon.resize((size, size), LANCZOS)


@lru_cache(maxsize=3)
def gradient(dark, hero):
    palette = (("#1468db", "#473fcf", "#15caff", "#4ba0fc", "#a7afff") if hero else
               ("#071630", "#24175a", "#0071a2", "#3658df", "#7344be") if dark else
               ("#b6daff", "#e7c6ff", "#89fcff", "#5a86ff", "#b689ff"))
    start, end, aqua, blue, purple = map(ImageColor.getrgb, palette)
    w, h = 196, 124
    image = Image.new("RGB", (w, h))
    pixels = []
    for j in range(h):
        y = j / h
        for i in range(w):
            x = i / w
            col = mix(start, end, (x * 1.2 + y * .7) / 1.9)
            col = mix(col, aqua, .68 * exp(-((x-.32)**2*14 + y*y*7)))
            col = mix(col, purple, .55 * exp(-((x-.94)**2*12 + (y-.25)**2*10)))
            d = y - (.45 + .24*sin(4.5*x - .7))
            col = mix(col, blue, .65 * exp(-10*d*d))
            pixels.append(col)
    image.putdata(pixels)
    return image


def painting(w, h, dark, hero=False):
    base = gradient(dark, hero).resize((w, h), LANCZOS)
    draw = ImageDraw.Draw(base, "RGBA")
    for layer in range(8):
        pts = []
        for i in range(121):
            x = i / 120
            y = (.54 + .24*sin(5*x + layer*.19) + layer*.029 if hero else
                 .28 + .36*sin(4.55*x-.4 + layer*.05) + layer*.062)
            pts.append((int(x*w), int(h*y)))
        if layer in (0, 2, 5, 7):
            col = [(44, 164, 252, 70), (31, 54, 210, 70), (120, 204, 252, 60),
                   (107, 105, 223, 66)][[0, 2, 5, 7].index(layer)]
            draw.polygon(pts + [(w, h), (0, h)], col)
        draw.line(pts, (202, 251, 255, 92 if hero else 68), width=max(1, h//480))
    if hero:
        for i in (0, .1, .2):
            draw.ellipse((int((.52+i)*w), -h, int((1.25+i)*w), int(h*.65)), outline=(214, 251, 255, 52), width=2)
    return base


def backdrop(width, height, dark, clarity, panels):
    """Sample only the app wallpaper. No system transparency or screen capture."""
    wallpaper = painting(width, height, dark)
    frost = wallpaper.filter(ImageFilter.GaussianBlur(max(4, height/53)))
    shadow = Image.new("L", (width, height))
    pen = ImageDraw.Draw(shadow)
    for x, y, w, h, radius, role in panels:
        pen.rounded_rectangle((x, y+5, x+w-1, y+h+5), radius, fill=52 if dark else 33)
    base = Image.composite(Image.new("RGB", wallpaper.size, "#061030"), wallpaper,
                           shadow.filter(ImageFilter.GaussianBlur(6)))
    for x, y, w, h, radius, role in panels:
        mask = Image.new("L", (w, h))
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, w-1, h-1), radius, fill=255)
        if role == "hero":
            layer = painting(w, h, dark, True)
        else:
            dx, dy = round(.045*w), round(.045*h)
            layer = frost.crop((x+dx, y+dy, x+w-dx, y+h-dy)).resize((w, h), LANCZOS)
            opacity = 1 - clarity * (.0049 if dark else .0058)
            if role == "rail":
                opacity -= .06
            elif role == "bar":
                opacity = min(1, opacity+.11)
            layer = Image.blend(layer, Image.new("RGB", layer.size, "#182341" if dark else "#fcfdff"), opacity)
            pen = ImageDraw.Draw(layer, "RGBA")
            for j in range(h):
                alpha = round((12 if dark else 34) * (1-j/h)**3)
                pen.line((0, j, w, j), (167 if dark else 255, 221 if dark else 255, 255, alpha))
        pen = ImageDraw.Draw(layer, "RGBA")
        pen.rounded_rectangle((0, 0, w-1, h-1), radius,
                              outline=(208, 229, 255, 103) if dark or role == "hero" else (255, 255, 255, 245), width=2)
        pen.rounded_rectangle((3, 3, w-4, h-4), radius-3,
                              outline=(219, 241, 255, 35) if dark else (255, 255, 255, 77), width=2)
        base.paste(layer, (x, y), mask)
    return base
