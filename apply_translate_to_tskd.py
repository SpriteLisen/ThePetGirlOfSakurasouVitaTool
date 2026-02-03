import csv
import os.path
from m_logger import *
from pathlib import Path
from apply_translate_to_tipd import encode_string_to_fixed_length

use_translate = True


def update_tskd_from_csv(csv_file, tskd_input_file, tskd_output_file):
    """
    根据CSV文件更新 TSKD 文件

    参数:
    csv_file: CSV文件路径
    tskd_input_file: 原始 TSKD 文件路径
    tskd_output_file: 输出 TSKD 文件路径
    """

    log_info(f"Start processing...")

    Path(tskd_output_file).parent.mkdir(parents=True, exist_ok=True)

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

        # 读取原始 TSKD 文件
        with open(tskd_input_file, 'rb') as f:
            tskd_data = f.read()

        log_info(f"TSKD file size: {len(tskd_data)} bytes")

        # 创建输出文件
        with open(tskd_output_file, 'wb') as out_file:
            # 写入前 12 字节（保持不变）
            out_file.write(tskd_data[:12])
            current_pos = 12

            processed_count = 0

            # 处理每个数据块
            for row in filtered_rows:
                if len(row) < 3:
                    log_warn(f"line {processed_count + 1} not have 3 col, skip")
                    continue

                # 处理第一列：UTF-8编码，对齐到64字节
                box_title_text = row[0] if len(row) > 0 else ""
                box_title_bytes = encode_string_to_fixed_length(box_title_text, 64)
                out_file.write(box_title_bytes)

                # 处理第二列：UTF-8编码，对齐到64字节
                task_title_text = row[1] if len(row) > 1 else ""
                task_title_bytes = encode_string_to_fixed_length(task_title_text, 64)
                out_file.write(task_title_bytes)

                # 处理第三列：UTF-8编码，对齐到64字节
                desc_text = row[2] if len(row) > 2 else ""
                desc_bytes = encode_string_to_fixed_length(desc_text, 64)
                out_file.write(desc_bytes)

                # 更新位置（跳过原始数据中的64+64+64字节）
                current_pos += 64 + 64 + 64

                # skip desc table part
                # last content only has 136 bytes
                desc_table_data = tskd_data[current_pos:current_pos + 140]
                out_file.write(desc_table_data)
                current_pos += len(desc_table_data)

                processed_count += 1

            # 写入剩余的数据
            if current_pos < len(tskd_data):
                out_file.write(tskd_data[current_pos:])
                log_info(f"write end {len(tskd_data) - current_pos} bytes")

            log_succeed(f"Processing succeed，all update {processed_count} records")
            log_succeed(f"Save to: {tskd_output_file}")

            return True

    except Exception as e:
        log_error(f"Processing error: {e}")
        return False


def main():
    translate_table_csv_file = "scripts/tskd_translate_table.csv"
    tskd_input_file = "scripts/tskd/origin/psv_ja/task_list.tskd"
    tskd_output_file = os.path.join(sys.argv[1], "task_list.tskd") \
        if sys.argv[1] else "scripts/tskd/rebuild/psv_ch/task_list.tskd"

    update_tskd_from_csv(translate_table_csv_file, tskd_input_file, tskd_output_file)


if __name__ == "__main__":
    main()
