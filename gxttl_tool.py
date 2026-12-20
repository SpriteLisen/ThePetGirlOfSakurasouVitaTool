import struct
from PIL import Image
from m_logger import *
from typing import List
from texture_converter import TextureConverter, atomic_write, save_tga


class GXTTL:
    def __init__(self, grid_cols: int = 15, grid_rows: int = 9, converter=None):
        """
        grid_cols: Tile x
        grid_rows: Tile y
        """
        if grid_cols <= 0 or grid_rows <= 0:
            raise ValueError("Tile grid dimensions must be positive")
        self.converter = converter if converter is not None else TextureConverter()
        self.grid_cols = grid_cols
        self.grid_rows = grid_rows

        self.image_width = 0
        self.image_height = 0

        self.tile_width = 0
        self.tile_height = 0

        # Tile count
        self.total_tiles = self.grid_cols * self.grid_rows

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
    def convert_png_to_tga(png_file, tga_path):
        with Image.open(png_file) as image:
            save_tga(image, tga_path)

    @staticmethod
    def convert_tga_to_gxt(tga_file, gxt_path, is_loc=False):
        TextureConverter().convert_file(tga_file, gxt_path)

    def create_tile_image(self, original_img: Image.Image, tile_row: int, tile_col: int) -> Image.Image:
        src_x = tile_col * self.tile_width
        src_y = tile_row * self.tile_height
        # Pillow fills out-of-bounds RGBA pixels with transparent black.
        return original_img.crop((src_x, src_y, src_x + self.tile_width, src_y + self.tile_height))

    def split_png_to_tiles(self, png_path: str) -> List[Image.Image]:
        log_info(f"Start tile png: {png_path}")

        with Image.open(png_path) as source:
            original_img = source.convert("RGBA")
        original_width, original_height = original_img.size

        self._calculate_tile_sizes(original_width, original_height)

        self.tile_images.clear()

        tile_count = 0
        for row in range(self.grid_rows):
            for col in range(self.grid_cols):
                tile_img = self.create_tile_image(original_img, row, col)
                self.tile_images.append(tile_img)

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

        if not self.tile_images:
            raise ValueError("No tiles to convert")
        for i, tile_img in enumerate(self.tile_images):
            gxt_data = self.converter.convert_image(tile_img)
            self.tile_gxt_data.append(gxt_data)
            gxt_sizes.append(len(gxt_data))
            if (i + 1) % self.grid_cols == 0:
                log_info(f"Converted {i + 1}/{self.total_tiles} tiles")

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

    def create_gxttl_bytes(self) -> bytes:
        if len(self.tile_gxt_data) != self.total_tiles:
            raise ValueError("GXT tile count does not match the grid")
        gxt_sizes = {len(data) for data in self.tile_gxt_data}
        if len(gxt_sizes) != 1:
            raise ValueError("All GXT tiles must have the same size")
        per_tile_bytes = next(iter(gxt_sizes))
        header = bytearray(self.create_gxttl_header(per_tile_bytes))
        struct.pack_into('<I', header, 4, len(header) + per_tile_bytes * self.total_tiles)
        return bytes(header) + b"".join(self.tile_gxt_data)

    def create_gxttl_file(self, output_path: str) -> bool:
        try:
            atomic_write(output_path, self.create_gxttl_bytes())
            log_succeed(f"GXTTL save to: {output_path}")
            return True
        except Exception as e:
            log_error(f"Create GXTTL failed: {e}")
            return False

    def process_png_to_gxttl(self, png_path: str, output_path: str, cleanup: bool = True) -> bool:
        """Convert a group; per-conversion scratch files are always cleaned up.

        The cleanup argument is retained for compatibility with existing callers.
        """
        try:
            self.split_png_to_tiles(png_path)
            self.convert_tiles_to_gxt()
            return self.create_gxttl_file(output_path)
        except Exception as error:
            log_error(f"Process error: {error}")
            return False
