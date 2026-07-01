import struct
import csv
import os
import glob
import re
from typing import List, Tuple
from m_logger import *

# 配置是否使用翻译内容应用到 ssb 中
use_translate_to_ssb = True


class SSBFileRebuilder:
    def __init__(self, trans_file):
        self.separator_pattern = bytes([
            0x00, 0x00, 0x00, 0x00, 0x0A, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00
        ])
        self.constant_table = {}
        self.translate_table_reader = None
        self.current_translate_row = None

        # 立绘引用相关的模式
        self.portrait_pattern1 = bytes([
            0xE2, 0x98, 0x85, 0xE2, 0x98, 0x85, 0xE2, 0x98, 0x85, 0x20, 0x20, 0xEF, 0xBC, 0xBB, 0x20, 0xE6,
            0x8C, 0x87, 0xE5, 0xAE, 0x9A, 0x20, 0xEF, 0xBC, 0xBD, 0xE7, 0xAB, 0x8B, 0xE3, 0x81, 0xA1, 0xE7,
        ])
        self.portrait_pattern2 = bytes([
            0xE2, 0x98, 0x85, 0xE6, 0x9C, 0xAA, 0xE5, 0xAE, 0x9A, 0xE7, 0xBE, 0xA9, 0xE2, 0x98, 0x85, 0x00
        ])

        self._load_translation_tables(trans_file)

    def _load_translation_tables(self, trans_file):
        """加载翻译对照表和常量表"""
        # 加载常量表
        constant_file = "scripts/translate_constant.csv"
        if os.path.exists(constant_file):
            try:
                with open(constant_file, 'r', encoding='utf-8') as f:
                    csv_reader = csv.reader(f)
                    for row in csv_reader:
                        if len(row) >= 2:
                            key = row[0].strip()
                            value = row[1].strip()
                            self.constant_table[key] = value
                log_succeed(f"成功加载常量表: {len(self.constant_table)} 条记录")
            except Exception as e:
                log_error(f"加载常量表失败: {e}")
        else:
            log_warn(f"常量表文件不存在: {constant_file}")

        # 初始化翻译对照表读取器
        translate_file = trans_file
        if os.path.exists(translate_file):
            try:
                self.translate_table_reader = open(translate_file, 'r', encoding='utf-8')
                self.translate_csv_reader = csv.reader(self.translate_table_reader)
                self._read_next_translate_row()

                log_succeed("成功初始化翻译对照表读取器")
            except Exception as e:
                log_error(f"初始化翻译对照表读取器失败: {e}")
        else:
            log_warn(f"翻译对照表文件不存在: {translate_file}")

    def _read_next_translate_row(self):
        """读取下一行翻译表数据"""
        if self.translate_csv_reader:
            try:
                self.current_translate_row = next(self.translate_csv_reader, None)
            except StopIteration:
                self.current_translate_row = None
            except Exception as e:
                log_error(f"读取翻译表行时出错: {e}")
                self.current_translate_row = None

    def _parse_padding_format(self, text_content: str) -> int:
        """
        解析 n * padding 格式，返回需要写入的字节数
        支持格式：
        - "n * padding" (n个4字节块)
        """
        if "* padding" not in text_content:
            return 0

        try:
            # 匹配 "n * padding" 格式
            match = re.match(r'(\d+)\s*\*\s*padding', text_content)
            if match:
                n = int(match.group(1))
                return n * 4

        except (ValueError, AttributeError) as e:
            log_warn(f"解析padding格式失败: {text_content}, 错误: {e}")

        return 0

    def _get_translated_text_by_pointer(self, pointer_offset: str, original_text: str) -> str:
        """
        根据指针偏移从翻译表中获取翻译文本
        采用顺序读取方式，避免内存中存储大量数据
        """
        if use_translate_to_ssb:
            # 脚本标记数据不做处理
            if (original_text.startswith(' START :') or
                    original_text.startswith(' END   :') or
                    original_text.lower().endswith('.hca') or
                    original_text.lower().endswith('.adx') or
                    original_text.lower().startswith('-----------------------------------') or
                    "★★★" in original_text or "* padding" in original_text):
                return original_text

            # 先检查常量表
            if original_text in self.constant_table:
                return self.constant_table[original_text]

            # 从翻译表中顺序查找匹配的指针
            while self.current_translate_row is not None:
                if len(self.current_translate_row) >= 3:
                    try:
                        # 解析翻译表中的指针偏移
                        translate_pointer_str = self.current_translate_row[0].strip()

                        # 如果当前翻译表行的指针不是目标指针，继续往后读
                        if translate_pointer_str != pointer_offset:
                            self._read_next_translate_row()
                            continue

                        # 如果指针匹配，返回翻译文本
                        if translate_pointer_str == pointer_offset:
                            translated_text = self.current_translate_row[2].strip()
                            # 读取下一行以备后续使用
                            self._read_next_translate_row()
                            return translated_text
                        else:
                            # 当前翻译表行的指针已经大于目标指针，说明没有匹配项
                            break

                    except (ValueError, IndexError) as e:
                        log_warn(f"解析翻译表行失败: {self.current_translate_row}, 错误: {e}")
                        self._read_next_translate_row()
                        continue
                else:
                    self._read_next_translate_row()

            # 如果没有找到匹配的翻译，使用原始值
            return original_text

        else:
            return original_text

    def close(self):
        """关闭资源"""
        if self.translate_table_reader:
            self.translate_table_reader.close()
            self.translate_table_reader = None

    def find_pattern_position(self, data: bytes, pattern: bytes) -> int:
        """找到特定字节序列的位置"""
        pattern_length = len(pattern)

        for i in range(len(data) - pattern_length + 1):
            if data[i:i + pattern_length] == pattern:
                return i
        return -1

    def extract_portrait_references(self, data: bytes) -> List[Tuple[int, str, int]]:
        """
        提取立绘引用区域的数据
        返回: [(offset, string, original_length), ...]
        """
        # 查找两个模式的位置
        pos1 = self.find_pattern_position(data, self.portrait_pattern1)
        pos2 = self.find_pattern_position(data, self.portrait_pattern2)

        if pos1 == -1 or pos2 == -1:
            log_warn("未找到立绘引用模式，跳过处理")
            return []

        # 确保pos1在pos2之前
        if pos1 > pos2:
            pos1, pos2 = pos2, pos1

        # 计算模式1结束位置和模式2开始位置
        pattern1_end = pos1 + len(self.portrait_pattern1)
        pattern2_start = pos2

        # 提取两个模式之间的数据
        extracted_data = data[pattern1_end:pattern2_start]
        log_info(f"找到立绘引用区域: 0x{pattern1_end:08X} - 0x{pattern2_start:08X}, 大小: {len(extracted_data)} 字节")

        # 提取字符串和相关信息
        strings_info = []
        current_string = []
        current_offset = pattern1_end
        string_start_offset = pattern1_end

        for i, byte_val in enumerate(extracted_data):
            if byte_val == 0x00:
                # 遇到00字节，结束当前字符串
                if current_string:
                    try:
                        string_text = bytes(current_string).decode('utf-8')
                        # 计算这个字符串的总长度（包括后面的00补位）
                        string_length = len(current_string) + 1  # +1 是因为当前的00字节

                        strings_info.append((string_start_offset, string_text, string_length))
                        # log_info(
                        #     f"  找到立绘引用: offset=0x{string_start_offset:08X}, 长度={string_length}, 内容='{string_text}'")

                    except UnicodeDecodeError:
                        # 如果解码失败，跳过这个字符串
                        pass

                    # 重置状态
                    current_string = []
                    string_start_offset = current_offset + i + 1  # 下一个字符串的开始位置
                else:
                    # 连续的00字节，继续移动起始位置
                    string_start_offset += 1
            else:
                # 非00字节，添加到当前字符串
                current_string.append(byte_val)

        # 处理最后一个字符串（如果没有以00结尾）
        if current_string:
            try:
                string_text = bytes(current_string).decode('utf-8')
                string_length = len(current_string)
                strings_info.append((string_start_offset, string_text, string_length))
                # log_info(f"  找到立绘引用: offset=0x{string_start_offset:08X}, 长度={string_length}, 内容='{string_text}'")
            except UnicodeDecodeError:
                pass

        log_succeed(f"共找到 {len(strings_info)} 个立绘引用")
        return strings_info

    def modify_portrait_references(self, data: bytearray) -> bool:
        """
        修改立绘引用
        在内存中直接修改数据
        """
        try:
            log_info("开始处理立绘引用...")

            # 提取立绘引用信息
            portrait_refs = self.extract_portrait_references(data)
            if not portrait_refs:
                return True

            modified_count = 0
            error_count = 0

            for offset, original_string, original_length in portrait_refs:
                # 从常量表中查找对应的值
                if original_string in self.constant_table:
                    new_string = self.constant_table[original_string]

                    # 编码新字符串
                    new_bytes = new_string.encode('utf-8')
                    new_byte_length = len(new_bytes)

                    # 检查长度是否超出
                    if new_byte_length > original_length - 1:
                        log_error(f"立绘引用替换失败: 新字符串过长")
                        log_error(f"  位置: 0x{offset:08X}")
                        log_error(f"  原字符串: '{original_string}' (长度: {original_length})")
                        log_error(f"  新字符串: '{new_string}' (编码后长度: {new_byte_length})")
                        log_error(f"  最大允许长度: {original_length - 1}")
                        error_count += 1
                        continue

                    # 替换数据
                    for i in range(original_length):
                        if i < new_byte_length:
                            data[offset + i] = new_bytes[i]
                        else:
                            # 用00填充剩余空间
                            data[offset + i] = 0x00

                    # log_succeed(f"立绘引用替换成功: 0x{offset:08X}")
                    # log_info(f"  原内容: '{original_string}'")
                    # log_info(f"  新内容: '{new_string}'")
                    modified_count += 1
                else:
                    log_info(f"未找到常量表映射: '{original_string}'")

            log_succeed(f"立绘引用处理完成: 成功 {modified_count} 个, 失败 {error_count} 个")
            return error_count == 0

        except Exception as e:
            log_error(f"处理立绘引用时出错: {e}")
            return False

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

    def calculate_dynamic_padding(self, string_length: int, line_number: int) -> int:
        """
        SSB文件动态补齐规则
        """
        return 4 - (string_length % 4)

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

                        original_text = row[1]

                        # 获取翻译后的文本（传入指针偏移用于匹配）
                        translated_text = self._get_translated_text_by_pointer(pointer_offset_str, original_text)
                        # 恢复换行符（从 _r 恢复为 \n）
                        translated_text = translated_text.replace('_r', '\n')

                        csv_data.append((pointer_offset, translated_text))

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

            # 保留原始文件的前半部分（包括分隔符）
            preserved_data = original_data[:separator_pos]

            # 读取CSV数据
            csv_data = self.read_csv_data(csv_file)
            if not csv_data:
                log_error("CSV数据为空")
                return False

            # 创建输出文件
            os.makedirs(os.path.dirname(output_ssb), exist_ok=True)

            # 先更新所有指针，再写入数据
            # 1. 先计算所有新字符串的位置并更新指针表
            current_position = len(preserved_data)
            pointer_updates = []

            line_number = 0
            padding_count = 0

            for pointer_offset, text_content in csv_data:
                line_number += 1

                # 检查指针偏移是否在保留数据范围内
                if pointer_offset >= len(preserved_data):
                    continue

                # 检查是否是 padding 格式
                padding_bytes = self._parse_padding_format(text_content)
                if padding_bytes > 0:
                    # 这是padding数据，直接使用指定的字节数
                    text_length = 0  # 没有实际字符串内容
                    padding_needed = padding_bytes
                    padding_count += 1
                else:
                    # 正常字符串数据
                    text_bytes = text_content.encode('utf-8')
                    text_length = len(text_bytes)
                    padding_needed = self.calculate_dynamic_padding(text_length, line_number)

                # 计算新字符串的位置（以指针单位计算）
                new_pointer_value = current_position // 4

                # 记录指针更新
                pointer_updates.append((pointer_offset, new_pointer_value))

                # 更新当前位置
                current_position += text_length + padding_needed

            # 2. 应用所有指针更新到保留数据
            for pointer_offset, new_pointer_value in pointer_updates:
                preserved_data = self.update_pointer_in_data(preserved_data, pointer_offset, new_pointer_value)

            # 3. 构建完整文件数据到内存中
            rebuilt_data = bytearray()
            rebuilt_data.extend(preserved_data)

            # 写入字符串数据到内存
            current_position = len(preserved_data)
            line_number = 0
            start_append_padding_mode = False

            for pointer_offset, text_content in csv_data:
                line_number += 1

                # 检查指针偏移是否在保留数据范围内（再次检查）
                if pointer_offset >= len(preserved_data):
                    continue

                # 到脚本结尾就关闭补齐模式
                if start_append_padding_mode and text_content.startswith(" END   : "):
                    start_append_padding_mode = False

                # 检查是否是 padding 格式
                padding_bytes = self._parse_padding_format(text_content)
                if padding_bytes > 0:
                    # 写入 padding 字节
                    padding_data = b'\x00' * padding_bytes
                    rebuilt_data.extend(padding_data)
                    current_position += padding_bytes
                else:
                    # 正常字符串数据
                    text_bytes = text_content.encode('utf-8')
                    text_length = len(text_bytes)
                    padding_needed = self.calculate_dynamic_padding(text_length, line_number)

                    # 写入字符串数据
                    rebuilt_data.extend(text_bytes)
                    current_position += text_length

                    # 写入填充字节（全是0x00）
                    if padding_needed > 0:
                        padding_data = b'\x00' * padding_needed
                        rebuilt_data.extend(padding_data)
                        current_position += padding_needed

                # 忽略前置数据, 前置数据不开启补齐模式, 只有内容数据才进行补齐
                if not start_append_padding_mode and (text_content.endswith(".hca") or text_content.endswith(".adx")):
                    start_append_padding_mode = True

            # 4. 在写入文件之前处理立绘引用
            log_info("开始处理立绘引用替换...")
            portrait_success = self.modify_portrait_references(rebuilt_data)
            if not portrait_success:
                log_warn("立绘引用处理存在错误，但继续写入文件")

            # 5. 将最终数据写入文件
            with open(output_ssb, 'wb') as f:
                f.write(rebuilt_data)

            log_succeed(f"所有数据写入完成，最终文件大小: {len(rebuilt_data)} 字节")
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
        trans_file: str,
):
    """批量重建SSB文件"""
    rebuilder = SSBFileRebuilder(trans_file)

    # 确保输出目录存在
    os.makedirs(output_dir, exist_ok=True)

    # 查找所有.csv文件并按文件名排序
    csv_files = sorted(glob.glob(f"{csv_dir}/*.csv"))

    if not csv_files:
        log_error(f"在 {csv_dir} 文件夹中未找到任何 .csv 文件")
        rebuilder.close()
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

    # 关闭资源
    rebuilder.close()

    # 显示最终统计
    log_info("\n" + "=" * 50)
    log_info("批量重建完成!")
    log_succeed(f"成功重建: {success_count}/{len(csv_files)} 个文件")

    if failed_files:
        log_info(f"失败的文件:")
        for failed_file in failed_files:
            log_warn(f"  - {failed_file}")


base_origin_dir = sys.argv[1] if sys.argv[1] else "scripts/ssb/origin"
base_csv_dir = sys.argv[2] if sys.argv[2] else "scripts/ssb/parse"
base_rebuild_dir = sys.argv[3] if sys.argv[3] else "scripts/ssb/rebuild/psv_ch"
base_trans_file = sys.argv[4] if sys.argv[4] else "scripts/ssb_translate_table.csv"

configs = [
    {
        "origin_dir": f"{base_origin_dir}",
        "csv_dir": f"{base_csv_dir}",
        "output_dir": f"{base_rebuild_dir}",
        "trans_file": f"{base_trans_file}",
    }
]

if __name__ == "__main__":
    for config in configs:
        batch_rebuild_ssb_files(
            origin_dir=config["origin_dir"],
            csv_dir=config["csv_dir"],
            output_dir=config["output_dir"],
            trans_file=config["trans_file"],
        )
