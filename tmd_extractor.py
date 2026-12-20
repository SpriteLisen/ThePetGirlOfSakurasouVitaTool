import os
import csv
from m_logger import *
from tipd_extractor import decode_string


def process_tmd_file(input_file, output_csv):
    """
    处理 tmd 文件，按照特定规则读取数据并写入CSV
    """

    log_info(f"Start processing: {input_file}")

    try:
        with open(input_file, 'rb') as f:
            # 获取文件大小
            file_size = os.path.getsize(input_file)
            log_info(f"file size: {file_size} bytes")

            # 跳过前 8 字节
            f.read(8)

            record_count = 0
            csv_data = []

            while True:
                current_pos = f.tell()
                if current_pos >= file_size:
                    break

                # parse team name
                team_name_data = f.read(64)
                if len(team_name_data) < 64:
                    break
                team_name = decode_string(team_name_data)

                # parse project name
                project_name_data = f.read(64)
                if len(project_name_data) < 64:
                    break
                project_name = decode_string(project_name_data)

                # parse game type
                game_type_data = f.read(64)
                if len(game_type_data) < 64:
                    break
                game_type = decode_string(game_type_data)

                # skip desc table part
                f.read(96)

                # 添加到数据列表
                csv_data.append([team_name, project_name, game_type])
                record_count += 1

            log_info(f"All load {record_count} records")

            # 写入CSV文件
            with open(output_csv, 'w', newline='', encoding='utf-8') as csvfile:
                csv_writer = csv.writer(csvfile)
                # 写入数据
                csv_writer.writerows(csv_data)

            log_succeed(f"Save to: {output_csv}")
            log_info(f"CSV has {record_count} records")

            return True

    except Exception as e:
        log_error(f"Processing Error: {e}")
        return False


def batch_process_tmd_files(input_dir, output_dir):
    """
    批量处理文件夹中的所有文件

    参数:
    input_dir: 输入文件夹路径
    output_dir: 输出文件夹路径
    """

    # 确保输出目录存在
    os.makedirs(output_dir, exist_ok=True)

    # 获取所有文件
    all_files = [f for f in os.listdir(input_dir) if os.path.isfile(os.path.join(input_dir, f))]

    log_info(f"Find {len(all_files)} files...")
    log_info("=" * 60)

    success_count = 0
    failed_files = []

    for i, filename in enumerate(all_files, 1):
        log_info(f"\n[{i}/{len(all_files)}] processing: {filename}")

        input_path = os.path.join(input_dir, filename)

        # 生成输出文件名（保持原文件名，扩展名改为.csv）
        base_name = os.path.splitext(filename)[0]
        output_path = os.path.join(output_dir, f"{base_name}.csv")

        success = process_tmd_file(input_path, output_path)

        if success:
            success_count += 1
        else:
            failed_files.append(filename)

        log_info("-" * 40)


base_origin_dir = "scripts/tmd/origin"
base_csv_dir = "scripts/tmd/parse"

configs = [
    {
        "input_dir": f"{base_origin_dir}/psp_ch",
        "output_dir": f"{base_csv_dir}/psp_ch",
    },
    {
        "input_dir": f"{base_origin_dir}/psv_ja",
        "output_dir": f"{base_csv_dir}/psv_ja",
    }
]

def main():
    for config in configs:
        batch_process_tmd_files(
            input_dir=config["input_dir"],
            output_dir=config["output_dir"],
        )


if __name__ == "__main__":
    main()