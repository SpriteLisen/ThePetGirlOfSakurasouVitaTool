import re
import csv

part_char_len_limit = 25
title_len_limit = 8


def check_all_r_positions(text):
    """
    检查字符串中每个 _r 前面是否都是指定的标点符号
    返回：是否所有 _r 前面都是标点符号
    """
    if "_r" not in text:
        return True

    # 找到所有 _r 的位置
    positions = []
    start = 0
    while True:
        pos = text.find('_r', start)
        if pos == -1:
            break
        positions.append(pos)
        start = pos + 2

    # 检查每个 _r 前面的字符
    for pos in positions:
        if pos == 0:  # _r 在开头，前面没有字符
            return False

        prev_char = text[pos - 1]
        # 检查前面字符是否是指定的标点符号
        if prev_char not in '，。！…？、」　～':
            return False

    return True


def check_psv_third_column(psv_file_path):
    try:
        with open(psv_file_path, 'r', encoding='utf-8') as file:
            # 使用竖线作为分隔符
            csv_reader = csv.reader(file)

            for row_num, row in enumerate(csv_reader, 1):
                # 只处理双数行（行号从1开始）
                if row_num % 2 != 0:
                    continue

                # 检查行是否有至少3列
                if len(row) < 3:
                    print(f"行 {row_num}: 列数不足，跳过")
                    continue

                third_column = row[2].strip()  # 第三列（索引为2）

                # 按 '_r' 拆分字符串
                parts = third_column.split('_r')

                # 检查每个拆分后的部分是否超过25个字符
                found_long_parts = False
                for part_num, part in enumerate(parts):
                    if len(part) > part_char_len_limit:
                        if not found_long_parts:
                            print(f"行 {row_num} (双数行): '{third_column}'")
                            found_long_parts = True
                        print(f"  拆分部分 {part_num + 1}: '{part}' (长度: {len(part)})")

                # 新的条件：检查 _r 前面是否是，或者。符号
                if "_r" in third_column:
                    if not check_all_r_positions(third_column):
                        print(f"行 {row_num}: {third_column}")

                # 含字母的情况
                if "_r" not in third_column and re.search(r'[a-zA-Z]', third_column):
                    print(third_column)

                if len(row[0]) > title_len_limit:
                    print(f'col1: {row[0]}')
                if len(row[1]) > title_len_limit:
                    print(f'col2: {row[1]}')

    except FileNotFoundError:
        print(f"错误: 找不到文件 '{psv_file_path}'")
    except Exception as e:
        print(f"处理文件时出错: {e}")


def main():
    psv_file_path = "../scripts/tipd_translate_table.csv"
    print(f"检查文件: {psv_file_path}")
    print("=" * 60)

    check_psv_third_column(psv_file_path)


if __name__ == "__main__":
    main()
