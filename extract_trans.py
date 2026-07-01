import os
import csv
import glob
from pathlib import Path

if __name__ == "__main__":
    csv_files = sorted(glob.glob("scripts/ssb/parse/psv_ja/*.csv"))

    trans_point = 0
    with open("scripts/ssb_translate_table.csv", "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        all_trans = list(reader)

    output_path = "scripts/ssb/extract"
    Path(output_path).mkdir(parents=True, exist_ok=True)

    for csv_file in csv_files:
        file_name = Path(csv_file).stem

        with open(csv_file, "r", encoding="utf-8") as f:
            reader = csv.reader(f)

            filtered_data = []
            start = False
            for row in reader:
                col1 = row[0].strip() if len(row) > 0 else ""
                col2 = row[1].strip() if len(row) > 1 else ""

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
                    start = True
                    continue

                # 跳过 ★★★ 备注内容
                if "★★★" in col2:
                    continue

                # 跳过 padding 数据
                if "* padding" in col2:
                    continue

                if start:
                    filtered_data.append((col1, col2))

            final_data = []

            for p, ja in filtered_data:
                now_content = all_trans[trans_point]
                if p == now_content[0] and ja == now_content[1]:
                    final_data.append(
                        (p, ja, now_content[2])
                    )

                trans_point += 1

            with open(
                    os.path.join(output_path, file_name + ".csv"), "w", newline='', encoding="utf-8"
            ) as f:
                writer = csv.writer(f)
                for p, ja, ch in final_data:
                    writer.writerow([p.strip(), ja.strip(), ch.strip()])

            print(f"{file_name} saved. data: {len(final_data)}")
