import struct
import csv
import os
import glob
from typing import Tuple
from m_logger import *


class SSBFileProcessor:
    def __init__(self):
        self.pointer_data = []  # 存储指针和对应的文本数据

        # 目前发现需要翻译的文案都集中在最后一次出现序列的位置之后
        self.separator_pattern = bytes(
            [
                0x00, 0x00, 0x00, 0x00, 0x0A, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00
            ]
        )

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

    def read_string_until_null(self, data: bytes, start_pos: int) -> Tuple[str, int]:
        """从指定位置读取字符串，直到遇到0x00"""

        # 指定读取的数据前一位不是 00, 则说明是错误数据, 从中间跳进去的
        # 不理解为何原始数据中会有这种错误数据
        # 备注：发现这种数据是补齐位, 他在表头有标记哪里是多余的补齐位, 然后才进行的数据补齐, 其他的情况都是直接按照 4 字节补齐的

        if start_pos > 0 and data[start_pos - 1] != 0x00:
            return '', 0

        string_bytes = []
        pos = start_pos

        while pos < len(data):
            byte_val = data[pos]
            if byte_val == 0x00:
                break
            string_bytes.append(byte_val)
            pos += 1

        try:
            string_text = bytes(string_bytes).decode('utf-8')
        except UnicodeDecodeError:
            # string_text = f"[无法解码的二进制数据: {bytes(string_bytes).hex()}]"
            return '', 0

        return string_text, pos - start_pos

    def detect_padding_region(self, data: bytes, start_pos: int) -> Tuple[str, int]:
        """
        检测填充区域
        返回填充区域描述和填充字节数
        """
        pos = start_pos
        padding_count = 0

        # 统计连续的0x00字节
        while pos < len(data) and data[pos] == 0x00:
            padding_count += 1
            pos += 1

        if padding_count > 0:
            # 计算填充块数（4字节对齐）
            blocks = padding_count // 4
            remaining = padding_count % 4

            if remaining == 0:
                # 完整的4字节倍数
                return f"{blocks} * padding", padding_count
            else:
                # 不完整的填充
                return f"{blocks} * padding + {remaining} bytes", padding_count
        else:
            return "", 0

    def is_script_end_marker(self, text: str) -> bool:
        """
        检测是否是脚本结束标记
        规则：两个连续的 " END   : " 开头 + 一行 "-----------------------------------" 开头
        """
        # 检查是否是 " END   : " 开头
        if text.startswith(" END   : "):
            return True

        # 检查是否是分割线
        if text.startswith("-----------------------------------"):
            return True

        return False

    def process_file(self, input_file: str, output_dir: str, output_csv: str = None):
        """处理SSB文件"""
        if output_csv is None:
            base_name = os.path.splitext(os.path.basename(input_file))[0]
            # 确保输出目录存在
            os.makedirs(output_dir, exist_ok=True)
            output_csv = os.path.join(output_dir, f"{base_name}.csv")

        log_info(f"正在处理文件: {input_file}")

        # 使用更精确的脚本结束检测
        end_marker_count = 0  # 记录 " END   : " 的数量
        found_end_split = False  # 是否找到分割线
        script_ended = False  # 脚本是否已结束

        try:
            # 读取整个文件
            with open(input_file, 'rb') as f:
                file_data = f.read()

            log_info(f"文件大小: {len(file_data)} 字节")

            # 找到最后一个分隔符的位置
            separator_pos = self.find_last_separator_position(file_data)

            if separator_pos == -1:
                log_error("错误: 未找到分隔符模式")
                return False

            log_info(f"找到分隔符位置: 0x{separator_pos:08X}")

            # 指针记录表区域：从文件开始到分隔符之前
            pointer_table_data = file_data[:separator_pos]

            # 处理指针表
            self.pointer_data = []
            pointer_count = len(pointer_table_data) // 4

            log_info(f"指针表大小: {len(pointer_table_data)} 字节, 预计指针数量: {pointer_count}")

            padding_pointers = 0
            string_pointers = 0
            skipped_after_end = 0

            for i in range(0, len(pointer_table_data), 4):
                if i + 4 > len(pointer_table_data):
                    break

                # 如果脚本已经结束，跳过后续所有指针
                if script_ended:
                    skipped_after_end += 1
                    continue

                # 读取4字节指针值
                pointer_value = struct.unpack('<I', pointer_table_data[i:i + 4])[0]
                actual_offset = pointer_value * 4

                # 检查指针是否指向有效区域（在文件范围内且 >= 分隔符位置）
                if len(file_data) > actual_offset >= separator_pos:

                    # 首先检测是否是填充区域
                    padding_desc, padding_length = self.detect_padding_region(file_data, actual_offset)

                    if padding_length > 0:
                        # 这是一个填充区域的指针
                        processed_text = padding_desc
                        self.pointer_data.append((i, actual_offset, processed_text))
                        padding_pointers += 1

                        # log_info(f"发现填充指针: 0x{i:08X} -> 0x{actual_offset:08X} ({padding_desc})")

                    else:
                        # 尝试读取字符串
                        string_text, bytes_read = self.read_string_until_null(file_data, actual_offset)

                        # 应用过滤条件
                        if bytes_read > 0:
                            # 替换换行符为 _r
                            processed_text = string_text.replace('\n', '_r')

                            # 检查是否是脚本结束标记
                            is_end_marker = self.is_script_end_marker(processed_text)

                            if is_end_marker:
                                if processed_text.startswith(" END   : "):
                                    end_marker_count += 1
                                    # log_info(f"发现第 {end_marker_count} 个结束标记: {processed_text}")
                                elif processed_text.startswith("-----------------------------------"):
                                    found_end_split = True
                                    # log_info(f"发现结束分割线: {processed_text}")

                            # 添加到数据中（包括结束标记）
                            self.pointer_data.append((i, actual_offset, processed_text))
                            string_pointers += 1

                            # 检查是否满足脚本结束条件：两个 " END   : " + 一个分割线
                            # 注意：这个检查要在添加到数据之后进行
                            # 关键修改：只有当找到两个 END 标记和一个分割线后，才设置脚本结束
                            # 但最后一个分割线已经包含在数据中了
                            if (end_marker_count >= 2 and found_end_split and
                                processed_text.startswith("-----------------------------------")):
                                script_ended = True
                                # log_info("脚本已结束（包含最后的分割线），停止处理后续指针")

            log_succeed(f"成功提取 {len(self.pointer_data)} 个有效数据")
            log_info(f"- 字符串指针: {string_pointers} 个")
            log_info(f"- 填充指针: {padding_pointers} 个")

            # if skipped_after_end > 0:
            #     log_info(f"- 脚本结束后跳过的指针: {skipped_after_end} 个")
            # if script_ended:
            #     log_info(f"- 检测到脚本正常结束（包含最后的分割线）")
            # else:
            #     log_warn(f"- 未检测到完整的脚本结束标记")

            # 输出到CSV文件
            with open(output_csv, 'w', newline='', encoding='utf-8') as csvfile:
                csv_writer = csv.writer(csvfile)
                csv_writer.writerow(['Pointer Offset', 'Text Content'])

                for pointer_offset, actual_offset, text in self.pointer_data:
                    csv_writer.writerow([f"0x{pointer_offset:08X}", text])

            log_info(f"结果已保存到: {output_csv}")

            return True

        except Exception as e:
            log_error(f"处理文件时出错: {e}")
            return False

def batch_process_ssb_files(
        input_dir: str,
        output_dir: str,
):
    """批量处理test_ssb文件夹中的所有.ssb文件"""
    processor = SSBFileProcessor()

    # 确保输出目录存在
    os.makedirs(output_dir, exist_ok=True)

    # 查找所有.ssb文件
    ssb_files = glob.glob(f"{input_dir}/*.ssb")

    if not ssb_files:
        log_error(f"在 {input_dir} 文件夹中未找到任何 .ssb 文件")
        return

    log_info(f"找到 {len(ssb_files)} 个 .ssb 文件，开始处理...")
    log_info("=" * 50)

    success_count = 0
    failed_files = []

    for i, ssb_file in enumerate(ssb_files, 1):
        log_info(f"\n[{i}/{len(ssb_files)}] ")

        # 生成输出文件名
        base_name = os.path.splitext(os.path.basename(ssb_file))[0]
        output_csv = os.path.join(output_dir, f"{base_name}.csv")

        # 处理文件
        success = processor.process_file(ssb_file, output_dir, output_csv)

        if success:
            success_count += 1
        else:
            failed_files.append(ssb_file)

        log_info("-" * 30)

    # 显示最终统计
    log_info("\n" + "=" * 50)
    log_info("批量处理完成!")
    log_succeed(f"成功处理: {success_count}/{len(ssb_files)} 个文件")

    if failed_files:
        log_info(f"失败的文件:")
        for failed_file in failed_files:
            log_warn(f"  - {failed_file}")


# base_origin_dir = "scripts/ssb/origin"
# base_csv_dir = "scripts/ssb/parse"
#
# configs = [
#     {
#         "input_dir": f"{base_origin_dir}/psp_ch",
#         "output_dir": f"{base_csv_dir}/psp_ch",
#     },
#     {
#         "input_dir": f"{base_origin_dir}/psv_ja",
#         "output_dir": f"{base_csv_dir}/psv_ja",
#     }
# ]

base_origin_dir = "scripts/dlc/origin/01"
base_csv_dir = "scripts/dlc/parse/01"

configs = [
    {
        "input_dir": f"{base_origin_dir}",
        "output_dir": f"{base_csv_dir}",
    }
]

if __name__ == "__main__":
    for config in configs:
        batch_process_ssb_files(
            input_dir=config["input_dir"],
            output_dir=config["output_dir"],
        )
