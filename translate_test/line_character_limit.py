import re
import csv
import glob
from pathlib import Path

line_char_limit_len = 28

ignore_lines = [
    # 云选项文案超长. 云选项必然需要进行换行, 所以进行忽略
    36285, 36287, 39208, 39210, 39213, 39508, 39509, 39510, 39795, 40239, 40240, 40241, 42657, 42802,
    37227, 37228, 37229, 37230, 37518, 37519, 37520,

    # 人名不匹配, 这是游戏原始的 Bug, 原游戏人名错误了进行修正
    43670,

    # 七海回答问题时叫的空太全名
    22667,

    # 美咲重复空太对真白说的话
    24707,

    # 分支选项
    19688, 23640
]

ignore_config = {
    # 分支选项
    "SCN_MAIN_2Y_0214__010_after": [53],
    "SCN_MAIN_2Y_0214__020_after": [15],

    # 气泡选项
    "SCN_SNNM_1Y_1126x_020": [64, 66],

    # 原始脚本人名错误纠正
    "SCN_SRYU_2Y_0128x_020": [102],
}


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
        if prev_char not in '，。！…？、」　～―':
            return False

    return True


def check_name(line, row1, row2):
    is_error = False
    if row1 == '椎名ましろ' and not row2 == '椎名真白':
        is_error = True
    elif row1 == '青山七海' and not row2 == '青山七海':
        is_error = True
    elif row1 == '上井草美咲' and not row2 == '上井草美咲':
        is_error = True
    elif row1 == '三鷹仁' and not row2 == '三鹰仁':
        is_error = True
    elif row1 == '赤坂龍之介' and not row2 == '赤坂龙之介':
        is_error = True
    elif row1 == '中野乙羽' and not row2 == '中野乙羽':
        is_error = True
    elif row1 == '神田空太' and not row2 == '神田空太':
        is_error = True
    elif row1 == '千石千尋' and not row2 == '千石千寻':
        is_error = True
    elif row1 == '品川孝一' and not row2 == '品川孝一':
        is_error = True
    elif row1 == 'リタ・エインズワース' and not row2 == '丽塔·爱因兹渥司':
        is_error = True
    elif row1 == '館林総一郎' and not row2 == '馆林总一郎':
        is_error = True
    elif row1 == '姫宮沙織' and not row2 == '姬宫沙织':
        is_error = True
    elif row1 == '神田優子' and not row2 == '神田优子':
        is_error = True
    elif row1 == '白山小春' and not row2 == '白山小春':
        is_error = True
    elif row1 == '宮原大地' and not row2 == '宫原大地':
        is_error = True
    elif row1 == '藤沢和希' and not row2 == '藤泽和希':
        is_error = True
    elif row1 == 'メイドちゃん' and not row2 == '妹抖酱':
        is_error = True
    elif row1 == '虎次郎' and not row2 == '虎次郎':
        is_error = True
    elif row1 == '鳥沢留美' and not row2 == '鸟泽留美':
        is_error = True
    elif row1 == 'おじさん' and not row2 == '大叔':
        is_error = True
    elif row1 == 'おばさん' and not row2 == '大婶':
        is_error = True

    if is_error and line not in ignore_lines:
        print(f"行 {line} 人名错误 => {row2}, 原始 => {row1}")


def check_call(last_content, now_content):
    # 校验空太是否叫中野同学
    if last_content == "神田空太" and "中野" in now_content and "同学" not in now_content and "同～学" not in now_content and "中野乙羽" not in now_content:
        print(now_content)

    # 校验空太是否叫仁学长
    # if last_content == "神田空太" and "仁" in now_content and "学长" not in now_content and "学～长" not in now_content:
    #     print(row[2])

    # 校验美咲是否叫乙喵
    if last_content == "上井草美咲" and "乙羽" in now_content and "乙羽笔记" not in now_content and "乙喵" not in now_content:
        print(now_content)

    # 校验美咲是否叫小真白
    if last_content == "上井草美咲" and "真白" in now_content and "小真白" not in now_content:
        print(now_content)

    # 校验美咲是否叫小七海
    if last_content == "上井草美咲" and "七海" in now_content and "小七海" not in now_content:
        print(now_content)

    # 校验美咲是否叫 Ｄｒａｇｏｎ
    if last_content == "上井草美咲" and "龙" in now_content and "Ｄｒａｇｏｎ" not in now_content:
        print(now_content)

    # 校验七海是否叫小优子
    if last_content == "青山七海" and "优子" in now_content and "小" not in now_content:
        print(now_content)

    # 校验七海是否叫神田君
    if last_content == "青山七海" and "神田" in now_content and "君" not in now_content:
        print(now_content)

    # 校验七海是否叫中野同学
    if last_content == "青山七海" and "中野" in now_content and "同学" not in now_content:
        print(now_content)


def check_csv_third_column(csv_file_path):
    """
    读取CSV文件的第三列，按'_r'拆分，检查是否有超过28个字符的情况
    """
    csv_file_steam = Path(csv_file_path).stem
    
    try:
        with open(csv_file_path, 'r', encoding='utf-8') as file:
            csv_reader = csv.reader(file)

            line_count = 0
            count = 1
            last_row = ''
            for row_num, row in enumerate(csv_reader, 1):
                line_count += 1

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
                    if ignore_config.get(csv_file_steam):
                        if not check_all_r_positions(third_column) and row_num not in ignore_config[
                            csv_file_steam]:
                            print(f"行 {row_num}: {third_column}")
                    elif not check_all_r_positions(third_column) and row_num not in ignore_lines:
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

                # 可能是选项的情况
                if row[1].count("_r") >= 3 and row[1].count("_r") != row[2].count("_r"):
                    print(row[2])

                # 按 '_r' 拆分字符串
                parts = third_column.split('_r')

                # 检查每个拆分后的部分是否超过28个字符
                for part_num, part in enumerate(parts):
                    if len(part) > line_char_limit_len:
                        print(f"行 {row_num}: '{third_column}'")
                        break  # 只打印一次该行

                # 校验名称翻译是否正确
                if not ignore_config.get(csv_file_steam) or (row_num not in ignore_config.get(csv_file_steam)):
                    check_name(row_num, row[1], row[2])

                # 校验叫法
                if row_num not in ignore_lines:
                    check_call(last_row, row[2])

                # 拆分两句展示的情况
                if row[2].endswith("，▼"):
                    print(row[2])

                # 异常情况, 出现多个停顿符号
                if row[2].count("▼") > 1:
                    print(row[2])

                # 意外丢失暂停符的情况
                if row[1].endswith("▼") and not row[2].endswith("▼"):
                    print(row[2])

                last_row = row[2]

            if count > 1:
                print(f"总计 {count} 行")

            # if line_count != 44821:
            #     print("翻译文件丢失数据, 请检查是否删除了行")

    except FileNotFoundError:
        print(f"错误: 找不到文件 '{csv_file_path}'")
    except Exception as e:
        print(f"处理文件时出错: {e}")


def main():
    files = glob.glob("../scripts/ssb/final/*.csv")
    for file in files:
        # csv_file_path = "../scripts/ssb_translate_table.csv"
        csv_file_path = file
        print(f"\n\n检查文件: {csv_file_path}")
        print("=" * 50)

        check_csv_third_column(csv_file_path)


if __name__ == "__main__":
    main()
