import os
import struct
import platform
import subprocess
from PIL import Image
from m_logger import *
from typing import List
from pathlib import Path


class GXTTL:
    def __init__(self, grid_cols: int = 15, grid_rows: int = 9):
        """
        grid_cols: Tile x
        grid_rows: Tile y
        """
        self.grid_cols = grid_cols
        self.grid_rows = grid_rows

        self.image_width = 0
        self.image_height = 0

        self.tile_width = 0
        self.tile_height = 0

        # Tile count
        self.total_tiles = self.grid_cols * self.grid_rows

        # Temp dirs
        self.temp_dir = Path("temp_tiles")
        self.tga_dir = Path("temp_tga")
        self.gxt_dir = Path("temp_gxt")

        self.temp_dir.mkdir(exist_ok=True)
        self.tga_dir.mkdir(exist_ok=True)
        self.gxt_dir.mkdir(exist_ok=True)

        self.tile_images = []
        self.tile_gxt_data = []

        # GXTTL header
        self.GXTTL_MAGIC = b'XTTL'

        log_info(f"Init GXTTL: Tile={grid_cols}x{grid_rows}, Tile count={self.total_tiles}")

    def _calculate_tile_sizes(self, image_width: int, image_height: int) -> None:
        self.image_width = image_width
        self.image_height = image_height

        ceil_width = (image_width + self.grid_cols - 1) // self.grid_cols
        ceil_height = (image_height + self.grid_rows - 1) // self.grid_rows

        # Use max size to tile size, make square tile
        self.tile_width = max(ceil_width, ceil_height)
        self.tile_height = self.tile_width

        log_info(f"Image Size: {image_width}x{image_height}")
        log_info(f"Tile: {self.grid_cols} × {self.grid_rows} = {self.total_tiles} tiles")
        log_info(f"Final Tile size: {self.tile_width}x{self.tile_height}")

        # Calc padding
        total_width_needed = self.tile_width * self.grid_cols
        total_height_needed = self.tile_height * self.grid_rows

        width_padding = total_width_needed - image_width
        height_padding = total_height_needed - image_height

        if width_padding > 0 or height_padding > 0:
            log_warn(f"Will padding tile:")
            if width_padding > 0:
                log_warn(f"  Width padding: {image_width} -> {total_width_needed} (+{width_padding}px)")
            if height_padding > 0:
                log_warn(f"  Height padding: {image_height} -> {total_height_needed} (+{height_padding}px)")

    @staticmethod
    def get_command_prefix() -> list:
        """Compatible macOS & Linux with wine"""
        command = []
        system = platform.system()

        if system == "Darwin" or system == "Linux":
            command.append("wine")

        return command

    @staticmethod
    def convert_png_to_tga(png_file: Path, tga_path: Path):
        """PNG to TGA"""
        try:
            command = GXTTL.get_command_prefix()
            command.extend([
                r"./tools/ImageMagick/magick.exe",
                str(png_file),
                str(tga_path)
            ])

            # Use ImageMagick convert tga
            subprocess.run(
                command,
                check=True,
                capture_output=True,
                text=True
            )
            log_succeed(f"Convert {png_file.name} to tga succeed!")
        except subprocess.CalledProcessError as e:
            log_error(f"Convert tga failed: {e}")
            if e.stderr:
                log_error(f"Error output: {e.stderr}")
            raise
        except FileNotFoundError:
            log_error("ImageMagick not found. Please ensure it's installed.")
            raise

    @staticmethod
    def convert_tga_to_gxt(tga_file: Path, gxt_path: Path, is_loc: bool = False):
        """TGA to GXT"""
        try:
            command = GXTTL.get_command_prefix()

            command.extend([
                r"./tools/psp2gxt/psp2gxt.exe",
                "-i", str(tga_file),
                "-o", str(gxt_path)
            ])

            # Use psp2gxt convert gxt
            subprocess.run(
                command,
                check=True,
                capture_output=True,
                text=True
            )
            log_succeed(f"Convert {tga_file.name} to {'loc' if is_loc else 'gxt'} succeed!")
        except subprocess.CalledProcessError as e:
            log_error(f"Convert {'loc' if is_loc else 'gxt'} failed: {e}")
            if e.stderr:
                log_error(f"Error output: {e.stderr}")
            raise
        except FileNotFoundError:
            log_error("psp2gxt not found. Please ensure it's installed.")
            raise

    def create_tile_image(self, original_img: Image.Image, tile_row: int, tile_col: int) -> Image.Image:
        src_x = tile_col * self.tile_width
        src_y = tile_row * self.tile_height

        tile_img = Image.new("RGBA", (self.tile_width, self.tile_height), (0, 0, 0, 0))

        for y in range(self.tile_height):
            for x in range(self.tile_width):
                actual_src_x = src_x + x
                actual_src_y = src_y + y

                if (0 <= actual_src_x < original_img.width and
                        0 <= actual_src_y < original_img.height):
                    pixel = original_img.getpixel((actual_src_x, actual_src_y))
                    tile_img.putpixel((x, y), pixel)
                else:
                    tile_img.putpixel((x, y), (0, 0, 0, 0))

        return tile_img

    def split_png_to_tiles(self, png_path: str) -> List[Image.Image]:
        log_info(f"Start tile png: {png_path}")

        original_img = Image.open(png_path).convert("RGBA")
        original_width, original_height = original_img.size

        self._calculate_tile_sizes(original_width, original_height)

        self.tile_images.clear()

        tile_count = 0
        for row in range(self.grid_rows):
            for col in range(self.grid_cols):
                tile_img = self.create_tile_image(original_img, row, col)
                self.tile_images.append(tile_img)

                # save tile use debug
                tile_path = self.temp_dir / f"tile_{row:02d}_{col:02d}.png"
                tile_img.save(tile_path)

                tile_count += 1

        log_succeed(f"Success split png to {tile_count} tiles.")

        for i, tile_img in enumerate(self.tile_images):
            if tile_img.size != (self.tile_width, self.tile_height):
                log_error(f"Tile {i} size diff: {tile_img.size}, expect: ({self.tile_width}, {self.tile_height})")
                raise ValueError(f"Tile size diff!")

        return self.tile_images

    def convert_tiles_to_gxt(self) -> List[bytes]:
        log_info("Start convert tiles to GXT...")

        self.tile_gxt_data.clear()

        gxt_sizes = []

        for i, tile_img in enumerate(self.tile_images):
            try:
                tile_png_path = self.temp_dir / f"tile_{i:03d}.png"
                tile_img.save(tile_png_path)

                tga_path = self.tga_dir / f"tile_{i:03d}.tga"
                GXTTL.convert_png_to_tga(tile_png_path, tga_path)

                gxt_path = self.gxt_dir / f"tile_{i:03d}.gxt"
                GXTTL.convert_tga_to_gxt(tga_path, gxt_path)

                with open(gxt_path, 'rb') as f:
                    gxt_data = f.read()

                self.tile_gxt_data.append(gxt_data)
                gxt_sizes.append(len(gxt_data))

                # log_info(f"Tile {i + 1:03d}/{self.total_tiles}: GXT size {len(gxt_data)} bytes")

            except Exception as e:
                log_error(f"Convert tile {i + 1} failed: {e}")
                raise

        # Verify all GXT files same size
        if len(set(gxt_sizes)) > 1:
            log_error(f"GXT file size diff: {sorted(set(gxt_sizes))}")
            size_counts = {}
            for size in gxt_sizes:
                size_counts[size] = size_counts.get(size, 0) + 1

            for size, count in size_counts.items():
                log_error(f"  {size} bytes: {count} tiles")

            raise ValueError(f"GXT file size diff！All GXT tile file size must same!")
        else:
            standard_size = gxt_sizes[0]
            log_succeed(f"✓ All GXT tile size same: {standard_size} bytes")

        return self.tile_gxt_data

    def create_gxttl_header(self, per_tile_bytes: int) -> bytes:
        header = bytearray()

        # XTTL magic (4 byte)
        header.extend(self.GXTTL_MAGIC)

        # xttl total bytes
        header.extend(struct.pack('<I', 0))

        # image width (4 byte)
        header.extend(struct.pack('<I', self.image_width))

        # image height (4 byte)
        header.extend(struct.pack('<I', self.image_height))

        # 40 00 00 00 (4 byte) - per tile data offset, always 0x40
        header.extend(struct.pack('<I', 0x40))

        # 40 00 00 00 (4 byte) - per tile header byte size, always 0x40
        header.extend(struct.pack('<I', 0x40))

        # Tile x (4 byte)
        header.extend(struct.pack('<I', self.grid_cols))

        # Tile y (4 byte)
        header.extend(struct.pack('<I', self.grid_rows))

        # 30 00 00 00 (4 byte) - Unknown, always 0x30
        header.extend(struct.pack('<I', 0x30))

        # per tile GXT bytes (4 byte)
        header.extend(struct.pack('<I', per_tile_bytes))

        # 00 00 00 00 (4 byte) - Unknown, always 0x00?
        header.extend(struct.pack('<I', 0))

        # 00 00 00 00 (4 byte) - Unknown, always 0x00?
        header.extend(struct.pack('<I', 0))

        return bytes(header)

    def create_gxttl_file(self, output_path: str) -> bool:
        try:
            log_info(f"Start create GXTTL file: {output_path}")

            if not self.tile_gxt_data:
                log_error("Not find GXT data，please convert tiles first!")
                return False

            # Verify all GXT part file size same again
            gxt_sizes = [len(data) for data in self.tile_gxt_data]
            if len(set(gxt_sizes)) > 1:
                log_error("GXT part file size diff, can not create GXTTL file!")
                for i, size in enumerate(gxt_sizes):
                    log_error(f"  Tile {i}: {size} bytes")
                return False

            per_tile_bytes = gxt_sizes[0]

            log_info(f"Per GXT tile size: {per_tile_bytes} bytes")
            log_info(f"Tile count: {self.total_tiles}")

            header_size = 48
            data_size = per_tile_bytes * self.total_tiles
            total_size = header_size + data_size

            log_info(f"Total file size: {total_size} bytes")
            log_info(f"  - Header: {header_size} bytes")
            log_info(f"  - Data: {data_size} bytes")

            header = self.create_gxttl_header(per_tile_bytes)

            # Update total file size
            header_ba = bytearray(header)
            struct.pack_into('<I', header_ba, 4, total_size)

            with open(output_path, 'wb') as f:
                f.write(header_ba)

                for i, gxt_data in enumerate(self.tile_gxt_data):
                    f.write(gxt_data)

                    if (i + 1) % self.grid_cols == 0:
                        log_info(f"  Write {i + 1}/{self.total_tiles} tiles")

                log_succeed(f"Total write {i + 1} tiles.")

            actual_size = os.path.getsize(output_path)
            if actual_size == total_size:
                log_succeed(f"GXTTL save to: {output_path}")
                log_info(f"GXTTL file size: {actual_size} bytes")
                return True
            else:
                log_error(f"File size diff: expect => {total_size}, actually => {actual_size}.")
                return False

        except Exception as e:
            log_error(f"Create GXTTL failed: {e}")
            return False

    def cleanup_temp_files(self):
        try:
            import shutil

            if self.temp_dir.exists():
                shutil.rmtree(self.temp_dir)
                log_info(f"Clean temp dir: {self.temp_dir}")

            if self.tga_dir.exists():
                shutil.rmtree(self.tga_dir)
                log_info(f"Clean TGA dir: {self.tga_dir}")

            if self.gxt_dir.exists():
                shutil.rmtree(self.gxt_dir)
                log_info(f"Clean GXT dir: {self.gxt_dir}")

            log_succeed("Clean finished.")

        except Exception as e:
            log_warn(f"Clean failed: {e}")

    def process_png_to_gxttl(self, png_path: str, output_path: str, cleanup: bool = True) -> bool:
        try:
            log_info("=" * 60)
            log_info(f"Start process PNG: {png_path}")
            log_info("=" * 60)

            self.split_png_to_tiles(png_path)

            self.convert_tiles_to_gxt()

            success = self.create_gxttl_file(output_path)

            if cleanup:
                self.cleanup_temp_files()

            return success

        except ValueError as e:
            log_error(f"Process error: {e}")
            if cleanup:
                self.cleanup_temp_files()
            return False
        except Exception as e:
            log_error(f"Process error: {e}")
            if cleanup:
                self.cleanup_temp_files()
            return False
