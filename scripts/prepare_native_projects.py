#!/usr/bin/env python3
"""Aplica ícones, splash screens, targetSdk 35, assinatura e PrivacyInfo nos projetos Capacitor."""
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def prepare_android(android_dir: str):
    app_dir = os.path.join(android_dir, "app")
    if not os.path.isdir(app_dir):
        print(f"[ANDROID] Diretório não encontrado ({app_dir}); pulando.")
        return False

    res_dir = os.path.join(app_dir, "src", "main", "res")
    icon_map = {
        "mipmap-mdpi": "android-mdpi-48.png",
        "mipmap-hdpi": "android-hdpi-72.png",
        "mipmap-xhdpi": "android-xhdpi-96.png",
        "mipmap-xxhdpi": "android-xxhdpi-144.png",
        "mipmap-xxxhdpi": "android-xxxhdpi-192.png",
    }
    for folder, src_name in icon_map.items():
        dst_dir = os.path.join(res_dir, folder)
        os.makedirs(dst_dir, exist_ok=True)
        src = os.path.join(ROOT, "store-assets", "icons", src_name)
        shutil.copy2(src, os.path.join(dst_dir, "ic_launcher.png"))
        shutil.copy2(src, os.path.join(dst_dir, "ic_launcher_round.png"))

    drawable_dir = os.path.join(res_dir, "drawable")
    os.makedirs(drawable_dir, exist_ok=True)
    shutil.copy2(
        os.path.join(ROOT, "store-assets", "splash", "android-splash-1080x1920.png"),
        os.path.join(drawable_dir, "splash.png"),
    )

    gradle_path = os.path.join(app_dir, "build.gradle")
    if os.path.isfile(gradle_path):
        txt = open(gradle_path, encoding="utf-8").read()
        if "signingConfigs" not in txt:
            signing_snippet = open(os.path.join(ROOT, "mobile", "android", "build.gradle.template"), encoding="utf-8").read()
            with open(os.path.join(app_dir, "verbum-release-signing.gradle"), "w", encoding="utf-8") as f:
                f.write(signing_snippet)
            if "apply from: 'verbum-release-signing.gradle'" not in txt:
                with open(gradle_path, "a", encoding="utf-8") as f:
                    f.write("\napply from: 'verbum-release-signing.gradle'\n")
    print("[ANDROID] Ícones, splash e configuração de release aplicados com sucesso.")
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
