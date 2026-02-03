import csv
import os.path
from m_logger import *
from pathlib import Path

use_translate = True


def update_tipd_from_csv(csv_file, tipd_input_file, tipd_output_file):
    """
    根据CSV文件更新TIPD文件

    参数:
    csv_file: CSV文件路径
    tipd_input_file: 原始TIPD文件路径
    tipd_output_file: 输出TIPD文件路径
    """

    log_info(f"Start processing...")

    Path(tipd_output_file).parent.mkdir(parents=True, exist_ok=True)

    try:
        # 读取CSV文件
        with open(csv_file, 'r', encoding='utf-8') as f:
            csv_reader = csv.reader(f)
            csv_rows = list(csv_reader)

        # 过滤指定类型的行（单数行或双数行）
        filtered_rows = []
        for i, row in enumerate(csv_rows):
            # 单数行（索引从0开始，所以索引0,2,4...是单数行）
            if not use_translate:
                if i % 2 == 0:
                    filtered_rows.append(row)
            else:  # 双数行
                if i % 2 == 1:
                    filtered_rows.append(row)

        # 读取原始 TIPD 文件
        with open(tipd_input_file, 'rb') as f:
            tipd_data = f.read()

        log_info(f"TIPD file size: {len(tipd_data)} bytes")

        # 创建输出文件
        with open(tipd_output_file, 'wb') as out_file:
            # 写入前8字节（保持不变）
            out_file.write(tipd_data[:8])
            current_pos = 8

            processed_count = 0

            # 处理每个数据块
            for row in filtered_rows:
                if len(row) < 3:
                    log_warn(f"line {processed_count + 1} not have 3 col, skip")
                    continue

                # 检查文件是否还有足够的数据
                if current_pos + 8 + 64 + 64 + 256 > len(tipd_data):
                    log_warn(f"file tail size not enough")
                    break

                # 跳过8字节（保持原始数据）
                out_file.write(tipd_data[current_pos:current_pos + 8])
                current_pos += 8

                # 处理第一列：UTF-8编码，对齐到64字节
                title_text = row[0] if len(row) > 0 else ""
                title_bytes = encode_string_to_fixed_length(title_text, 64)
                out_file.write(title_bytes)

                # 处理第二列：UTF-8编码，对齐到64字节
                short_title_text = row[1] if len(row) > 1 else ""
                short_title_bytes = encode_string_to_fixed_length(short_title_text, 64)
                out_file.write(short_title_bytes)

                # 处理第三列：UTF-8编码，对齐到256字节
                content_text = row[2] if len(row) > 2 else ""
                content_bytes = encode_string_to_fixed_length(content_text, 256)
                out_file.write(content_bytes)

                # 更新位置（跳过原始数据中的64+64+256字节）
                current_pos += 64 + 64 + 256

                processed_count += 1

            # 写入剩余的数据
            if current_pos < len(tipd_data):
                out_file.write(tipd_data[current_pos:])
                log_info(f"write end {len(tipd_data) - current_pos} bytes")

            log_succeed(f"Processing succeed，all update {processed_count} records")
            log_succeed(f"Save to: {tipd_output_file}")

            return True

    except Exception as e:
        log_error(f"Processing error: {e}")
        return False


def encode_string_to_fixed_length(text, length):
    """
    将字符串编码为固定长度的字节，用00字节补齐
    """
    text_bytes = text.replace('_r', '\n').encode('utf-8')

    # 如果超过目标长度，截断
    if len(text_bytes) > length:
        text_bytes = text_bytes[:length]

    # 补齐到指定长度
    if len(text_bytes) < length:
        padding = b'\x00' * (length - len(text_bytes))
        return text_bytes + padding
    else:
        return text_bytes


def main():
    translate_table_csv_file = "scripts/tipd_translate_table.csv"
    tipd_input_file = "scripts/tipd/origin/psv_ja/tips_list.tipd"
    tipd_output_file = os.path.join(sys.argv[1], "tips_list.tipd") \
        if sys.argv[1] else "scripts/tipd/rebuild/psv_ch/tips_list.tipd"

    update_tipd_from_csv(translate_table_csv_file, tipd_input_file, tipd_output_file)


if __name__ == "__main__":
    main()
