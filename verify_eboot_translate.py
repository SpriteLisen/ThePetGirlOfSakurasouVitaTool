import csv
import re


def check_psv_file():
    with open('eboot/psv-decode-modified.csv', 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        rows = list(reader)

    print("=== 检查纯数字情况 ===")
    pure_digit_count = 0

    for i, row in enumerate(rows, 1):
        if len(row) >= 3 and row[2].strip():  # 确保有第三列且不为空
            third_col = row[2].strip()
            # 检查第三列是否为纯数字
            if re.match(r'^\d+$', third_col):
                if len(row) >= 2 and row[1].strip():  # 确保有第二列且不为空
                    print(f"行 {i}: {row[1]}")
                    pure_digit_count += 1

    print(f"共发现 {pure_digit_count} 行第三列为纯数字\n")

    print("=== 检查长度情况 ===")
    length_exceed_count = 0

    for i, row in enumerate(rows, 1):
        if len(row) >= 3 and row[2].strip() and len(row) >= 2 and row[1].strip():
            third_col = row[2]
            second_col = row[1]

            # 检查第三列长度是否大于第二列长度
            if len(third_col) > len(second_col):
                print(f"行 {i}: {second_col}")
                print(f"  第二列长度: {len(second_col)}, 第三列长度: {len(third_col)}")
                length_exceed_count += 1

    print(f"共发现 {length_exceed_count} 行第三列长度大于第二列长度")


if __name__ == "__main__":
    check_psv_file()