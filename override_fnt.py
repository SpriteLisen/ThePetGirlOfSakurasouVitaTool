import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def read_tbl_file(tbl_path):
    mappings = []
    with open(tbl_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line or '=' not in line:
                continue
            glyph_hex, char = line.split('=', 1)
            glyph_index = int(glyph_hex, 16)
            mappings.append((glyph_index, char))
    return mappings


def load_font_file(file_path):
    with open(file_path, "rb") as f:
        data = bytearray(f.read())
    return data


def make_single_glyph_image_pil(char, ttf_path, char_width, char_height):
    img = Image.new('RGBA', (char_width, char_height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    font_size = char_height - 2
    font = ImageFont.truetype(ttf_path, font_size)

    try:
        # 获取字符bbox
        left, top, right, bottom = draw.textbbox((0, 0), char, font=font)
        text_width = right - left
        text_height = bottom - top

        # 水平居中
        x = (char_width - text_width) // 2 - left

        # 统一基线：所有字符的x高度线对齐
        # 假设x高度大约是字体大小的0.6倍
        x_height = font_size * 0.6
        # 根据不同的字体来设定 baseline
        # x_height = font_size * 0.53
        # x高度线应该在图像中心
        x_height_line = char_height // 2
        # 计算y位置：字符的x高度应该在x_height_line位置
        y = x_height_line - x_height

        print(f"字符 '{char}': 位置({x},{y:.0f}), 尺寸({text_width}x{text_height})")

    except Exception as e:
        print(f"使用固定基线: {e}")
        # 固定基线方法
        x = char_width // 2
        y = char_height // 2 - 4  # 向上偏移4像素
        draw.text((x, y), char, fill=(255, 255, 255, 255), font=font, anchor="mm")
        return img

    draw.text((x, y), char, fill=(255, 255, 255, 255), font=font)
    return img


def encode_glyph_4bpp_correct(pil_image, char_width, char_height):
    """
    逐行编码，交换高低位顺序
    第一个像素放在低4位，第二个像素放在高4位
    """
    size = char_width * char_height * 4 // 8
    data = bytearray(size)

    img_array = np.array(pil_image)

    for y in range(char_height):
        for x in range(0, char_width, 2):
            byte_index = (y * char_width + x) // 2

            # 第一个像素 (低4位)
            a1 = img_array[y, x, 3]
            d1 = min(15, a1 // 16)

            # 第二个像素 (高4位)
            if x + 1 < char_width:
                a2 = img_array[y, x + 1, 3]
                d2 = min(15, a2 // 16)
            else:
                d2 = 0

            # 注意：这里交换了顺序！第一个像素在低4位，第二个像素在高4位
            data[byte_index] = (d2 << 4) | d1

    return bytes(data)


def update_font_with_partial_tbl(original_fnt_path, tbl_path, ttf_path, output_fnt_path,
                                 char_width=28, char_height=28, bpp=4,
                                 mapping_offset=0x10, glyph_data_offset=0x20010):
    """
    使用部分tbl文件更新字库
    """
    print("📥 加载原始字库文件...")
    font_data = load_font_file(original_fnt_path)
    original_size = len(font_data)
    print(f"原始文件大小: {original_size} 字节")

    print("📖 读取tbl文件...")
    partial_mappings = read_tbl_file(tbl_path)
    print(f"找到 {len(partial_mappings)} 个需要更新的字符映射")

    bytes_per_glyph = char_width * char_height * bpp // 8
    print(f"每个字符数据大小: {bytes_per_glyph} 字节")

    # 1. 更新映射表
    print("🔄 更新字符映射表...")
    mapping_updates = 0
    for glyph_index, char in partial_mappings:
        try:
            unicode_val = ord(char)
            if unicode_val < 0x10000:
                mapping_byte_offset = mapping_offset + unicode_val * 2
                if mapping_byte_offset + 1 < len(font_data):
                    font_data[mapping_byte_offset] = glyph_index & 0xFF
                    font_data[mapping_byte_offset + 1] = (glyph_index >> 8) & 0xFF
                    mapping_updates += 1
        except Exception as e:
            print(f"错误: 处理字符 '{char}' 时出错: {e}")

    print(f"更新了 {mapping_updates} 个映射关系")

    # 2. 更新图片数据
    print("🎨 生成新的字符图片数据...")
    glyph_updates = 0

    for glyph_index, char in partial_mappings:
        try:
            glyph_byte_offset = glyph_data_offset + glyph_index * bytes_per_glyph

            if glyph_byte_offset + bytes_per_glyph > len(font_data):
                print(f"警告: 字形 {glyph_index:04X} 的偏移超出文件范围")
                continue

            # 生成字符图片
            print(f"  处理字符 {glyph_index:04X} '{char}'...")
            glyph_image = make_single_glyph_image_pil(char, ttf_path, char_width, char_height)

            # 使用正确的编码方法
            encoded_data = encode_glyph_4bpp_correct(glyph_image, char_width, char_height)

            # 写入数据
            font_data[glyph_byte_offset:glyph_byte_offset + bytes_per_glyph] = encoded_data
            glyph_updates += 1

            if glyph_updates % 10 == 0:
                print(f"  已更新 {glyph_updates}/{len(partial_mappings)} 个字符")

        except Exception as e:
            print(f"错误: 处理字形 {glyph_index:04X} ('{char}') 时出错: {e}")

    print(f"更新了 {glyph_updates} 个字符的图片数据")

    # 3. 写入新文件
    print("💾 写入新字库文件...")
    output_fnt_dir = os.path.dirname(output_fnt_path)
    if output_fnt_dir:
        os.makedirs(output_fnt_dir, exist_ok=True)

    with open(output_fnt_path, "wb") as f:
        f.write(font_data)

    print(f"✅ 完成! 新字库已保存到: {output_fnt_path}")

    return font_data


tbl_path = "fnt/merged.tbl"
ttf_path = "fnt/ttf/WenQuanDengKuanWeiMiHei.ttf"

m_size = 28
s_size = 20
default_bpp = 4

m_fnt_name = "font_m.fnt"
s_fnt_name = "font_s.fnt"

start_offset = 0x10
end_offset = 0x20010

if __name__ == "__main__":
    configs = [
        # middle fnt config
        {
            "original_fnt": f"fnt/game_data/psv_ja/{m_fnt_name}",
            "tbl_file": tbl_path,
            "ttf_file": ttf_path,
            "output_fnt": f"fnt/game_data/psv_ch/{m_fnt_name}",
            "char_width": m_size,
            "char_height": m_size,
            "bpp": default_bpp,
            "mapping_offset": start_offset,
            "glyph_data_offset": end_offset
        },

        # small fnt config
        {
            "original_fnt": f"fnt/game_data/psv_ja/{s_fnt_name}",
            "tbl_file": tbl_path,
            "ttf_file": ttf_path,
            "output_fnt": f"fnt/game_data/psv_ch/{s_fnt_name}",
            "char_width": s_size,
            "char_height": s_size,
            "bpp": default_bpp,
            "mapping_offset": start_offset,
            "glyph_data_offset": end_offset
        }
    ]

    for config in configs:
        updated_data = update_font_with_partial_tbl(
            original_fnt_path=config["original_fnt"],
            tbl_path=config["tbl_file"],
            ttf_path=config["ttf_file"],
            output_fnt_path=config["output_fnt"],
            char_width=config["char_width"],
            char_height=config["char_height"],
            bpp=config["bpp"],
            mapping_offset=config["mapping_offset"],
            glyph_data_offset=config["glyph_data_offset"]
        )