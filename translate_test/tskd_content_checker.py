import re
import csv

content_char_len_limit = 25
title_part_limit = 5


def check_line_split(line_num, line: str):
    content = line.strip().replace("_r", "")
    utf8_length = len(content.encode('utf-8'))
    if utf8_length > 3 * 9:
        print(f'[{line_num} 超字数] => {line}')
        return

    parts = line.strip().split("_r")

    for part in parts:
        utf8_length = len(part.encode('utf-8'))
        if utf8_length > 3 * 5:
            print(f"[{line_num} 分行超限] => {line}")


def check_psv_third_column(psv_file_path):
    try:
        with open(psv_file_path, 'r', encoding='utf-8') as file:
            csv_reader = csv.reader(file)

            for row_num, row in enumerate(csv_reader, 1):
                if row_num % 2 != 0:
                    continue

                if len(row) < 3:
                    print(f"行 {row_num}: 列数不足，跳过")
                    continue

                small_title = row[1]
                check_line_split(row_num, small_title)

                third_column = row[2].strip()  # 第三列（索引为2）

                if third_column.find("_r") != -1:
                    print(f'[{row_num} 内容换行] => {third_column}')

    except FileNotFoundError:
        print(f"错误: 找不到文件 '{psv_file_path}'")
    except Exception as e:
        print(f"处理文件时出错: {e}")


def main():
    psv_file_path = "../scripts/tskd_translate_table.csv"
    print(f"检查文件: {psv_file_path}")
    print("=" * 60)

    check_psv_third_column(psv_file_path)


if __name__ == "__main__":
    main()
