import os
import csv
from m_logger import *
from tipd_extractor import decode_string


def process_cmed_file(input_file, output_csv):
    """
    处理 cmed 文件，按照特定规则读取数据并写入CSV
    """

    log_info(f"Start processing: {input_file}")

    try:
        with open(input_file, 'rb') as f:
            # 获取文件大小
            file_size = os.path.getsize(input_file)
            log_info(f"file size: {file_size} bytes")

            # 跳过前 12 字节
            f.read(12)

            record_count = 0
            csv_data = []

            while True:
                current_pos = f.tell()
                if current_pos >= file_size:
                    break

                # parse name
                name_data = f.read(64)
                if len(name_data) < 64:
                    break
                name = decode_string(name_data)

                # parse comment
                comment_data = f.read(256)
                if len(comment_data) < 256:
                    break
                comment = decode_string(comment_data)

                # skip desc table part
                # last content only has 24 bytes
                f.read(28)

                # 添加到数据列表
                csv_data.append([name, comment])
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


def batch_process_cmed_files(input_dir, output_dir):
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

        success = process_cmed_file(input_path, output_path)

        if success:
            success_count += 1
        else:
            failed_files.append(filename)

        log_info("-" * 40)


base_origin_dir = "scripts/cmed/origin"
base_csv_dir = "scripts/cmed/parse"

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
        batch_process_cmed_files(
            input_dir=config["input_dir"],
            output_dir=config["output_dir"],
        )


if __name__ == "__main__":
    main()