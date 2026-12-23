#!/usr/bin/env python3
"""Valida integridade do pacote de release, XMLs iOS/Android, ícones, backup e scripts nativos."""
import os
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def check(cond, msg):
    if not cond:
        print("FAIL:", msg)
        sys.exit(1)
    print("PASS:", msg)


def main():
    # 1. Required files present
    req_files = [
        ".env.example",
        "backend/.env.example",
        "Dockerfile",
        "docker-compose.yml",
        "deploy/Caddyfile",
        "capacitor.config.ts",
        "package.json",
        ".github/workflows/ci-cd.yml",
        "scripts/prepare_native_projects.py",
        "scripts/backup_sqlite.py",
        "tests/run_all_tests.py",
        "tests/e2e_playwright.mjs",
        "docs/PUBLISHING_AND_CI_GUIDE.md",
        "mobile/android/build.gradle.template",
        "mobile/android/AndroidManifest.xml.template",
        "mobile/ios/Info.plist.template",
        "mobile/ios/PrivacyInfo.xcprivacy",
    ]
    for rf in req_files:
        check(os.path.isfile(os.path.join(ROOT, rf)), f"Arquivo presente: {rf}")

    # 2. Validate XML well-formedness for AndroidManifest, Info.plist, PrivacyInfo.xcprivacy
    for xf in [
        "mobile/android/AndroidManifest.xml.template",
        "mobile/ios/Info.plist.template",
        "mobile/ios/PrivacyInfo.xcprivacy",
    ]:
        ET.parse(os.path.join(ROOT, xf))
        print("PASS: XML válido:", xf)

    # 3. Validate App Store 1024x1024 icon (RGB, no alpha), Play Store 512x512 icon, Feature Graphic & screenshots
    im_ios = Image.open(os.path.join(ROOT, "store-assets/icons/app-store-icon-1024.png"))
    check(im_ios.size == (1024, 1024) and im_ios.mode == "RGB", f"Ícone App Store 1024x1024 RGB sem alfa ({im_ios.size}, {im_ios.mode})")
    im_and = Image.open(os.path.join(ROOT, "store-assets/icons/play-store-icon-512.png"))
    check(im_and.size == (512, 512), f"Ícone Play Store 512x512 ({im_and.size})")
    fg_path = os.path.join(ROOT, "store-assets/play-store/feature-graphic-1024x500.png")
    check(os.path.isfile(fg_path), "Feature Graphic Play Store presente (1024x500)")
    im_fg = Image.open(fg_path)
    check(im_fg.size == (1024, 500) and im_fg.mode == "RGB", f"Feature Graphic Play Store 1024x500 RGB ({im_fg.size}, {im_fg.mode})")

    # 4. Validate .env.example has all required keys and NO hardcoded real secrets
    env_txt = open(os.path.join(ROOT, ".env.example"), encoding="utf-8").read()
    for key in ["VERBUM_SESSION_SECRET=", "SMTP_HOST=", "SMTP_PASSWORD=", "ANDROID_KEYSTORE_PASSWORD=", "APPLE_TEAM_ID="]:
        check(key in env_txt, f".env.example contém {key}")
        m = re.search(rf"^{re.escape(key)}(.+)$", env_txt, re.M)
        check(m is None, f".env.example mantém {key} vazio (sem credencial real)")

    # 5. Validate CI workflow contains real Android AAB, iOS IPA, Emulator and Simulator jobs
    wf_txt = open(os.path.join(ROOT, ".github/workflows/ci-cd.yml"), encoding="utf-8").read()
    for token in ["bundleRelease", "xcodebuild archive", "-exportArchive", "android-emulator-runner", "iphonesimulator", "ANDROID_KEYSTORE_BASE64", "APPLE_CERTIFICATE_BASE64"]:
        check(token in wf_txt, f"Workflow CI/CD contém: {token}")

    # 6. Dry-run test of scripts/prepare_native_projects.py against simulated Capacitor android/ & ios/ trees
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "android/app/src/main/res"), exist_ok=True)
        with open(os.path.join(td, "android/app/build.gradle"), "w") as f:
            f.write("android { compileSdk = 36 }\n")
        os.makedirs(os.path.join(td, "ios/App/App/Assets.xcassets"), exist_ok=True)
        r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts/prepare_native_projects.py"), "all", td], capture_output=True, text=True)
        check(r.returncode == 0, f"prepare_native_projects.py dry-run ok: {r.stdout.strip()}")
        check(os.path.isfile(os.path.join(td, "android/app/verbum-release-signing.gradle")), "Android signing gradle injetado")
        check(os.path.isfile(os.path.join(td, "android/app/src/main/res/mipmap-xxxhdpi/ic_launcher_foreground.png")), "Ícone adaptativo Android gerado")
        check(os.path.isfile(os.path.join(td, "android/app/src/main/res/values/ic_launcher_background.xml")), "Background adaptativo Android configurado")
        check(os.path.isfile(os.path.join(td, "ios/App/App/PrivacyInfo.xcprivacy")), "iOS PrivacyInfo.xcprivacy injetado")

    # 7. Real test of scripts/backup_sqlite.py
    with tempfile.TemporaryDirectory() as td:
        env = os.environ.copy()
        env["VERBUM_DB_PATH"] = os.path.join(td, "prod.db")
        env["VERBUM_BACKUP_DIR"] = os.path.join(td, "backups")
        r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts/backup_sqlite.py")], capture_output=True, text=True, env=env)
        check(r.returncode == 0 and "BACKUP_CREATED:" in r.stdout, f"backup_sqlite.py executado com sucesso: {r.stdout.strip()}")

    print("ALL_RELEASE_VALIDATIONS_PASSED")


if __name__ == "__main__":
    main()
