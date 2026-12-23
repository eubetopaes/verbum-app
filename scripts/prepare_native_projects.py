#!/usr/bin/env python3
"""Aplica ícones (incluindo adaptativos), splash screens, targetSdk 36, assinatura, hardening de manifesto e PrivacyInfo nos projetos Capacitor."""
import os
import re
import shutil
import sys

try:
    from PIL import Image
except ImportError:
    Image = None

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAVY_BG_HEX = "#081629"
NAVY_BG_RGB = (8, 22, 41)


def _write_adaptive_foreground(src_512: str, dst_path: str, canvas_px: int):
    if Image is None or not os.path.isfile(src_512):
        shutil.copy2(src_512, dst_path)
        return
    im = Image.open(src_512).convert("RGBA")
    # Usa a cor real do canto superior esquerdo do ícone para transição perfeita
    bg_rgb = im.getpixel((4, 4))[:3]
    canvas = Image.new("RGBA", (canvas_px, canvas_px), bg_rgb + (255,))
    # Zona segura de ícone adaptativo Android: ~66% central (72dp de 108dp)
    inner = int(round(canvas_px * 0.72))
    resized = im.resize((inner, inner), Image.Resampling.LANCZOS)
    offset = (canvas_px - inner) // 2
    canvas.paste(resized, (offset, offset), resized)
    canvas.save(dst_path, "PNG")


def _harden_android_manifest(manifest_path: str):
    if not os.path.isfile(manifest_path):
        return
    txt = open(manifest_path, encoding="utf-8").read()
    if 'android:allowBackup="true"' in txt:
        txt = txt.replace('android:allowBackup="true"', 'android:allowBackup="false"')
    elif 'android:allowBackup=' not in txt:
        txt = txt.replace("<application", '<application\n        android:allowBackup="false"', 1)
    if 'android:usesCleartextTraffic=' not in txt:
        txt = txt.replace("<application", '<application\n        android:usesCleartextTraffic="false"', 1)
    if 'android.permission.ACCESS_NETWORK_STATE' not in txt:
        txt = txt.replace(
            '<uses-permission android:name="android.permission.INTERNET" />',
            '<uses-permission android:name="android.permission.INTERNET" />\n    <uses-permission android:name="android.permission.ACCESS_NETWORK_STATE" />',
        )
    with open(manifest_path, "w", encoding="utf-8") as f:
        f.write(txt)


def prepare_android(android_dir: str):
    app_dir = os.path.join(android_dir, "app")
    if not os.path.isdir(app_dir):
        print(f"[ANDROID] Diretório não encontrado ({app_dir}); pulando.")
        return False

    res_dir = os.path.join(app_dir, "src", "main", "res")
    icon_map = {
        "mipmap-mdpi": ("android-mdpi-48.png", 108),
        "mipmap-hdpi": ("android-hdpi-72.png", 162),
        "mipmap-xhdpi": ("android-xhdpi-96.png", 216),
        "mipmap-xxhdpi": ("android-xxhdpi-144.png", 324),
        "mipmap-xxxhdpi": ("android-xxxhdpi-192.png", 432),
    }
    src_512 = os.path.join(ROOT, "store-assets", "icons", "play-store-icon-512.png")
    bg_hex = NAVY_BG_HEX
    if Image is not None and os.path.isfile(src_512):
        r, g, b = Image.open(src_512).convert("RGB").getpixel((4, 4))
        bg_hex = f"#{r:02X}{g:02X}{b:02X}"

    for folder, (src_name, fg_px) in icon_map.items():
        dst_dir = os.path.join(res_dir, folder)
        os.makedirs(dst_dir, exist_ok=True)
        src = os.path.join(ROOT, "store-assets", "icons", src_name)
        shutil.copy2(src, os.path.join(dst_dir, "ic_launcher.png"))
        shutil.copy2(src, os.path.join(dst_dir, "ic_launcher_round.png"))
        _write_adaptive_foreground(src_512, os.path.join(dst_dir, "ic_launcher_foreground.png"), fg_px)

    # Atualiza cor de fundo do ícone adaptativo para o azul-marinho do VERBUM
    values_dir = os.path.join(res_dir, "values")
    os.makedirs(values_dir, exist_ok=True)
    bg_xml = os.path.join(values_dir, "ic_launcher_background.xml")
    with open(bg_xml, "w", encoding="utf-8") as f:
        f.write(
            '<?xml version="1.0" encoding="utf-8"?>\n'
            "<resources>\n"
            f'    <color name="ic_launcher_background">{bg_hex}</color>\n'
            "</resources>\n"
        )

    # Usa um único drawable/splash.png e remove duplicatas padrão do Capacitor (reduz ~12 MB no .aab)
    splash_src = os.path.join(ROOT, "store-assets", "splash", "android-splash-1080x1920.png")
    drawable_dir = os.path.join(res_dir, "drawable")
    os.makedirs(drawable_dir, exist_ok=True)
    shutil.copy2(splash_src, os.path.join(drawable_dir, "splash.png"))
    if os.path.isdir(res_dir):
        for entry in os.listdir(res_dir):
            if entry.startswith("drawable-port-") or entry.startswith("drawable-land-"):
                target_splash = os.path.join(res_dir, entry, "splash.png")
                if os.path.isfile(target_splash):
                    os.remove(target_splash)

    # Endurece AndroidManifest.xml (sem backup em nuvem, sem tráfego HTTP em texto claro)
    _harden_android_manifest(os.path.join(app_dir, "src", "main", "AndroidManifest.xml"))

    gradle_path = os.path.join(app_dir, "build.gradle")
    if os.path.isfile(gradle_path):
        txt = open(gradle_path, encoding="utf-8").read()
        signing_snippet = open(os.path.join(ROOT, "mobile", "android", "build.gradle.template"), encoding="utf-8").read()
        with open(os.path.join(app_dir, "verbum-release-signing.gradle"), "w", encoding="utf-8") as f:
            f.write(signing_snippet)
        if "apply from: 'verbum-release-signing.gradle'" not in txt:
            with open(gradle_path, "a", encoding="utf-8") as f:
                f.write("\napply from: 'verbum-release-signing.gradle'\n")
    print("[ANDROID] Ícones (incluindo adaptativo), splash, manifesto e release (API 36) aplicados com sucesso.")
    return True


def prepare_ios(ios_dir: str):
    app_dir = os.path.join(ios_dir, "App", "App")
    if not os.path.isdir(app_dir):
        print(f"[IOS] Diretório não encontrado ({app_dir}); pulando.")
        return False

    shutil.copy2(
        os.path.join(ROOT, "mobile", "ios", "PrivacyInfo.xcprivacy"),
        os.path.join(app_dir, "PrivacyInfo.xcprivacy"),
    )
    icon_dst = os.path.join(app_dir, "Assets.xcassets", "AppIcon.appiconset")
    os.makedirs(icon_dst, exist_ok=True)
    shutil.copy2(
        os.path.join(ROOT, "store-assets", "icons", "app-store-icon-1024.png"),
        os.path.join(icon_dst, "AppIcon-512@2x.png"),
    )
    splash_dst = os.path.join(app_dir, "Assets.xcassets", "Splash.imageset")
    os.makedirs(splash_dst, exist_ok=True)
    shutil.copy2(
        os.path.join(ROOT, "store-assets", "splash", "ios-splash-1290x2796.png"),
        os.path.join(splash_dst, "splash-2732x2732.png"),
    )
    print("[IOS] PrivacyInfo.xcprivacy, ícone 1024x1024 e splash aplicados com sucesso.")
    return True


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "all"
    base_dir = sys.argv[2] if len(sys.argv) > 2 else ROOT
    if target in ("android", "all"):
        prepare_android(os.path.join(base_dir, "android"))
    if target in ("ios", "all"):
        prepare_ios(os.path.join(base_dir, "ios"))
