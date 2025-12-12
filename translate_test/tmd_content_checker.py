import re
import csv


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

                title = row[1]

                content = title
                if len(content.encode("utf8")) > 3 * 10:
                    print(f'[{row_num} 超字数] => {content}')

    except FileNotFoundError:
        print(f"错误: 找不到文件 '{psv_file_path}'")
    except Exception as e:
        print(f"处理文件时出错: {e}")


def main():
    psv_file_path = "../scripts/tmd_translate_table.csv"
    print(f"检查文件: {psv_file_path}")
    print("=" * 60)

    check_psv_third_column(psv_file_path)


if __name__ == "__main__":
    main()
