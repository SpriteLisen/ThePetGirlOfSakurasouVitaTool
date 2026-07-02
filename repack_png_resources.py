import os
import sys
import platform
import subprocess
from pathlib import Path
from struct import unpack
from gxttl_tool import GXTTL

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
    "dlc_story_name01",
    "dlc_story_name02",
    "dlc_story_name03",
    "dlc_story_name04",
]

# Start with
common_file_gxt = "common_page"

# Start with
LC_file_loc = "LC_"

# Start with
CBG_file = "BG_TUT"
DLC_CBG_file = "BG_DR"

prefix_gxt = ".gxt"
prefix_loc = ".loc"
prefix_tga = ".tga"
prefix_cbg = ".cbg"

base_dir = sys.argv[1] if sys.argv[1] else "images/modified/png"
tga_dir = "images/modified/tga"
gxttl_dir = "images/modified/gxttl"
product_dir = sys.argv[2] if sys.argv[2] else "images/modified/product"
cbg_dir = "images/origin/cbg"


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
    # To gxttl
    elif tga_file.stem.startswith("logo_dontcopy"):
        convert_png_to_gxttl(file)


def convert_png_to_cbg(png_file):
    with open(os.path.join(cbg_dir, png_file.stem + ".cbg"), "rb") as cbg_file:
        cbg_header = cbg_file.read(0x20)

        cbg_file.seek(0x38)
        tile_x, = unpack("<I", cbg_file.read(4))
        tile_y, = unpack("<I", cbg_file.read(4))

        gxttl = GXTTL(grid_cols=tile_x, grid_rows=tile_y)
        Path(gxttl_dir).mkdir(parents=True, exist_ok=True)
        gxttl_file_path = os.path.join(gxttl_dir, f"{png_file.stem}.gxttl")
        result = gxttl.process_png_to_gxttl(png_file, gxttl_file_path)
        if result:
            with open(gxttl_file_path, "rb") as gxttl_file:
                gxttl_data = gxttl_file.read()

                with open(os.path.join(product_dir, f"{png_file.stem}{prefix_cbg}"), "wb") as output_cbg_file:
                    output_cbg_file.write(cbg_header)
                    output_cbg_file.write(gxttl_data)
                    print(f'Convert {png_file.name} to cbg succeed!')
        else:
            print("Convert to cbg error.")


def convert_png_to_gxttl(png_file):
    tile_x, tile_y = 15, 9

    gxttl = GXTTL(grid_cols=tile_x, grid_rows=tile_y)
    Path(gxttl_dir).mkdir(parents=True, exist_ok=True)
    gxttl_file_path = os.path.join(product_dir, f"{png_file.stem}.gxttl")
    result = gxttl.process_png_to_gxttl(png_file, gxttl_file_path)
    if result:
        print(f'Convert {png_file.name} to gxttl succeed!')
    else:
        print("Convert to cbg error.")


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

    print()
    print("-" * 80 + "Start compile png => cbg product" + "-" * 80)
    files = sorted(Path(base_dir).glob("*.[Pp][Nn][Gg]"), key=lambda x: x.name.lower())
    for file in files:
        if file.name.startswith(CBG_file) or file.name.startswith(DLC_CBG_file):
            convert_png_to_cbg(file)
