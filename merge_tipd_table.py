import csv
from m_logger import *


def interleave_csv_files(file1, file2, output_file):
    """
    将两个CSV文件的内容穿插合并
    """

    log_info(f"Start merge tipd csv files:")
    log_info(f"  file1: {file1}")
    log_info(f"  file2: {file2}")
    log_info(f"  output csv: {output_file}")

    try:
        with open(file1, 'r', encoding='utf-8') as f1, \
                open(file2, 'r', encoding='utf-8') as f2:

            csv_reader1 = csv.reader(f1)
            csv_reader2 = csv.reader(f2)

            # 读取所有行
            rows1 = list(csv_reader1)
            rows2 = list(csv_reader2)

            log_info(f"file1 liens: {len(rows1)}")
            log_info(f"file2 lines: {len(rows2)}")

            with open(output_file, 'w', newline='', encoding='utf-8') as out_file:
                csv_writer = csv.writer(out_file)

                merged_count = 0
                max_lines = max(len(rows1), len(rows2))

                for i in range(max_lines):
                    if i < len(rows1):
                        csv_writer.writerow(rows1[i])
                        merged_count += 1

                    if i < len(rows2):
                        csv_writer.writerow(rows2[i])
                        merged_count += 1

                log_succeed(f"Merge finished, Total lines: {merged_count}")
                log_succeed(f"Save to: {output_file}")

                return True

    except Exception as e:
        log_error(f"Merge error: {e}")
        return False

def main():
    file1 = "scripts/tipd/parse/psv_ja/tips_list.csv"
    file2 = "scripts/tipd/parse/psp_ch/tips_list.csv"
    output_file = "scripts/tipd_translate_table.csv"

    interleave_csv_files(file1, file2, output_file)


if __name__ == "__main__":
    main()