import argparse
import sys
import time
from pathlib import Path
from struct import unpack_from

from gxttl_tool import GXTTL
from texture_converter import DEFAULT_CACHE_DIR, TextureConverter, atomic_write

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
prefix_cbg = ".cbg"


def repack_resources(base_dir, product_dir, cbg_dir="images/origin/cbg", converter=None):
    base_dir, product_dir, cbg_dir = Path(base_dir), Path(product_dir), Path(cbg_dir)
    if not base_dir.is_dir():
        raise FileNotFoundError(f"PNG input directory does not exist: {base_dir}")
    converter = converter if converter is not None else TextureConverter()
    product_dir.mkdir(parents=True, exist_ok=True)
    # Process only this package's inputs; old intermediate TGAs are never scanned.
    files = sorted((p for p in base_dir.iterdir() if p.is_file() and p.suffix.lower() == ".png"),
                   key=lambda p: p.name.lower())
    started = time.monotonic()
    built = 0
    initial_hits, initial_converted = converter.cache_hits, converter.converted
    for index, source in enumerate(files, 1):
        stem = source.stem
        print(f"[{index}/{len(files)}] {source.name}", flush=True)
        if stem in gxt_files or stem.startswith(common_file_gxt):
            converter.convert_file(source, product_dir / (stem + prefix_gxt))
        elif stem.startswith((LC_file_loc, LC_file_loc.lower())):
            converter.convert_file(source, product_dir / (stem + prefix_loc))
        elif stem.startswith("logo_dontcopy"):
            group = GXTTL(grid_cols=15, grid_rows=9, converter=converter)
            if not group.process_png_to_gxttl(source, product_dir / (stem + ".gxttl")):
                raise RuntimeError(f"Failed to compile {source.name}")
        elif stem.startswith((CBG_file, DLC_CBG_file)):
            with (cbg_dir / (stem + prefix_cbg)).open('rb') as original_file:
                original = original_file.read(0x40)
            if len(original) < 0x40:
                raise ValueError(f"CBG header is too short: {stem}")
            cols, rows = unpack_from("<II", original, 0x38)
            group = GXTTL(grid_cols=cols, grid_rows=rows, converter=converter)
            # Assemble in memory so a failed conversion cannot truncate a product.
            group.split_png_to_tiles(source)
            group.convert_tiles_to_gxt()
            atomic_write(product_dir / (stem + prefix_cbg), original[:0x20] + group.create_gxttl_bytes())
        else:
            print(f"Skip unsupported resource: {source.name}")
            continue
        built += 1
    print(f"Built {built} resources in {time.monotonic() - started:.2f}s; "
          f"GXT conversions: {converter.converted - initial_converted}, "
          f"cache hits: {converter.cache_hits - initial_hits}", flush=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Rebuild this package's PNG textures using native TGA and cached GXT conversion")
    parser.add_argument("base_dir", nargs="?", default="images/modified/png")
    parser.add_argument("product_dir", nargs="?", default="images/modified/product")
    parser.add_argument("--cbg-dir", default="images/origin/cbg")
    parser.add_argument("--cache-dir", type=Path, default=DEFAULT_CACHE_DIR)
    parser.add_argument("--no-cache", action="store_true", help="Force texture encoding without reading or writing the cache")
    parser.add_argument("--wine-timeout", type=float, default=120, help="Maximum seconds per external conversion (default: 120)")
    args = parser.parse_args(argv)
    try:
        converter = TextureConverter(cache_dir=None if args.no_cache else args.cache_dir,
                                     timeout=args.wine_timeout)
        repack_resources(args.base_dir, args.product_dir, args.cbg_dir, converter)
    except Exception as error:
        print(f"Texture repack failed: {error}", file=sys.stderr, flush=True)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
