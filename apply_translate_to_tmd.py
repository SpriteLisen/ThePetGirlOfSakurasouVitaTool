import os
import csv
from m_logger import *
from pathlib import Path
from apply_translate_to_tipd import encode_string_to_fixed_length

use_translate = True


def update_tmd_from_csv(csv_file, tmd_input_file, tmd_output_file):
    """
    根据CSV文件更新 TMD 文件

    参数:
    csv_file: CSV文件路径
    tmd_input_file: 原始 TMD 文件路径
    tmd_output_file: 输出 TMD 文件路径
    """

    log_info(f"Start processing...")

    Path(tmd_output_file).parent.mkdir(parents=True, exist_ok=True)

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

        # 读取原始 TMD 文件
        with open(tmd_input_file, 'rb') as f:
            tmd_data = f.read()

        log_info(f"TMD file size: {len(tmd_data)} bytes")

        # 创建输出文件
        with open(tmd_output_file, 'wb') as out_file:
            # 写入前 8 字节（保持不变）
            out_file.write(tmd_data[:8])
            current_pos = 8

            processed_count = 0

            # 处理每个数据块
            for row in filtered_rows:
                if len(row) < 3:
                    log_warn(f"line {processed_count + 1} not have 3 col, skip")
                    continue

                # 处理第一列：UTF-8编码，对齐到64字节
                team_name_text = row[0] if len(row) > 0 else ""
                team_name_bytes = encode_string_to_fixed_length(team_name_text, 64)
                out_file.write(team_name_bytes)

                # 处理第二列：UTF-8编码，对齐到64字节
                project_name_text = row[1] if len(row) > 1 else ""
                project_name_bytes = encode_string_to_fixed_length(project_name_text, 64)
                out_file.write(project_name_bytes)

                # 处理第三列：UTF-8编码，对齐到64字节
                game_type_text = row[2] if len(row) > 2 else ""
                game_type_bytes = encode_string_to_fixed_length(game_type_text, 64)
                out_file.write(game_type_bytes)

                # 更新位置（跳过原始数据中的64+64+64字节）
                current_pos += 64 + 64 + 64

                # skip desc table part
                # last content only has 96 bytes
                desc_table_data = tmd_data[current_pos:current_pos + 96]
                out_file.write(desc_table_data)
                current_pos += len(desc_table_data)

                processed_count += 1

            # 写入剩余的数据
            if current_pos < len(tmd_data):
                out_file.write(tmd_data[current_pos:])
                log_info(f"write end {len(tmd_data) - current_pos} bytes")

            log_succeed(f"Processing succeed，all update {processed_count} records")
            log_succeed(f"Save to: {tmd_output_file}")

            return True

    except Exception as e:
        log_error(f"Processing error: {e}")
        return False


def main():
    translate_table_csv_file = "scripts/tmd_translate_table.csv"
    tmd_input_file = "scripts/tmd/origin/psv_ja/team_list.tmd"
    tmd_output_file = os.path.join(sys.argv[1], "team_list.tmd") \
        if sys.argv[1] else "scripts/tmd/rebuild/psv_ch/team_list.tmd"

    update_tmd_from_csv(translate_table_csv_file, tmd_input_file, tmd_output_file)


if __name__ == "__main__":
    main()
