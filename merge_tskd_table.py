from merge_tipd_table import  interleave_csv_files

def main():
    file1 = "scripts/tskd/parse/psv_ja/task_list.csv"
    file2 = "scripts/tskd/parse/psp_ch/task_list.csv"
    output_file = "scripts/tskd_translate_table.csv"

    interleave_csv_files(file1, file2, output_file)


if __name__ == "__main__":
    main()