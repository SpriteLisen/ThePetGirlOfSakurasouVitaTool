import csv


def process_csv_files():
    # 读取psp-ja-decode.csv，建立第二列到第一列的映射
    ja_mapping = {}
    with open('eboot/psp-ja-decode.csv', 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        for row in reader:
            if len(row) >= 2 and row[1].strip():  # 确保有第二列且不为空
                ja_mapping[row[1]] = row[0]

    # 读取psp-decode.csv，建立第一列到第二列的映射
    psp_mapping = {}
    with open('eboot/psp-decode.csv', 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        for row in reader:
            if len(row) >= 2 and row[0].strip():  # 确保有第一列且不为空
                psp_mapping[row[0]] = row[1]

    # 读取并处理psv-decode.csv
    updated_rows = []
    updated_count = 0

    with open('eboot/psv-decode.csv', 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        for row in reader:
            if len(row) >= 2:
                psv_second_col = row[1]

                # 如果psv第二列在psp-ja的映射中
                if psv_second_col in ja_mapping:
                    ja_first_col = ja_mapping[psv_second_col]

                    # 如果psp-ja第一列在psp的映射中
                    if ja_first_col in psp_mapping:
                        # 确保行有足够的列
                        while len(row) < 3:
                            row.append('')
                        row[2] = psp_mapping[ja_first_col]
                        updated_count += 1

            updated_rows.append(row)

    # 保存修改后的psv-decode.csv
    with open('psv-decode-modified.csv', 'w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerows(updated_rows)

    print(f"处理完成！成功更新 {updated_count} 行数据")
    print("结果已保存到 psv-decode-modified.csv")


if __name__ == "__main__":
    process_csv_files()