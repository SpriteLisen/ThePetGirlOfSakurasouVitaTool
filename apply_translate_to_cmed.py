import os
import csv
from m_logger import *
from pathlib import Path
from apply_translate_to_tipd import encode_string_to_fixed_length

use_translate = True


def update_cmed_from_csv(csv_file, cmed_input_file, cmed_output_file):
    """
    根据CSV文件更新 CMED 文件

    参数:
    csv_file: CSV文件路径
    cmed_input_file: 原始 CMED 文件路径
    cmed_output_file: 输出 CMED 文件路径
    """

    log_info(f"Start processing...")

    Path(cmed_output_file).parent.mkdir(parents=True, exist_ok=True)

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

        # 读取原始 CMED 文件
        with open(cmed_input_file, 'rb') as f:
            cmed_data = f.read()

        log_info(f"CMED file size: {len(cmed_data)} bytes")

        # 创建输出文件
        with open(cmed_output_file, 'wb') as out_file:
            # 写入前 12 字节（保持不变）
            out_file.write(cmed_data[:12])
            current_pos = 12

            processed_count = 0

            # 处理每个数据块
            for row in filtered_rows:
                if len(row) < 2:
                    log_warn(f"line {processed_count + 1} not have 2 col, skip")
                    continue

                # 处理第一列：UTF-8编码，对齐到64字节
                name_text = row[0] if len(row) > 0 else ""
                name_bytes = encode_string_to_fixed_length(name_text, 64)
                out_file.write(name_bytes)

                # 处理第二列：UTF-8编码，对齐到64字节
                comment_text = row[1] if len(row) > 1 else ""
                comment_bytes = encode_string_to_fixed_length(comment_text, 256)
                out_file.write(comment_bytes)

                # 更新位置（跳过原始数据中的64+256字节）
                current_pos += 64 + 256

                # skip desc table part
                # last content only has 24 bytes
                desc_table_data = cmed_data[current_pos:current_pos + 28]
                out_file.write(desc_table_data)
                current_pos += len(desc_table_data)

                processed_count += 1

            # 写入剩余的数据
            if current_pos < len(cmed_data):
                out_file.write(cmed_data[current_pos:])
                log_info(f"write end {len(cmed_data) - current_pos} bytes")

            log_succeed(f"Processing succeed，all update {processed_count} records")
            log_succeed(f"Save to: {cmed_output_file}")

            return True

    except Exception as e:
        log_error(f"Processing error: {e}")
        return False


def main():
    translate_table_csv_file = "scripts/cmed_translate_table.csv"
    cmed_input_file = "scripts/cmed/origin/psv_ja/comment_list.cmed"
    cmed_output_file = os.path.join(sys.argv[1], "comment_list.cmed") \
        if sys.argv[1] else "scripts/cmed/rebuild/psv_ch/comment_list.cmed"

    update_cmed_from_csv(translate_table_csv_file, cmed_input_file, cmed_output_file)


if __name__ == "__main__":
    main()
