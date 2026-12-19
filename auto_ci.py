import os
import sys
import argparse
import platform
import subprocess
from pathlib import Path

GAME_ID = "PCSG00129"
GAME_FILES_DIR = "files"
CPK_file = "DATA.CPK"

base_ci_dir = "CI"
original_dir = os.path.join(base_ci_dir, "Original")
addition_dir = os.path.join(original_dir, "addcont")
extract_dir = os.path.join(base_ci_dir, "Extract")
product_dir = os.path.join(base_ci_dir, "Product")

cpk_extract_dir = "extract_data"

patched_elf_file = "eboot/device/eboot_patched.elf"
output_eboot_file = os.path.join(product_dir, "app", GAME_ID, "eboot.bin")

Path(original_dir).mkdir(parents=True, exist_ok=True)
Path(extract_dir).mkdir(parents=True, exist_ok=True)
Path(
    os.path.join(
        product_dir, "app", GAME_ID, GAME_FILES_DIR
    )
).mkdir(parents=True, exist_ok=True)
for i in range(4):
    Path(
        os.path.join(
            product_dir, "addcont", GAME_ID, f"DR0{i + 1}000000000000", GAME_FILES_DIR
        )
    ).mkdir(parents=True, exist_ok=True)

extract_commands = [
    (
        f"Extract {CPK_file}...",
        [
            sys.executable, "cpk_tool.py", "extract",
            "-i", os.path.join(original_dir, CPK_file),
            "-o", os.path.join(extract_dir, cpk_extract_dir)
        ]
    ),
    (
        f"Extract DLC_01...",
        [
            sys.executable, "cpk_tool.py", "extract",
            "-i", os.path.join(addition_dir, "DR01000000000000", CPK_file),
            "-o", os.path.join(extract_dir, "extract_dlc01")
        ]
    ),
    (
        f"Extract DLC_02...",
        [
            sys.executable, "cpk_tool.py", "extract",
            "-i", os.path.join(addition_dir, "DR02000000000000", CPK_file),
            "-o", os.path.join(extract_dir, "extract_dlc02")
        ]
    ),
    (
        f"Extract DLC_03...",
        [
            sys.executable, "cpk_tool.py", "extract",
            "-i", os.path.join(addition_dir, "DR03000000000000", CPK_file),
            "-o", os.path.join(extract_dir, "extract_dlc03")
        ]
    ),
    (
        f"Extract DLC_04...",
        [
            sys.executable, "cpk_tool.py", "extract",
            "-i", os.path.join(addition_dir, "DR04000000000000", CPK_file),
            "-o", os.path.join(extract_dir, "extract_dlc04")
        ]
    ),
]

repack_commands = [
    (
        f"Rebuild png resources ...",
        [
            sys.executable, "repack_png_resources.py", "images/modified/png", os.path.join(extract_dir, cpk_extract_dir)
        ]
    ),
    (
        f"Rebuild dlc_01 png resources ...",
        [
            sys.executable, "repack_png_resources.py", "images/modified/dlc/01", os.path.join(extract_dir, "extract_dlc01")
        ]
    ),
    (
        f"Rebuild dlc_02 png resources ...",
        [
            sys.executable, "repack_png_resources.py", "images/modified/dlc/02", os.path.join(extract_dir, "extract_dlc02")
        ]
    ),
    (
        f"Rebuild dlc_03 png resources ...",
        [
            sys.executable, "repack_png_resources.py", "images/modified/dlc/03", os.path.join(extract_dir, "extract_dlc03")
        ]
    ),
    (
        f"Rebuild dlc_04 png resources ...",
        [
            sys.executable, "repack_png_resources.py", "images/modified/dlc/04", os.path.join(extract_dir, "extract_dlc04")
        ]
    ),
    (
        f"Rebuild fnt ...",
        [
            sys.executable, "override_fnt.py", os.path.join(extract_dir, cpk_extract_dir)
        ]
    ),
    (
        f"Rebuild ssb files ...",
        [
            sys.executable, "apply_translate_to_ssb.py",
            "scripts/ssb/origin/psv_ja", "scripts/ssb/parse/psv_ja",
            os.path.join(extract_dir, cpk_extract_dir),
            "scripts/ssb_translate_table.csv"
        ]
    ),
    (
        f"Rebuild dlc_01 ssb files ...",
        [
            sys.executable, "apply_translate_to_ssb.py",
            "scripts/dlc/origin/01", "scripts/dlc/parse/01",
            os.path.join(extract_dir, "extract_dlc01"),
            "scripts/dlc/merge/dlc_01.csv"
        ]
    ),
    (
        f"Rebuild dlc_02 ssb files ...",
        [
            sys.executable, "apply_translate_to_ssb.py",
            "scripts/dlc/origin/02", "scripts/dlc/parse/02",
            os.path.join(extract_dir, "extract_dlc02"),
            "scripts/dlc/merge/dlc_02.csv"
        ]
    ),
    (
        f"Rebuild dlc_03 ssb files ...",
        [
            sys.executable, "apply_translate_to_ssb.py",
            "scripts/dlc/origin/03", "scripts/dlc/parse/03",
            os.path.join(extract_dir, "extract_dlc03"),
            "scripts/dlc/merge/dlc_03.csv"
        ]
    ),
    (
        f"Rebuild dlc_04 ssb files ...",
        [
            sys.executable, "apply_translate_to_ssb.py",
            "scripts/dlc/origin/04", "scripts/dlc/parse/04",
            os.path.join(extract_dir, "extract_dlc04"),
            "scripts/dlc/merge/dlc_04.csv"
        ]
    ),
    (
        f"Rebuild tipd file ...",
        [
            sys.executable, "apply_translate_to_tipd.py", os.path.join(extract_dir, cpk_extract_dir)
        ]
    ),
    (
        f"Rebuild tskd file ...",
        [
            sys.executable, "apply_translate_to_tskd.py", os.path.join(extract_dir, cpk_extract_dir)
        ]
    ),
    (
        f"Rebuild tmd file ...",
        [
            sys.executable, "apply_translate_to_tmd.py", os.path.join(extract_dir, cpk_extract_dir)
        ]
    ),
    (
        f"Rebuild cmed file ...",
        [
            sys.executable, "apply_translate_to_cmed.py", os.path.join(extract_dir, cpk_extract_dir)
        ]
    ),
    (
        f"Repack {CPK_file} ...",
        [
            sys.executable, "cpk_tool.py", "repack",
            "-i", os.path.join(extract_dir, cpk_extract_dir),
            "-o", os.path.join(product_dir, "app", GAME_ID, GAME_FILES_DIR, CPK_file)
        ]
    ),
    (
        f"Repack dlc_01 {CPK_file} ...",
        [
            sys.executable, "cpk_tool.py", "repack",
            "-i", os.path.join(extract_dir, "extract_dlc01"),
            "-o", os.path.join(product_dir, "addcont", GAME_ID, "DR01000000000000", GAME_FILES_DIR, CPK_file)
        ]
    ),
    (
        f"Repack dlc_02 {CPK_file} ...",
        [
            sys.executable, "cpk_tool.py", "repack",
            "-i", os.path.join(extract_dir, "extract_dlc02"),
            "-o", os.path.join(product_dir, "addcont", GAME_ID, "DR02000000000000", GAME_FILES_DIR, CPK_file)
        ]
    ),
    (
        f"Repack dlc_03 {CPK_file} ...",
        [
            sys.executable, "cpk_tool.py", "repack",
            "-i", os.path.join(extract_dir, "extract_dlc03"),
            "-o", os.path.join(product_dir, "addcont", GAME_ID, "DR03000000000000", GAME_FILES_DIR, CPK_file)
        ]
    ),
    (
        f"Repack dlc_04 {CPK_file} ...",
        [
            sys.executable, "cpk_tool.py", "repack",
            "-i", os.path.join(extract_dir, "extract_dlc04"),
            "-o", os.path.join(product_dir, "addcont", GAME_ID, "DR04000000000000", GAME_FILES_DIR, CPK_file)
        ]
    ),
    (
        f"Apply translate to eboot ...",
        [
            sys.executable, "modify_eboot_hardcode_text_tool.py"
        ]
    ),
    (
        f"Rebuild eboot ...",
        (["wine"] if platform.system() in ("Darwin", "Linux") else []) + [
            "tools/vitasdk/vita-make-fself.exe", "-c", patched_elf_file, output_eboot_file
        ]
    ),
    (
        f"Restore eboot auth ...",
        [
            sys.executable, "restore_eboot_auth_tool.py", output_eboot_file
        ]
    ),
]


def main():
    parser = argparse.ArgumentParser(
        description='Project CI tool, can auto extract files to resources, or repack all resource to rePatch files')
    subparsers = parser.add_subparsers(dest='command', help='commands', required=True)

    # extract
    extract_parser = subparsers.add_parser('extract', help='extract *.cpk to directory')

    # repack
    replace_parser = subparsers.add_parser('repack', help='repack the target dir all file to a cpk pack')

    args = parser.parse_args()

    if args.command == 'extract':
        for k, v in extract_commands:
            print(k)

            try:
                result = subprocess.run(
                    v,
                    check=True,
                    stdout=sys.stdout,
                    stderr=sys.stderr,
                    text=True,
                    encoding='utf-8',
                    errors='ignore',
                )

                if result.returncode != 0:
                    print("Execute command error =>" + result.returncode)
                    return -1
            except Exception as e:
                print(f"Error: {e}")
                return -1
    elif args.command == 'repack':
        for k, v in repack_commands:
            print(k)

            try:
                result = subprocess.run(
                    v,
                    check=True,
                    stdout=sys.stdout,
                    stderr=sys.stderr,
                    text=True,
                    encoding='utf-8',
                    errors='ignore',
                )

                if result.returncode != 0:
                    print("Execute command error =>" + result.returncode)
                    return -1
            except Exception as e:
                print(f"Error: {e}")
                return -1

    return 0


if __name__ == "__main__":
    sys.exit(main())
