import struct
import csv
import os
import glob
from typing import List, Tuple
from m_logger import *


class SSBFileRebuilder:
    def __init__(self):
        self.separator_pattern = bytes([
            0x00, 0x00, 0x00, 0x00, 0x0A, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00
        ])

    def find_last_separator_position(self, data: bytes) -> int:
        """找到最后一个分隔符的位置"""
        pattern = self.separator_pattern
        pattern_length = len(pattern)
        last_position = -1

        # 从后往前搜索，找到最后一个匹配的位置
        for i in range(len(data) - pattern_length, -1, -1):
            if data[i:i + pattern_length] == pattern:
                last_position = i + pattern_length  # 返回分隔符结束的位置
                break

        return last_position

    def calculate_dynamic_padding(self, string_length: int, string_content: str, line_number: int) -> int:
        """
        SSB文件动态补齐规则
        根据字符串内容和行号决定补齐策略
        """
        # 计算基础块数（向上取整）
        base_blocks = (string_length + 3) // 4
        base_padding = base_blocks * 4 - string_length

        # 前 23 行: size / 4 + 2 向下取整
        if line_number <= 23:
            length_in_blocks = string_length / 4
            target_blocks = int(length_in_blocks + 2)
            target_length = target_blocks * 4
            padding_needed = target_length - string_length
            return padding_needed

        # 特定模式：只向上取整
        # elif line_number == 24 or (string_content.startswith(" START : ") or
        #                            string_content.endswith(".hca") or
        #                            string_content.startswith(" END   : ")):
        #     return base_padding

        # 其他情况：size / 4 + 1 向下取整
        else:
            length_in_blocks = string_length / 4
            target_blocks = int(length_in_blocks + 1)
            target_length = target_blocks * 4
            padding_needed = target_length - string_length
            return padding_needed

    def read_csv_data(self, csv_file: str) -> List[Tuple[int, str]]:
        """读取CSV文件，返回指针偏移和字符串内容的列表"""
        csv_data = []
        try:
            with open(csv_file, 'r', encoding='utf-8') as f:
                csv_reader = csv.reader(f)
                next(csv_reader)  # 跳过标题行

                for row in csv_reader:
                    if len(row) >= 2:
                        # 解析指针偏移（从 "0x00000000" 格式解析）
                        pointer_offset_str = row[0].strip()
                        if pointer_offset_str.startswith('0x'):
                            pointer_offset = int(pointer_offset_str, 16)
                        else:
                            pointer_offset = int(pointer_offset_str)

                        # 恢复换行符（从 _r 恢复为 \n）
                        text_content = row[1].replace('_r', '\n')

                        csv_data.append((pointer_offset, text_content))

            log_succeed(f"成功读取CSV文件: {len(csv_data)} 行数据")
            return csv_data

        except Exception as e:
            log_error(f"读取CSV文件失败: {e}")
            return []

    def rebuild_ssb_file(self, original_ssb: str, csv_file: str, output_ssb: str) -> bool:
        """
        重建SSB文件
        original_ssb: 原始SSB文件路径
        csv_file: 包含修改后字符串的CSV文件
        output_ssb: 输出SSB文件路径
        """
        try:
            log_info(f"开始重建SSB文件")
            log_info(f"原始文件: {original_ssb}")
            log_info(f"CSV文件: {csv_file}")
            log_info(f"输出文件: {output_ssb}")

            # 读取原始SSB文件
            with open(original_ssb, 'rb') as f:
                original_data = f.read()

            log_info(f"原始文件大小: {len(original_data)} 字节")

            # 找到最后一个分隔符的位置
            separator_pos = self.find_last_separator_position(original_data)
            if separator_pos == -1:
                log_error("错误: 未找到分隔符模式")
                return False

            log_info(f"找到分隔符位置: 0x{separator_pos:08X}")

            # 保留原始文件的前半部分（包括分隔符）
            preserved_data = original_data[:separator_pos]
            log_info(f"保留数据大小: {len(preserved_data)} 字节")

            # 读取CSV数据
            csv_data = self.read_csv_data(csv_file)
            if not csv_data:
                log_error("CSV数据为空")
                return False

            # 创建输出文件
            os.makedirs(os.path.dirname(output_ssb), exist_ok=True)

            with open(output_ssb, 'wb') as f:
                # 1. 写入保留的原始数据
                f.write(preserved_data)
                current_position = len(preserved_data)

                log_info(f"已写入保留数据，当前位置: 0x{current_position:08X}")

                # 2. 更新指针表并写入新字符串
                line_number = 0

                start_append_padding_mode = False
                last_content = ''

                for pointer_offset, text_content in csv_data:
                    line_number += 1

                    # 检查指针偏移是否在保留数据范围内
                    if pointer_offset >= len(preserved_data):
                        log_warn(f"指针偏移 0x{pointer_offset:08X} 超出保留数据范围，跳过")
                        continue

                    # 到脚本结尾就关闭补齐模式
                    if start_append_padding_mode and text_content.startswith(" END   : "):
                        start_append_padding_mode = False

                    # 编码字符串为UTF-8字节
                    text_bytes = text_content.encode('utf-8')
                    text_length = len(text_bytes)

                    # 计算需要的填充字节数
                    padding_needed = self.calculate_dynamic_padding(text_length, text_content, line_number)

                    # 开启追加模式, 且连续两行都是文案, 同时连续两行不是相同文案时, 则多往前追加 4 bytes 的对齐数据
                    append_padding = False
                    if start_append_padding_mode and not last_content.endswith(".hca") and not text_content.endswith(".hca") and text_content != last_content:
                        padding_needed += 4
                        append_padding = True

                    # 计算新字符串的位置（以指针单位计算）
                    new_pointer_value = current_position // 4

                    # 更新指针表（在保留数据中修改）
                    preserved_data = self.update_pointer_in_data(preserved_data, pointer_offset, new_pointer_value)

                    # 写入字符串数据
                    f.write(text_bytes)
                    current_position += text_length

                    # 写入填充字节（全是0x00）
                    if padding_needed > 0:
                        padding_bytes = b'\x00' * padding_needed
                        f.write(padding_bytes)
                        current_position += padding_needed

                    # 看前面是否多追加了 padding
                    if append_padding:
                        last_content = ".hca"
                    else:
                        last_content = text_content

                    # 忽略前置数据, 前置数据不开启补齐模式, 只有内容数据才进行补齐
                    if not start_append_padding_mode and text_content.endswith(".hca"):
                        start_append_padding_mode = True


                    # log_info(f"行{line_number:3d}: 指针0x{pointer_offset:08X} -> 位置0x{current_position:08X} "
                    #          f"(长度:{text_length}, 填充:{padding_needed})")

                log_succeed(f"所有字符串写入完成，最终文件大小: {current_position} 字节")

            # 重新写入更新后的保留数据（包含修改后的指针表）
            with open(output_ssb, 'r+b') as f:
                f.seek(0)
                f.write(preserved_data)

            log_succeed(f"SSB文件重建完成: {output_ssb}")
            return True

        except Exception as e:
            log_error(f"重建SSB文件时出错: {e}")
            return False

    def update_pointer_in_data(self, data: bytes, offset: int, new_pointer_value: int) -> bytes:
        """在数据中更新指定位置的指针值"""
        # 将数据转换为bytearray以便修改
        data_array = bytearray(data)

        # 将新的指针值编码为4字节小端序
        new_pointer_bytes = struct.pack('<I', new_pointer_value)

        # 更新指针值
        for i, byte_val in enumerate(new_pointer_bytes):
            if offset + i < len(data_array):
                data_array[offset + i] = byte_val

        return bytes(data_array)


def batch_rebuild_ssb_files(
        origin_dir: str,
        csv_dir: str,
        output_dir: str,
):
    """批量重建SSB文件"""
    rebuilder = SSBFileRebuilder()

    # 确保输出目录存在
    os.makedirs(output_dir, exist_ok=True)

    # 查找所有.csv文件
    csv_files = glob.glob(f"{csv_dir}/*.csv")

    if not csv_files:
        log_error(f"在 {csv_dir} 文件夹中未找到任何 .csv 文件")
        return

    log_info(f"找到 {len(csv_files)} 个 .csv 文件，开始重建...")
    log_info("=" * 50)

    success_count = 0
    failed_files = []

    for i, csv_file in enumerate(csv_files, 1):
        log_info(f"\n[{i}/{len(csv_files)}] ")

        # 生成对应的文件名
        base_name = os.path.splitext(os.path.basename(csv_file))[0]
        original_ssb = os.path.join(origin_dir, f"{base_name}.ssb")
        output_ssb = os.path.join(output_dir, f"{base_name}.ssb")

        # 检查原始SSB文件是否存在
        if not os.path.exists(original_ssb):
            log_warn(f"原始SSB文件不存在: {original_ssb}，跳过")
            failed_files.append(csv_file)
            continue

        # 重建文件
        success = rebuilder.rebuild_ssb_file(original_ssb, csv_file, output_ssb)

        if success:
            success_count += 1
        else:
            failed_files.append(csv_file)

        log_info("-" * 30)

    # 显示最终统计
    log_info("\n" + "=" * 50)
    log_info("批量重建完成!")
    log_succeed(f"成功重建: {success_count}/{len(csv_files)} 个文件")

    if failed_files:
        log_info(f"失败的文件:")
        for failed_file in failed_files:
            log_warn(f"  - {failed_file}")


base_origin_dir = "scripts/ssb/origin"
base_csv_dir = "scripts/ssb/parse"
base_rebuild_dir = "scripts/ssb/rebuild"

configs = [
    {
        "origin_dir": f"{base_origin_dir}/psp_ch",
        "csv_dir": f"{base_csv_dir}/psp_ch",
        "output_dir": f"{base_rebuild_dir}/psp_ch",
    },
    {
        "origin_dir": f"{base_origin_dir}/psv_ja",
        "csv_dir": f"{base_csv_dir}/psv_ja",
        "output_dir": f"{base_rebuild_dir}/psv_ja",
    }
]

if __name__ == "__main__":
    for config in configs:
        batch_rebuild_ssb_files(
            origin_dir=config["origin_dir"],
            csv_dir=config["csv_dir"],
            output_dir=config["output_dir"],
        )
