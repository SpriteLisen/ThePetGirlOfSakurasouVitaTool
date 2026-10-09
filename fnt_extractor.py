import os
import numpy as np
from PIL import Image


def decode_glphy(tile_data, tile_w, tile_h, tile_bpp, palette=None, cache=True):
    """
    解码单个字形数据块为 RGBA 图像矩阵。
    :param tile_data: numpy uint8 array
    :param tile_w: 宽度
    :param tile_h: 高度
    :param tile_bpp: 位深 (bits per pixel)
    :param palette: 可选调色板 (numpy (n,4))
    :param cache: 是否使用缓存加速
    """
    w, h = tile_w, tile_h
    datasize = h * w * tile_bpp // 8
    img = np.zeros((h, w, 4), dtype=np.uint8)

    if tile_bpp <= 16:
        if tile_bpp < 8:
            n = 8 // tile_bpp
            key = (tile_w, tile_h, tile_bpp)
            if cache:
                if not hasattr(decode_glphy, "cache"):
                    decode_glphy.cache = {}
                c = decode_glphy.cache.get(key)
                if c is None:
                    Y, X = np.meshgrid(np.arange(tile_h, dtype=np.uint32),
                                       np.arange(tile_w, dtype=np.uint32),
                                       indexing='ij')
                    POS = (Y * tile_w + X).astype(np.uint32)
                    SHIFT = ((POS % n) * tile_bpp).astype(np.uint8)
                    MASK = (((1 << tile_bpp) - 1) << SHIFT).astype(np.uint32)
                    c = (POS, SHIFT, MASK, n)
                    decode_glphy.cache[key] = c
                POS, SHIFT, MASK, n = c
            else:
                Y, X = np.meshgrid(np.arange(tile_h, dtype=np.uint32),
                                   np.arange(tile_w, dtype=np.uint32),
                                   indexing='ij')
                POS = (Y * tile_w + X).astype(np.uint32)
                SHIFT = ((POS % n) * tile_bpp).astype(np.uint8)
                MASK = (((1 << tile_bpp) - 1) << SHIFT).astype(np.uint32)
                n = 8 // tile_bpp

            arr = tile_data[:datasize]
            arr8 = np.frombuffer(arr.tobytes(), dtype=np.uint8)
            base = arr8.astype(np.uint32)
            byte_array = base[(POS // n).ravel()].reshape(POS.shape)
            IDX = ((byte_array & MASK) >> SHIFT).astype(np.uint32)

        elif tile_bpp == 8:
            arr = tile_data[:datasize]
            IDX = np.frombuffer(arr.tobytes(), dtype=np.uint8).reshape((h, w))
        else:
            arr = tile_data[:datasize]
            IDX = np.frombuffer(arr.tobytes(), dtype=np.uint16).reshape((h, w))

        if palette is None:
            # 灰度 + 透明度映射
            R = np.full((h, w), 255, dtype=np.uint8)
            G = np.full((h, w), 255, dtype=np.uint8)
            B = np.full((h, w), 255, dtype=np.uint8)
            A = (IDX * 255 // (2 ** tile_bpp - 1)).astype(np.uint8)
            img = np.dstack([R, G, B, A])
        else:
            img = palette[IDX, :].astype(np.uint8)

    else:
        # 24/32bpp truecolor
        n_bytes = tile_bpp // 8
        arr = tile_data[:datasize]
        raw = bytes(arr[:datasize])
        arr_np = np.frombuffer(raw, dtype=np.uint8).reshape((h, w, n_bytes))
        img[..., :n_bytes] = arr_np
        if n_bytes == 3:
            img[..., 3] = 255

    return img


def extract_glyphs_to_png(file_path, output_dir, offset, width, height, bpp, palette_bytes=None):
    """
    从字库文件中提取每个字形为 PNG 图片
    """
    bytes_per_image = width * height * bpp // 8

    with open(file_path, "rb") as f:
        f.seek(offset)
        data = np.frombuffer(f.read(), dtype=np.uint8)

    total_size = len(data)
    count = total_size // bytes_per_image
    print("总数据: {} bytes, 每图 {} bytes, 共 {} 张".format(total_size, bytes_per_image, count))

    palette = None
    if palette_bytes:
        pal = np.frombuffer(palette_bytes, dtype=np.uint8)
        if pal.size % 4 != 0:
            raise ValueError("调色板长度必须是 4 的倍数")
        palette = pal.reshape((-1, 4))

    os.makedirs(output_dir, exist_ok=True)

    for i in range(count):
        tile_slice = data[i * bytes_per_image:(i + 1) * bytes_per_image]
        img_arr = decode_glphy(tile_slice, width, height, bpp, palette)
        pil_img = Image.fromarray(img_arr, mode="RGBA")
        out_path = os.path.join(output_dir, "glyph_{:05d}.png".format(i))
        pil_img.save(out_path)

        if i % 100 == 0 or i == count - 1:
            print("已保存 {}/{}".format(i + 1, count))

    print("✅ 全部完成，输出目录: {}".format(output_dir))


if __name__ == "__main__":
    file_path = "fnt/game_data/psv_ja/font_m.fnt"
    # file_path = "CI/Extract/extract_data/font_m.fnt"
    output_dir = "fnt/extract_glyphs"
    offset = 0x20010
    width = 28
    height = 28
    bpp = 4

    extract_glyphs_to_png(file_path, output_dir, offset, width, height, bpp)
