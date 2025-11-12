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
        if data[start_pos-1] != 0x00:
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

    def process_file(self, input_file: str, output_dir: str, output_csv: str = None):
        """处理SSB文件"""
        if output_csv is None:
            base_name = os.path.splitext(os.path.basename(input_file))[0]
            # 确保输出目录存在
            os.makedirs(output_dir, exist_ok=True)
            output_csv = os.path.join(output_dir, f"{base_name}.csv")

        log_info(f"正在处理文件: {input_file}")

        is_append_end = False
        is_end_split = False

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

            for i in range(0, len(pointer_table_data), 4):
                if i + 4 > len(pointer_table_data):
                    break

                # 读取4字节指针值
                pointer_value = struct.unpack('<I', pointer_table_data[i:i + 4])[0]
                actual_offset = pointer_value * 4

                # 检查指针是否指向有效区域（在文件范围内且 >= 分隔符位置）
                if len(file_data) > actual_offset >= separator_pos:
                    # 读取字符串
                    string_text, bytes_read = self.read_string_until_null(file_data, actual_offset)

                    # 应用过滤条件
                    # 需要满足正确的字节限定, 以及不在追加了结束分割之后的数据才进行记录
                    if bytes_read > 0 and not is_end_split:
                        # 替换换行符为 _r
                        processed_text = string_text.replace('\n', '_r')
                        self.pointer_data.append((i, actual_offset, processed_text))

                        # 追加了 end 标记
                        if processed_text.startswith(" END   : ") and not is_append_end:
                            is_append_end = True
                        # 追加了结束分割标记
                        elif is_append_end and not is_end_split and "-----------------------------------" in processed_text:
                            is_end_split = True


            log_succeed(f"成功提取 {len(self.pointer_data)} 个有效字符串")

            # 输出到CSV文件
            with open(output_csv, 'w', newline='', encoding='utf-8') as csvfile:
                csv_writer = csv.writer(csvfile)
                csv_writer.writerow(['Pointer Offset', 'Text Content'])

                for pointer_offset, actual_offset, text in self.pointer_data:
                    csv_writer.writerow([f"0x{pointer_offset:08X}", text])

            log_info(f"结果已保存到: {output_csv}")

            # 在控制台显示一些统计信息
            self.display_statistics()

            return True

        except Exception as e:
            log_error(f"处理文件时出错: {e}")
            return False

    def display_statistics(self):
        """显示处理统计信息"""
        if not self.pointer_data:
            log_warn("没有找到有效数据")
            return

        log_info("\n=== 处理统计 ===")
        log_info(f"总字符串数量: {len(self.pointer_data)}")

        # 显示前几个字符串作为示例
        # print("\n前5个字符串示例:")
        # for i, (pointer_offset, actual_offset, text) in enumerate(self.pointer_data[:5]):
        #     print(f"  {i + 1}. 指针位置: 0x{pointer_offset:08X} -> 文件位置: 0x{actual_offset:08X}")
        #     print(f"     文本: {text[:100]}{'...' if len(text) > 100 else ''}")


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


base_origin_dir = "scripts/ssb/origin"
base_csv_dir = "scripts/ssb/parse"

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

if __name__ == "__main__":
    for config in configs:
        batch_process_ssb_files(
            input_dir=config["input_dir"],
            output_dir=config["output_dir"],
        )
