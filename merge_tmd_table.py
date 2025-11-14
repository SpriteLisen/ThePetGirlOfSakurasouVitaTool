from merge_tipd_table import  interleave_csv_files

def main():
    file1 = "scripts/tmd/parse/psv_ja/team_list.csv"
    file2 = "scripts/tmd/parse/psp_ch/team_list.csv"
    output_file = "scripts/tmd_translate_table.csv"

    interleave_csv_files(file1, file2, output_file)


if __name__ == "__main__":
    main()