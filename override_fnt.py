import os
import sys
import glob
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import csv

# 字库配置参数
TOTAL_TILES = 8006
# 前 n 个tile保留
# RESERVED_FIRST = 1
RESERVED_FIRST = 765
# 后 n 个tile保留
# RESERVED_LAST = 6
RESERVED_LAST = 525

ttf_path = "fnt/ttf/WenQuanDengKuanWeiMiHei.ttf"

m_size = 28
s_size = 20
default_bpp = 4

m_fnt_name = "font_m.fnt"
s_fnt_name = "font_s.fnt"

start_offset = 0x10
end_offset = 0x20010

ignore_chars = [
    ' ', '▼', '○', '☆', '♂', '♪', '\u3000', '、', '。', '「', '」', '『', '』', '【', '】',
    'あ', 'い', 'う', 'き', 'ぎ', 'け', 'こ', 'す', 'そ', 'だ', 'て', 'で', 'と', 'ど', 'な',
    'に', 'ね', 'は', 'み', 'め', 'も', 'る', 'れ', 'を', 'ん', 'エ', 'ス', 'タ', 'ナ', 'パ',
    'ミ', 'モ', 'ル', '・', 'ー',

    # 全角字符
    '！', '＂', '％', '＆', '＇', '（', '）', '＋', '，', '－', '．', '／',
    '０', '１', '２', '３', '４', '５', '６', '７', '８', '９', '：', '＜', '＝', '＞', '？',
    'Ａ', 'Ｂ', 'Ｃ', 'Ｄ', 'Ｅ', 'Ｆ', 'Ｇ', 'Ｈ', 'Ｉ', 'Ｊ', 'Ｋ', 'Ｌ', 'Ｍ', 'Ｎ', 'Ｏ', 'Ｐ',
    'Ｒ', 'Ｓ', 'Ｔ', 'Ｕ', 'Ｖ', 'Ｗ', 'Ｙ', 'Ｚ', '［', '＼', '］',
    'ａ', 'ｂ', 'ｃ', 'ｄ', 'ｅ', 'ｆ', 'ｇ', 'ｈ', 'ｉ', 'ｊ', 'ｋ', 'ｌ', 'ｍ', 'ｎ', 'ｏ', 'ｐ',
    'ｑ', 'ｒ', 'ｓ', 'ｔ', 'ｕ', 'ｖ', 'ｗ', 'ｘ', 'ｙ', '～'
]


def parse_dlc_text(dlc_idx: str, characters):
    csv_files = sorted(glob.glob(f"scripts/dlc/extract/{dlc_idx}/*.csv"))
    for csv_file in csv_files:
        with open(csv_file, 'r', encoding='utf-8-sig') as f:
            reader = csv.reader(f)
            for row in reader:
                if len(row) > 2:
                    text = row[2].strip().replace("_r", "")
                    if text:
                        characters.update(text)


def read_characters_from_csv():
    characters = set()

    # 解析 eboot 的字符
    with open("eboot/psv-decode-modified.csv", 'r', encoding='utf-8-sig') as f:
        reader = csv.reader(f)
        for row in reader:
            if len(row) > 2:
                text = row[2].strip().replace("\n", "").replace("%s", "").replace("%d", "").replace("￼", "").replace(
                    "￾", "").replace("�", "")
                if text:
                    characters.update(text)

    # 解析 constant 的字符
    with open("scripts/translate_constant.csv", 'r', encoding='utf-8-sig') as f:
        reader = csv.reader(f)
        for row in reader:
            if len(row) > 2:
                text = row[2].strip().replace("_r", "")
                if text:
                    characters.update(text)

    # 解析 ssb 的字符
    with open("scripts/ssb_translate_table.csv", 'r', encoding='utf-8-sig') as f:
        reader = csv.reader(f)
        for row in reader:
            if len(row) > 2:
                text = row[2].strip().replace("_r", "")
                if text:
                    characters.update(text)

    # 解析 dlc 中的文本字符
    parse_dlc_text("01", characters)
    parse_dlc_text("02", characters)
    parse_dlc_text("03", characters)
    parse_dlc_text("04", characters)

    # 解析 cmed 的字符
    with open("scripts/cmed_translate_table.csv", 'r', encoding='utf-8-sig') as f:
        reader = csv.reader(f)
        csv_rows = list(reader)
        for i, row in enumerate(csv_rows):
            if i % 2 == 1:
                text = row[0].strip().replace("_r", "")
                if text:
                    characters.update(text)
                text = row[1].strip().replace("_r", "")
                if text:
                    characters.update(text)

    # 解析 tipd 的字符
    with open("scripts/tipd_translate_table.csv", 'r', encoding='utf-8-sig') as f:
        reader = csv.reader(f)
        csv_rows = list(reader)
        for i, row in enumerate(csv_rows):
            if i % 2 == 1:
                text = row[0].strip().replace("_r", "")
                if text:
                    characters.update(text)
                text = row[1].strip().replace("_r", "")
                if text:
                    characters.update(text)
                text = row[2].strip().replace("_r", "")
                if text:
                    characters.update(text)

    # 解析 tmd 的字符
    with open("scripts/tmd_translate_table.csv", 'r', encoding='utf-8-sig') as f:
        reader = csv.reader(f)
        csv_rows = list(reader)
        for i, row in enumerate(csv_rows):
            if i % 2 == 1:
                text = row[0].strip().replace("_r", "")
                if text:
                    characters.update(text)
                text = row[1].strip().replace("_r", "")
                if text:
                    characters.update(text)
                text = row[2].strip().replace("_r", "")
                if text:
                    characters.update(text)

    # 解析 tskd 的字符
    with open("scripts/tskd_translate_table.csv", 'r', encoding='utf-8-sig') as f:
        reader = csv.reader(f)
        csv_rows = list(reader)
        for i, row in enumerate(csv_rows):
            if i % 2 == 1:
                text = row[0].strip().replace("_r", "")
                if text:
                    characters.update(text)
                text = row[1].strip().replace("_r", "")
                if text:
                    characters.update(text)
                text = row[2].strip().replace("_r", "")
                if text:
                    characters.update(text)

    # 转换为列表并排序
    unique_chars = sorted(list(characters))

    # 去掉基础字符
    removed_chars = [char for char in unique_chars if (not 0x0021 <= ord(char) <= 0x222A) and char not in ignore_chars]

    print(f"从 CS V文件读取到 {len(removed_chars)} 个唯一字符")
    print(f"chars: {removed_chars}")

    return removed_chars


def load_font_file(file_path):
    with open(file_path, "rb") as f:
        data = bytearray(f.read())
    return data


def make_single_glyph_image_pil(char, char_width, char_height):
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
        x_height = font_size * 0.58
        # 根据不同的字体来设定 baseline
        # x_height = font_size * 0.53
        # x高度线应该在图像中心
        x_height_line = char_height // 2
        # 计算y位置：字符的x高度应该在x_height_line位置
        y = x_height_line - x_height

        print(f"字符 '{char}' (Unicode: U+{ord(char):04X}): 位置({x},{y:.0f}), 尺寸({text_width}x{text_height})")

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


def create_empty_glyph_data(char_width, char_height, bpp=4):
    """
    创建空的字形数据（全透明）
    """
    bytes_per_glyph = char_width * char_height * bpp // 8
    return bytes([0] * bytes_per_glyph)


def update_font(original_fnt_path, output_fnt_path,
                char_width=28, char_height=28, bpp=4,
                mapping_offset=0x10, glyph_data_offset=0x20010):
    print("📥 加载原始字库文件...")
    font_data = load_font_file(original_fnt_path)
    original_size = len(font_data)
    print(f"原始文件大小: {original_size} 字节")

    print("📖 从CSV文件读取字符...")
    characters = read_characters_from_csv()

    if not characters:
        print("❌ 错误: 没有找到任何字符")
        return None

    bytes_per_glyph = char_width * char_height * bpp // 8
    print(f"每个字符数据大小: {bytes_per_glyph} 字节")
    print(f"字库配置: 总共 {TOTAL_TILES} 个tiles, 前 {RESERVED_FIRST} 个保留, 后 {RESERVED_LAST} 个保留")

    # 计算可用的tile数量
    available_tiles = TOTAL_TILES - RESERVED_FIRST - RESERVED_LAST
    print(f"可用tiles数量: {available_tiles}")

    if len(characters) > available_tiles:
        print(f"⚠️  警告: 字符数量({len(characters)})超过可用tiles数量({available_tiles})")
        print(f"  将只使用前{available_tiles}个字符")
        characters = characters[:available_tiles]
    else:
        print(f"字符数量({len(characters)})在可用范围内")

    print("🔄 更新字符映射表...")
    mapping_updates = 0

    for i, char in enumerate(characters):
        try:
            unicode_val = ord(char)
            glyph_index = i + RESERVED_FIRST  # 从保留位置之后开始

            if unicode_val < 0x10000:
                mapping_byte_offset = mapping_offset + unicode_val * 2
                if mapping_byte_offset + 1 < len(font_data):
                    font_data[mapping_byte_offset] = glyph_index & 0xFF
                    font_data[mapping_byte_offset + 1] = (glyph_index >> 8) & 0xFF
                    mapping_updates += 1

                    if i < 10:  # 打印前10个字符的映射信息
                        print(f"  U+{unicode_val:04X} '{char}' -> 字形索引 {glyph_index}")
            else:
                raise ValueError(f'{char} 不在可用字符范围内')
        except Exception as e:
            print(f"错误: 处理字符 '{char}' 时出错: {e}")

    print(f"更新了 {mapping_updates} 个映射关系")

    # 清理原始字库中可能存在的旧映射
    clean_count = 0
    used_unicode_points = {ord(char) for char in characters}

    for i in range(0x0000, 0x10000):
        mapping_byte_offset = mapping_offset + i * 2

        if mapping_byte_offset + 1 >= len(font_data):
            continue

        # 读取当前映射的字形索引
        glyph_index = font_data[mapping_byte_offset] | (font_data[mapping_byte_offset + 1] << 8)

        if i in used_unicode_points:
            continue

        # 映射到保留区域，不清理
        if glyph_index < RESERVED_FIRST or glyph_index >= TOTAL_TILES - RESERVED_LAST:
            continue

        font_data[mapping_byte_offset] = 0
        font_data[mapping_byte_offset + 1] = 0
        clean_count += 1

    print(f'总共清理了 {clean_count} 个字符')

    print("🎨 生成字符图片数据...")
    glyph_updates = 0

    # 先处理所有字符
    for i, char in enumerate(characters):
        try:
            glyph_index = i + RESERVED_FIRST
            glyph_byte_offset = glyph_data_offset + glyph_index * bytes_per_glyph

            if glyph_byte_offset + bytes_per_glyph > len(font_data):
                print(f"警告: 字形 {glyph_index} 的偏移超出文件范围")
                continue

            # 生成字符图片
            if i < 10 or (i + 1) % 100 == 0:
                print(f"  处理字符 {glyph_index}: U+{ord(char):04X} '{char}'...")
            glyph_image = make_single_glyph_image_pil(char, char_width, char_height)

            # 使用正确的编码方法
            encoded_data = encode_glyph_4bpp_correct(glyph_image, char_width, char_height)

            # 写入数据
            font_data[glyph_byte_offset:glyph_byte_offset + bytes_per_glyph] = encoded_data
            glyph_updates += 1

        except Exception as e:
            print(f"错误: 处理字符 {glyph_index} (U+{ord(char):04X} '{char}') 时出错: {e}")

    print(f"更新了 {glyph_updates} 个字符的图片数据")

    print("🧹 清理未使用的tile区域...")
    unused_start = RESERVED_FIRST + len(characters)
    unused_end = TOTAL_TILES - RESERVED_LAST

    if unused_start < unused_end:
        print(f"  清理从 {unused_start} 到 {unused_end - 1} 的tile区域...")
        empty_data = create_empty_glyph_data(char_width, char_height, bpp)

        for tile_index in range(unused_start, unused_end):
            glyph_byte_offset = glyph_data_offset + tile_index * bytes_per_glyph
            if glyph_byte_offset + bytes_per_glyph <= len(font_data):
                font_data[glyph_byte_offset:glyph_byte_offset + bytes_per_glyph] = empty_data

        print(f"  清理了 {unused_end - unused_start} 个未使用的tiles")

    print("💾 写入新字库文件...")
    output_fnt_dir = os.path.dirname(output_fnt_path)
    if output_fnt_dir:
        os.makedirs(output_fnt_dir, exist_ok=True)

    with open(output_fnt_path, "wb") as f:
        f.write(font_data)

    # 输出统计信息
    print("\n📊 更新统计:")
    print(f"  总tiles: {TOTAL_TILES}")
    print(f"  保留tiles: 前{RESERVED_FIRST}个 + 后{RESERVED_LAST}个")
    print(f"  实际使用tiles: {len(characters)}个")
    print(f"  未使用tiles: {TOTAL_TILES - RESERVED_FIRST - RESERVED_LAST - len(characters)}个")
    print(f"  最后6个tiles索引: {TOTAL_TILES - 6} ~ {TOTAL_TILES - 1}")

    print(f"\n✅ 完成! 新字库已保存到: {output_fnt_path}")

    return font_data


if __name__ == "__main__":
    output_dir = sys.argv[1] if sys.argv[1] else "fnt/game_data/psv_ch/"

    configs = [
        # middle fnt config
        {
            "original_fnt": f"fnt/game_data/psv_ja/{m_fnt_name}",
            "output_fnt": os.path.join(output_dir, m_fnt_name),
            "char_width": m_size,
            "char_height": m_size,
            "bpp": default_bpp,
            "mapping_offset": start_offset,
            "glyph_data_offset": end_offset
        },

        # small fnt config
        {
            "original_fnt": f"fnt/game_data/psv_ja/{s_fnt_name}",
            "output_fnt": os.path.join(output_dir, s_fnt_name),
            "char_width": s_size,
            "char_height": s_size,
            "bpp": default_bpp,
            "mapping_offset": start_offset,
            "glyph_data_offset": end_offset
        }
    ]

    for config in configs:
        print(f"\n{'=' * 60}")
        print(f"处理字库: {os.path.basename(config['original_fnt'])}")
        print(f"{'=' * 60}")

        updated_data = update_font(
            original_fnt_path=config["original_fnt"],
            output_fnt_path=config["output_fnt"],
            char_width=config["char_width"],
            char_height=config["char_height"],
            bpp=config["bpp"],
            mapping_offset=config["mapping_offset"],
            glyph_data_offset=config["glyph_data_offset"]
        )
