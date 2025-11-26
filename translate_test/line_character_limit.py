import csv

line_char_limit_len = 28

def check_csv_third_column(csv_file_path):
    """
    读取CSV文件的第三列，按'_r'拆分，检查是否有超过28个字符的情况
    """
    try:
        with open(csv_file_path, 'r', encoding='utf-8') as file:
            csv_reader = csv.reader(file)

            for row_num, row in enumerate(csv_reader, 1):
                # 检查行是否有至少3列
                if len(row) < 3:
                    continue

                third_column = row[2].strip().replace("▼", '')  # 第三列（索引为2）

                # 按 '_r' 拆分字符串
                parts = third_column.split('_r')

                # 检查每个拆分后的部分是否超过28个字符
                for part_num, part in enumerate(parts):
                    if len(part) > line_char_limit_len:
                        print(f"行 {row_num}: '{third_column}'")
                        break  # 只打印一次该行

    except FileNotFoundError:
        print(f"错误: 找不到文件 '{csv_file_path}'")
    except Exception as e:
        print(f"处理文件时出错: {e}")


def main():
    csv_file_path = "../scripts/ssb_translate_table.csv"
    print(f"检查文件: {csv_file_path}")
    print("=" * 50)

    check_csv_third_column(csv_file_path)


if __name__ == "__main__":
    main()