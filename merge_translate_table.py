import os
import csv
import glob
from m_logger import *

# 跳过不处理的行数
skip_lines = 49

def process_csv_files(folder1, folder2, output_file):
    """
    处理两个文件夹中的CSV文件，将所有结果输出到统一的CSV文件

    参数:
    folder1: 第一个文件夹路径（保留第一列和第二列）
    folder2: 第二个文件夹路径（提供第三列数据）
    output_file: 输出结果文件路径
    """

    # 获取两个文件夹中的所有CSV文件（按文件名排序）
    csv_files1 = sorted(glob.glob(os.path.join(folder1, "*.csv")))
    csv_files2 = sorted(glob.glob(os.path.join(folder2, "*.csv")))

    # 提取文件名用于匹配
    file_names1 = {os.path.basename(f): f for f in csv_files1}
    file_names2 = {os.path.basename(f): f for f in csv_files2}

    # 找出两个文件夹中都存在的同名文件
    common_files = set(file_names1.keys()) & set(file_names2.keys())

    if not common_files:
        log_error("两个文件夹中没有同名的CSV文件")
        return

    log_info(f"找到 {len(common_files)} 对同名CSV文件:")
    for file in sorted(common_files):
        log_info(f"  - {file}")

    # 创建输出文件并写入表头
    os.makedirs(os.path.dirname(output_file) if os.path.dirname(output_file) else '.', exist_ok=True)

    # 处理每个文件对，将所有结果写入统一的输出文件
    processed_count = 0
    skipped_count = 0
    total_rows = 0

    with open(output_file, 'w', newline='', encoding='utf-8') as out_file:
        writer = csv.writer(out_file)
        # 写入表头
        # writer.writerow(['第一列', '第二列', '第三列', '来源文件'])

        for file_name in sorted(common_files):
            file1_path = file_names1[file_name]
            file2_path = file_names2[file_name]

            log_info(f"\n处理文件: {file_name}")

            try:
                # 读取第一个文件
                with open(file1_path, 'r', newline='', encoding='utf-8') as f1:
                    reader1 = csv.reader(f1)
                    rows1 = list(reader1)

                # 读取第二个文件
                with open(file2_path, 'r', newline='', encoding='utf-8') as f2:
                    reader2 = csv.reader(f2)
                    rows2 = list(reader2)

                # 跳过前 skip_lines 行
                if len(rows1) > skip_lines:
                    rows1 = rows1[skip_lines:]
                else:
                    log_warn(f"  ⚠️ 文件1行数不足{skip_lines}行，跳过")
                    skipped_count += 1
                    continue

                if len(rows2) > skip_lines:
                    rows2 = rows2[skip_lines:]
                else:
                    log_warn(f"  ⚠️ 文件2行数不足{skip_lines}行，跳过")
                    skipped_count += 1
                    continue

                # 从第一个文件提取第一列和第二列，并应用过滤条件
                filtered_data = []
                for row in rows1:
                    if len(row) < 2:
                        continue  # 跳过列数不足的行

                    col1 = row[0].strip() if len(row) > 0 else ""
                    col2 = row[1].strip() if len(row) > 1 else ""

                    # 检查过滤条件
                    if not col1 or not col2:
                        continue  # 跳过空数据

                    # 跳过以 START : 或 END : 开头的内容
                    if col2.startswith('START :') or col2.startswith('END   :'):
                        continue

                    # 跳过以 .hca 结尾的内容
                    if col2.lower().endswith('.hca'):
                        continue

                    # 跳过以 .adx 结尾的内容
                    if col2.lower().endswith('.adx'):
                        continue

                    # 跳过分割线
                    if col2.lower().startswith('-----------------------------------'):
                        continue

                    # 跳过 ★★★ 备注内容
                    if "★★★" in col2:
                        continue

                    # 跳过 padding 数据
                    if "* padding" in col2:
                        continue

                    filtered_data.append((col1, col2))

                if not filtered_data:
                    log_warn(f"  ⚠️ 文件1没有符合条件的数据，跳过")
                    skipped_count += 1
                    continue

                # 从第二个文件创建查找字典（第一列 -> 第二列）
                lookup_dict = {}
                for row in rows2:
                    if len(row) < 2:
                        continue
                    key = row[0].strip() if len(row) > 0 else ""
                    value = row[1].strip() if len(row) > 1 else ""
                    if key:  # 只有key不为空时才添加到字典
                        lookup_dict[key] = value

                # 写入结果数据到统一文件
                file_rows = 0
                matched_count = 0

                for col1, col2 in filtered_data:
                    # 在第二个文件中查找匹配的第一列
                    col3 = lookup_dict.get(col1, "")  # 如果找不到，第三列为空
                    if col3:
                        matched_count += 1

                    # 写入一行结果，包含来源文件名
                    # writer.writerow([col1, col2, col3, file_name])
                    writer.writerow([col1, col2, col3])
                    file_rows += 1
                    total_rows += 1

                log_succeed(f"  ✓ 处理完成:")
                log_info(f"    - 原始数据行数: {len(rows1)}")
                log_info(f"    - 过滤后行数: {len(filtered_data)}")
                log_info(f"    - 成功匹配行数: {matched_count}")
                log_info(f"    - 写入总文件行数: {file_rows}")

                processed_count += 1

            except Exception as e:
                log_error(f"  ✗ 处理文件时出错: {e}")
                skipped_count += 1
                continue

    # 统计报告
    log_info("\n" + "=" * 60)
    log_info("处理完成统计:")
    log_info("=" * 60)
    log_info(f"总文件对: {len(common_files)}")
    log_info(f"成功处理: {processed_count}")
    log_info(f"跳过处理: {skipped_count}")
    log_info(f"总输出行数: {total_rows}")
    log_info(f"输出文件: {output_file}")

    # 显示只在其中一个文件夹中存在的文件
    only_in_folder1 = set(file_names1.keys()) - set(file_names2.keys())
    only_in_folder2 = set(file_names2.keys()) - set(file_names1.keys())

    if only_in_folder1:
        log_warn(f"\n只在第一个文件夹中存在的文件 ({len(only_in_folder1)} 个):")
        for file in sorted(only_in_folder1):
            log_info(f"  - {file}")

    if only_in_folder2:
        log_warn(f"\n只在第二个文件夹中存在的文件 ({len(only_in_folder2)} 个):")
        for file in sorted(only_in_folder2):
            log_info(f"  - {file}")


def main():
    # 获取用户输入的文件夹路径
    folder1 = "scripts/ssb/parse/psv_ja/"
    folder2 = "scripts/ssb/parse/psp_ch/"
    output_file = "scripts/ssb_translate_table.csv"

    # 检查输入文件夹是否存在
    for folder in [folder1, folder2]:
        if not os.path.exists(folder):
            log_error(f"错误: 文件夹 '{folder}' 不存在！")
            return
        if not os.path.isdir(folder):
            log_error(f"错误: '{folder}' 不是一个文件夹！")
            return

    # 执行处理
    process_csv_files(folder1, folder2, output_file)


if __name__ == "__main__":
    main()