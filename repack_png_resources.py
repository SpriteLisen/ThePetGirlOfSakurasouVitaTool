import os
import platform
import subprocess
from pathlib import Path

gxt_files = [
    "action_choice_parts",
    "action_choice_parts_on",
    "action_parts_game",
    "backlog_parts",
    "calendar_parts",
    "calendar_font",
    "calendar_font02",
    "common_calendar",
    "common_font",
    "common_help_parts",
    "conversation_date",
    "contest_index",
    "contest_ranking_font",
    "contest_ranking_font02",
    "conversation_friend",
    "dlc_parts",
    "dlc_parts_title",
    "dlc_story",
    "information_font",
    "information_font_name",
    "information_parts",
    "menu_button",
    "menu_psrts",
    "note_bg",
    "omake_event_name",
    "omake_menu_name",
    "omake_pose_name",
    "omake_voice_ch_name",
    "option_bg_text",
    "saveload_parts",
    "saveload_window",
    "square_parts",
    "task_name",
    "task_psrts",
    "title_logo",
    "title_parts",
    "title_start",
]

# Start with
common_file_gxt = "common_page"

# Start with
LC_file_loc = "LC_"

prefix_gxt = ".gxt"
prefix_loc = ".loc"
prefix_tga = ".tga"

base_dir = "images/modified/png"
tga_dir = "images/modified/tga"
product_dir = "images/modified/product"


def get_command_prefix() -> list:
    command = []
    system = platform.system()

    if system == "Darwin" or system == "Linux":
        command.append("wine")

    return command


def convert_png_to_tga(png_file):
    os.makedirs(tga_dir, exist_ok=True)

    try:
        command = get_command_prefix()
        command.extend(
            [
                r"./tools/ImageMagick/magick.exe", png_file,
                f"{tga_dir}/{png_file.stem}{prefix_tga}"
            ]
        )

        # 执行 ImageMagick 转换命令
        subprocess.run(
            command,
            check=True,
            capture_output=True,
            # text=True
        )
        print(f"Convert {png_file.name} to tga succeed!")
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"Convert tga failed: {e} => {e.stderr}")
    except FileNotFoundError:
        raise RuntimeError("Not find ImageMagick.")


def convert_tga_to_gxt(tga_file, is_loc=False):
    try:
        command = get_command_prefix()
        command.extend(
            [
                r"./tools/psp2gxt/psp2gxt.exe", "-i", tga_file, "-o",
                f"{product_dir}/{tga_file.stem}{prefix_loc if is_loc else prefix_gxt}"
            ]
        )

        # 执行 psp2gxt 转换命令
        subprocess.run(
            command,
            check=True,
            capture_output=True,
            # text=True
        )
        print(f"Convert {tga_file.name} to {'loc' if is_loc else 'gxt'} succeed!")
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"Convert {'loc' if is_loc else 'gxt'} failed: {e} => {e.stderr}")
    except FileNotFoundError:
        raise RuntimeError("Not find psp2gxt.")


def compile_to_product(tga_file):
    os.makedirs(product_dir, exist_ok=True)

    # To gxt
    if tga_file.stem in gxt_files or tga_file.name.startswith(common_file_gxt):
        convert_tga_to_gxt(tga_file)
    # To loc
    elif tga_file.stem.startswith(LC_file_loc) or tga_file.stem.startswith(LC_file_loc.lower()):
        convert_tga_to_gxt(tga_file, is_loc=True)


if __name__ == "__main__":
    files = sorted(Path(base_dir).glob("*.[Pp][Nn][Gg]"), key=lambda x: x.name.lower())

    print("-" * 80 + "Start convert tga" + "-" * 80)
    for file in files:
        convert_png_to_tga(file)

    print()
    print("-" * 80 + "Start compile product" + "-" * 80)
    files = sorted(Path(tga_dir).glob("*.[Tt][Gg][Aa]"), key=lambda x: x.name.lower())
    for file in files:
        compile_to_product(file)
