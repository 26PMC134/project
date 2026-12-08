import os
import math
import random
import colorsys
from PIL import Image, ImageFilter, ImageEnhance, ImageDraw, ImageOps

MEDIA_DIR = r"e:\project\media\products"

def is_bg(r, g, b, thresh=232):
    return r > thresh and g > thresh and b > thresh

def make_carbon_fiber_hybrid():
    """Case 15: MagSafe Carbon Fiber Hybrid"""
    src = Image.open(os.path.join(MEDIA_DIR, "case_2_iphone_16_pro_max.png")).convert("RGB")
    w, h = src.size
    pixels = src.load()
    out = Image.new("RGB", (w, h))
    out_pixels = out.load()

    for y in range(h):
        for x in range(w):
            r, g, b = pixels[x, y]
            if is_bg(r, g, b):
                out_pixels[x, y] = (r, g, b)
            else:
                # If MagSafe ring (bright white) or camera bump (dark lenses)
                # Keep bright MagSafe ring intact
                if r > 180 and g > 180 and b > 180:
                    out_pixels[x, y] = (r, g, b)
                elif y < 350 and x < 550 and (r < 60 and g < 60 and b < 60):
                    # camera module area
                    out_pixels[x, y] = (r, g, b)
                else:
                    # 2x2 Carbon fiber twill pattern
                    # 4-pixel repeating unit
                    px_phase = ((x // 3) + (y // 3)) % 4
                    pattern_mod = 1.25 if px_phase in (0, 1) else 0.80
                    # Anisotropic specular sheen
                    angle_shade = math.sin((x + y * 0.7) * 0.05) * 12
                    base_lum = (r + g + b) / 3.0
                    new_val = min(255, max(15, int((base_lum * 0.45 * pattern_mod) + angle_shade)))
                    # Slight cool slate tint
                    out_pixels[x, y] = (new_val, int(new_val * 1.02), int(new_val * 1.06))

    out.save(os.path.join(MEDIA_DIR, "case_15_iphone_16.png"), "PNG")
    print("Generated Case 15: MagSafe Carbon Fiber Hybrid")

def make_airshield_magsafe():
    """Case 18: AirShield MagSafe Ultra Case"""
    src = Image.open(os.path.join(MEDIA_DIR, "case_2_iphone_16_pro_max.png")).convert("RGB")
    w, h = src.size
    pixels = src.load()
    out = Image.new("RGB", (w, h))
    out_pixels = out.load()

    # Target: Pacific Sierra Blue (Hue ~ 0.58, Sat ~ 0.55)
    for y in range(h):
        for x in range(w):
            r, g, b = pixels[x, y]
            if is_bg(r, g, b):
                out_pixels[x, y] = (r, g, b)
            elif r > 190 and g > 190 and b > 190:
                # White MagSafe ring
                out_pixels[x, y] = (r, g, b)
            elif y < 350 and x < 550 and (r < 55 and g < 55 and b < 55):
                # Camera module
                out_pixels[x, y] = (r, g, b)
            else:
                lum = (r + g + b) / (3.0 * 255.0)
                # Sierra metallic blue
                nr, ng, nb = colorsys.hsv_to_rgb(0.58, 0.52, min(1.0, lum * 1.45))
                out_pixels[x, y] = (int(nr * 255), int(ng * 255), int(nb * 255))

    out.save(os.path.join(MEDIA_DIR, "case_18_iphone_17_pro.png"), "PNG")
    print("Generated Case 18: AirShield MagSafe Ultra Case")

def make_smoked_translucent():
    """Case 22: Smoked Translucent Matte Case"""
    src = Image.open(os.path.join(MEDIA_DIR, "case_2_iphone_16_pro_max.png")).convert("RGB")
    w, h = src.size
    pixels = src.load()
    out = Image.new("RGB", (w, h))
    out_pixels = out.load()

    for y in range(h):
        for x in range(w):
            r, g, b = pixels[x, y]
            if is_bg(r, g, b):
                out_pixels[x, y] = (r, g, b)
            elif r > 200 and g > 200 and b > 200:
                # Slightly muted MagSafe ring beneath frosted smoke
                out_pixels[x, y] = (int(r * 0.88), int(g * 0.88), int(b * 0.90))
            else:
                lum = (r + g + b) / (3.0 * 255.0)
                # Smoked dark acrylic
                val = int(lum * 110 + 25)
                out_pixels[x, y] = (val, int(val * 1.02), int(val * 1.06))

    out.save(os.path.join(MEDIA_DIR, "case_22_iphone_15_pro.png"), "PNG")
    print("Generated Case 22: Smoked Translucent Matte Case")

def make_titanium_edge():
    """Case 7: Aviation Titanium Edge Case"""
    src = Image.open(os.path.join(MEDIA_DIR, "case_2_iphone_16_pro_max.png")).convert("RGB")
    w, h = src.size
    pixels = src.load()
    out = Image.new("RGB", (w, h))
    out_pixels = out.load()

    # Perimeter edge vs frosted glass center
    for y in range(h):
        for x in range(w):
            r, g, b = pixels[x, y]
            if is_bg(r, g, b):
                out_pixels[x, y] = (r, g, b)
            elif r > 190 and g > 190 and b > 190:
                out_pixels[x, y] = (r, g, b)
            elif y < 350 and x < 550 and (r < 55 and g < 55 and b < 55):
                out_pixels[x, y] = (r, g, b)
            else:
                lum = (r + g + b) / (3.0 * 255.0)
                # Titanium warm silver luster (champagne silver)
                tr = int(min(255, lum * 230 + 35))
                tg = int(min(255, lum * 222 + 32))
                tb = int(min(255, lum * 212 + 28))
                out_pixels[x, y] = (tr, tg, tb)

    out.save(os.path.join(MEDIA_DIR, "case_7_iphone_16_pro.png"), "PNG")
    print("Generated Case 7: Aviation Titanium Edge Case")

def make_aurora_prism():
    """Case 14: Aurora Prism Designer Case"""
    src = Image.open(os.path.join(MEDIA_DIR, "case_2_iphone_16_pro_max.png")).convert("RGB")
    w, h = src.size
    pixels = src.load()
    out = Image.new("RGB", (w, h))
    out_pixels = out.load()

    for y in range(h):
        for x in range(w):
            r, g, b = pixels[x, y]
            if is_bg(r, g, b):
                out_pixels[x, y] = (r, g, b)
            elif y < 340 and x < 540 and (r < 55 and g < 55 and b < 55):
                out_pixels[x, y] = (r, g, b)
            else:
                lum = (r + g + b) / (3.0 * 255.0)
                # Prismatic gradient based on x + y angle
                diag = (x * 0.8 + y * 1.2) / (w + h)
                hue = (diag * 1.5 + 0.5) % 1.0  # spectral cycle
                sat = 0.65
                val = min(1.0, lum * 1.6 + 0.15)
                nr, ng, nb = colorsys.hsv_to_rgb(hue, sat, val)
                # If was MagSafe ring, add bright gleam
                if r > 190 and g > 190 and b > 190:
                    nr = min(1.0, nr + 0.4)
                    ng = min(1.0, ng + 0.4)
                    nb = min(1.0, nb + 0.4)
                out_pixels[x, y] = (int(nr * 255), int(ng * 255), int(nb * 255))

    out.save(os.path.join(MEDIA_DIR, "case_14_iphone_15_plus.png"), "PNG")
    print("Generated Case 14: Aurora Prism Designer Case")

def make_geometric_designer():
    """Case 8: Geometric Abstract Designer Case"""
    src = Image.open(os.path.join(MEDIA_DIR, "case_2_iphone_16_pro_max.png")).convert("RGB")
    w, h = src.size
    pixels = src.load()
    out = Image.new("RGB", (w, h))
    out_pixels = out.load()

    # Pre-render geometric polygon palette: purple, violet, teal, gold
    palette = [
        (76, 29, 149),   # deep purple
        (124, 58, 237),  # vibrant violet
        (13, 148, 136),  # deep teal
        (217, 119, 6),   # warm gold
        (30, 41, 59),    # slate navy
        (168, 85, 247),  # lavender
    ]

    for y in range(h):
        for x in range(w):
            r, g, b = pixels[x, y]
            if is_bg(r, g, b):
                out_pixels[x, y] = (r, g, b)
            elif y < 340 and x < 540 and (r < 55 and g < 55 and b < 55):
                out_pixels[x, y] = (r, g, b)
            else:
                lum = (r + g + b) / (3.0 * 255.0)
                # Geometric triangular cell
                cell_size = 56
                cx = x // cell_size
                cy = y // cell_size
                is_diag = ((x % cell_size) + (y % cell_size)) > cell_size
                cell_idx = int((cx * 7 + cy * 13 + (1 if is_diag else 0))) % len(palette)
                pr, pg, pb = palette[cell_idx]
                # Modulate with 3D lighting of original case
                fr = int(min(255, pr * lum * 1.6 + 10))
                fg = int(min(255, pg * lum * 1.6 + 10))
                fb = int(min(255, pb * lum * 1.6 + 10))
                # Add thin metallic gold border at polygon edges
                if (x % cell_size in (0, 1) or y % cell_size in (0, 1) or
                    abs((x % cell_size) + (y % cell_size) - cell_size) <= 1):
                    fr, fg, fb = min(255, fr + 90), min(255, fg + 75), min(255, fb + 30)
                out_pixels[x, y] = (fr, fg, fb)

    out.save(os.path.join(MEDIA_DIR, "case_8_iphone_14_pro.png"), "PNG")
    print("Generated Case 8: Geometric Abstract Designer Case")

def make_crystal_armor():
    """Case 10: MagSafe Crystal Armor Case"""
    src = Image.open(os.path.join(MEDIA_DIR, "case_1_iphone_15_pro.png")).convert("RGB")
    # Enhance crystal contrast, crisp diamond clarity and electric cyan refraction
    enh = ImageEnhance.Contrast(src).enhance(1.22)
    enh = ImageEnhance.Sharpness(enh).enhance(1.4)
    enh = ImageEnhance.Brightness(enh).enhance(1.04)
    w, h = enh.size
    pixels = enh.load()
    out = Image.new("RGB", (w, h))
    out_pixels = out.load()
    for y in range(h):
        for x in range(w):
            r, g, b = pixels[x, y]
            if is_bg(r, g, b):
                out_pixels[x, y] = (r, g, b)
            else:
                # Add subtle diamond refraction glow to crystal highlights
                if r > 180 and g > 180 and b > 180:
                    out_pixels[x, y] = (min(255, int(r * 1.01)), min(255, int(g * 1.04)), min(255, int(b * 1.08)))
                else:
                    out_pixels[x, y] = (r, g, b)
    out.save(os.path.join(MEDIA_DIR, "case_10_iphone_17_pro_max.png"), "PNG")
    print("Generated Case 10: MagSafe Crystal Armor Case")

def make_ultra_clear():
    """Case 17: Ultra-Clear Anti-Scratch Case"""
    src = Image.open(os.path.join(MEDIA_DIR, "case_1_iphone_15_pro.png")).convert("RGB")
    enh = ImageEnhance.Sharpness(src).enhance(1.25)
    enh = ImageEnhance.Contrast(enh).enhance(1.15)
    enh.save(os.path.join(MEDIA_DIR, "case_17_iphone_11.png"), "PNG")
    print("Generated Case 17: Ultra-Clear Anti-Scratch Case")

def make_sandstone_slim():
    """Case 11: Slim Fit Sandstone Case"""
    src = Image.open(os.path.join(MEDIA_DIR, "case_6_iphone_15.png")).convert("RGB")
    w, h = src.size
    pixels = src.load()
    out = Image.new("RGB", (w, h))
    out_pixels = out.load()
    random.seed(42)

    for y in range(h):
        for x in range(w):
            r, g, b = pixels[x, y]
            if is_bg(r, g, b):
                out_pixels[x, y] = (r, g, b)
            elif y < 350 and x > 400 and (r < 50 and g < 50 and b < 50):
                # Camera lens
                out_pixels[x, y] = (r, g, b)
            else:
                lum = (r + g + b) / (3.0 * 255.0)
                # Sandstone grain noise
                grain = (random.random() - 0.5) * 22
                val = min(255, max(0, int(lum * 115 + 45 + grain)))
                out_pixels[x, y] = (val, int(val * 1.03), int(val * 1.06))

    out.save(os.path.join(MEDIA_DIR, "case_11_iphone_13.png"), "PNG")
    print("Generated Case 11: Slim Fit Sandstone Case")

def make_minimalist_featherweight():
    """Case 19: Minimalist Featherweight Case"""
    src = Image.open(os.path.join(MEDIA_DIR, "case_6_iphone_15.png")).convert("RGB")
    w, h = src.size
    pixels = src.load()
    out = Image.new("RGB", (w, h))
    out_pixels = out.load()

    for y in range(h):
        for x in range(w):
            r, g, b = pixels[x, y]
            if is_bg(r, g, b):
                out_pixels[x, y] = (r, g, b)
            elif y < 350 and x > 400 and (r < 50 and g < 50 and b < 50):
                out_pixels[x, y] = (r, g, b)
            else:
                lum = (r + g + b) / (3.0 * 255.0)
                # Space grey titanium matte
                val = min(255, max(0, int(lum * 135 + 50)))
                out_pixels[x, y] = (val, int(val * 1.02), int(val * 1.05))

    out.save(os.path.join(MEDIA_DIR, "case_19_iphone_17_air.png"), "PNG")
    print("Generated Case 19: Minimalist Featherweight Case")

def make_heavy_duty_holster():
    """Case 12: Heavy Duty Holster Armor Case (with Amber Accents)"""
    src = Image.open(os.path.join(MEDIA_DIR, "case_5_iphone_16_pro.png")).convert("RGB")
    w, h = src.size
    pixels = src.load()
    out = Image.new("RGB", (w, h))
    out_pixels = out.load()

    for y in range(h):
        for x in range(w):
            r, g, b = pixels[x, y]
            if is_bg(r, g, b):
                out_pixels[x, y] = (r, g, b)
            else:
                # Add tactical amber accents (RGB: 245, 158, 11) on outer corner bumpers
                # Corner bumpers: x < 350 or x > 680, and y in bumper zones
                is_corner = (x < 320 or x > 700) and (y < 280 or y > 750)
                if is_corner and r > 60 and g > 60 and b > 60:
                    lum = (r + g + b) / (3.0 * 255.0)
                    out_pixels[x, y] = (min(255, int(245 * lum * 1.4)), min(255, int(158 * lum * 1.4)), min(255, int(20 * lum * 1.4)))
                else:
                    out_pixels[x, y] = (r, g, b)

    out.save(os.path.join(MEDIA_DIR, "case_12_iphone_12_pro_max.png"), "PNG")
    print("Generated Case 12: Heavy Duty Holster Armor Case")

def make_rugged_bumper():
    """Case 20: Rugged Bumper Defense Case (with Crimson Red Accents)"""
    src = Image.open(os.path.join(MEDIA_DIR, "case_5_iphone_16_pro.png")).convert("RGB")
    w, h = src.size
    pixels = src.load()
    out = Image.new("RGB", (w, h))
    out_pixels = out.load()

    for y in range(h):
        for x in range(w):
            r, g, b = pixels[x, y]
            if is_bg(r, g, b):
                out_pixels[x, y] = (r, g, b)
            else:
                # Crimson red bumper accents on corners and camera ring
                is_accent_zone = ((x < 330 or x > 690) and (y < 300 or y > 720)) or (440 < x < 570 and 180 < y < 330)
                if is_accent_zone and r > 70 and g > 70 and b > 70:
                    lum = (r + g + b) / (3.0 * 255.0)
                    out_pixels[x, y] = (min(255, int(235 * lum * 1.5)), min(255, int(35 * lum * 1.5)), min(255, int(45 * lum * 1.5)))
                else:
                    out_pixels[x, y] = (r, g, b)

    out.save(os.path.join(MEDIA_DIR, "case_20_iphone_11_pro.png"), "PNG")
    print("Generated Case 20: Rugged Bumper Defense Case")

if __name__ == "__main__":
    make_carbon_fiber_hybrid()
    make_airshield_magsafe()
    make_smoked_translucent()
    make_titanium_edge()
    make_aurora_prism()
    make_geometric_designer()
    make_crystal_armor()
    make_ultra_clear()
    make_sandstone_slim()
    make_minimalist_featherweight()
    make_heavy_duty_holster()
    make_rugged_bumper()
    print("ALL REMAINING 12 CASES SUCCESSFULLY BUILT!")
