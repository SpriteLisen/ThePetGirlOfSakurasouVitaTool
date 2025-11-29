import re
import csv

line_char_limit_len = 28


def clean_placeholder_text(text):
    """
    清理文本：移除 †数字‡ 模式和单独的 ‡ 符号
    """
    # 匹配 †数字‡ 模式，数字长度不固定
    pattern1 = r'†\d+‡'

    # 匹配单独的 ‡ 符号
    pattern2 = r'‡'

    # 先替换 †数字‡ 模式
    cleaned = re.sub(pattern1, '', text)

    # 再替换单独的 ‡ 符号
    cleaned = re.sub(pattern2, '', cleaned)

    return cleaned.strip().replace("▼", '')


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


def check_csv_third_column(csv_file_path):
    """
    读取CSV文件的第三列，按'_r'拆分，检查是否有超过28个字符的情况
    """
    try:
        with open(csv_file_path, 'r', encoding='utf-8') as file:
            csv_reader = csv.reader(file)

            count = 1
            for row_num, row in enumerate(csv_reader, 1):
                # 检查行是否有至少3列
                if len(row) < 3:
                    continue

                third_column = clean_placeholder_text(row[2])  # 第三列（索引为2）

                if not row[2]:
                    print(row[1])

                # if "_r" in third_column and len(third_column.replace("_r", "")) <= line_char_limit_len:
                #     print(third_column)

                # 新的条件：检查 _r 前面是否是，或者。符号
                if "_r" in third_column:
                    if not check_all_r_positions(third_column):
                        print(f"行 {row_num}: {third_column}")

                # 原文有快捷引用, 但译文没有的情况
                if "†" in row[1] and "†" not in row[2]:
                    print(row[2])
                    count += 1

                # 引用格式错误的情况
                if "‡" in row[2] and row[2].count('‡') <= 1:
                    print(row[2])

                # 含字母的情况
                if "_r" not in row[2] and re.search(r'[a-zA-Z]', row[2]):
                    print(row[2])

                # 按 '_r' 拆分字符串
                parts = third_column.split('_r')

                # 检查每个拆分后的部分是否超过28个字符
                for part_num, part in enumerate(parts):
                    if len(part) > line_char_limit_len:
                        print(f"行 {row_num}: '{third_column}'")
                        break  # 只打印一次该行

            if count > 1:
                print(f"总计 {count} 行")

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
