from merge_tipd_table import  interleave_csv_files

def main():
    file1 = "scripts/cmed/parse/psv_ja/comment_list.csv"
    file2 = "scripts/cmed/parse/psp_ch/comment_list.csv"
    output_file = "scripts/cmed_translate_table.csv"

    interleave_csv_files(file1, file2, output_file)


if __name__ == "__main__":
    main()