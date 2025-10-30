import struct

def parse_mapping_table_from_bytes(mapping_data, output_tbl_path="psp_font_mapping.tbl"):
    """从原始字节数据解析映射表"""

    # 确保数据长度正确
    if len(mapping_data) != 0x20000:
        print(f"警告：数据长度 {len(mapping_data):X}，期望 0x20000")

    mappings = []

    # 解析每个Unicode码点的映射
    for unicode_val in range(0, min(0x10000, len(mapping_data) // 2)):
        offset = unicode_val * 2
        glyph_idx = struct.unpack('<H', mapping_data[offset:offset + 2])[0]

        # 只记录有定义的字符
        if glyph_idx != 0x0000:
            try:
                char = chr(unicode_val)
                # 过滤控制字符（保留空格、换行等）
                if unicode_val == 0x0020 or (unicode_val >= 0x0021 and char.isprintable()):
                    mappings.append((unicode_val, glyph_idx, char))
            except:
                # 跳过无效的Unicode字符
                pass

    # 按字模索引排序
    mappings.sort(key=lambda x: x[1])

    # 保存到tbl文件
    with open(output_tbl_path, "w", encoding="utf-8") as f:
        for unicode_val, glyph_idx, char in mappings:
            f.write(f"{glyph_idx:04X}={char}\n")

    print(f"解析完成！共找到 {len(mappings)} 个字符映射")

    # 显示一些统计信息
    print_statistics(mappings)

    return mappings


def print_statistics(mappings):
    """打印字符统计信息"""
    categories = {
        'ASCII': 0, '平假名': 0, '片假名': 0,
        '汉字': 0, '标点符号': 0, '其他': 0
    }

    for unicode_val, glyph_idx, char in mappings:
        if 0x0020 <= unicode_val <= 0x007E:
            categories['ASCII'] += 1
        elif 0x3040 <= unicode_val <= 0x309F:
            categories['平假名'] += 1
        elif 0x30A0 <= unicode_val <= 0x30FF:
            categories['片假名'] += 1
        elif 0x4E00 <= unicode_val <= 0x9FFF:
            categories['汉字'] += 1
        elif 0x3000 <= unicode_val <= 0x303F:
            categories['标点符号'] += 1
        else:
            categories['其他'] += 1

    print("\n字符分布统计:")
    for category, count in categories.items():
        if count > 0:
            print(f"  {category}: {count} 个字符")


def parse_mapping_from_file(fnt_path, mapping_offset=0x10, data_length=0x20000):
    """从文件指定位置读取并解析映射表"""

    with open(fnt_path, "rb") as f:
        f.seek(mapping_offset)
        mapping_data = f.read(data_length)

    return parse_mapping_table_from_bytes(mapping_data)


# 使用示例
mappings = parse_mapping_from_file("fnt/game_data/psp_ch/font_m.fnt", 0x10, 0x20000)
