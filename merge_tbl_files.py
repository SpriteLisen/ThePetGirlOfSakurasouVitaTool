def merge_tbl_files(file1_path, file2_path, output_path):
    """
    合并两个TBL文件

    参数:
        file1_path: 第一个TBL文件路径
        file2_path: 第二个TBL文件路径
        output_path: 输出文件路径
    """

    def load_tbl(file_path):
        """加载TBL文件到字典"""
        tbl_dict = {}
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if not line or line.startswith('#') or '=' not in line:
                        continue

                    parts = line.split('=', 1)
                    if len(parts) == 2:
                        position, character = parts[0].strip(), parts[1].strip()
                        if position and character:
                            tbl_dict[position] = character
                        else:
                            print(f"警告: {file_path} 第{line_num}行格式不正确: {line}")
                    else:
                        print(f"警告: {file_path} 第{line_num}行格式不正确: {line}")

        except FileNotFoundError:
            print(f"错误: 文件 {file_path} 不存在")
            return {}
        except Exception as e:
            print(f"读取文件 {file_path} 时出错: {e}")
            return {}

        return tbl_dict

    print("正在加载TBL文件...")
    tbl1 = load_tbl(file1_path)
    tbl2 = load_tbl(file2_path)

    if not tbl1 and not tbl2:
        print("错误: 两个文件都为空或无法读取")
        return

    print(f"文件1加载了 {len(tbl1)} 个条目")
    print(f"文件2加载了 {len(tbl2)} 个条目")

    # 确定哪个文件条目数较少
    if len(tbl1) <= len(tbl2):
        smaller_tbl, larger_tbl = tbl1, tbl2
        smaller_name, larger_name = "文件1", "文件2"
    else:
        smaller_tbl, larger_tbl = tbl2, tbl1
        smaller_name, larger_name = "文件2", "文件1"

    print(f"\n条目较少的文件: {smaller_name} ({len(smaller_tbl)} 个条目)")

    # 合并逻辑：相同位置以条目数较少的文件为准
    merged = {}
    conflict_count = 0

    # 先处理较少文件的所有条目（这些条目有最高优先级）
    for position, character in smaller_tbl.items():
        merged[position] = character

    # 然后处理较多文件的条目，只在位置不冲突时添加
    for position, character in larger_tbl.items():
        if position in merged:
            # 如果位置已存在（冲突），检查值是否相同
            if larger_tbl[position] != smaller_tbl.get(position):
                conflict_count += 1
                print(
                    f"冲突解决: 位置 {position} -> 采用{smaller_name}的值 '{smaller_tbl[position]}' (放弃'{larger_tbl[position]}')")
            # 无论值是否相同，都保持较小文件的值，所以不需要操作
        else:
            # 位置不存在，直接添加
            merged[position] = character

    # 统计信息
    common_positions = set(tbl1.keys()) & set(tbl2.keys())
    unique_to_file1 = set(tbl1.keys()) - set(tbl2.keys())
    unique_to_file2 = set(tbl2.keys()) - set(tbl1.keys())

    print(f"\n合并统计:")
    print(f"共同位置: {len(common_positions)} 个")
    print(f"文件1独有: {len(unique_to_file1)} 个")
    print(f"文件2独有: {len(unique_to_file2)} 个")
    print(f"解决的冲突: {conflict_count} 个")
    print(f"合并后总数: {len(merged)} 个")

    # 写入合并后的文件
    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            # 按位置排序输出
            for position in sorted(merged.keys()):
                f.write(f"{position}={merged[position]}\n")

        print(f"\n成功合并文件到: {output_path}")

    except Exception as e:
        print(f"写入输出文件时出错: {e}")


def main():
    file1 = "psv_font_mapping.tbl"
    file2 = "psp_font_mapping.tbl"
    output = "fnt/merged.tbl"  # 合并后的输出文件路径

    # 执行合并
    merge_tbl_files(file1, file2, output)


if __name__ == "__main__":
    main()