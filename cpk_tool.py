import sys
import platform
import argparse
import subprocess

cpk_tool_path = "tools/YACpkTool/YACpkTool.exe"


def get_command_prefix() -> list:
    command = []
    system = platform.system()

    if system == "Darwin":
        command.append("wine")

    return command


def main():
    parser = argparse.ArgumentParser(description='CpkTool Wrapper, extract *.cpk pack to target dir')
    subparsers = parser.add_subparsers(dest='command', help='commands', required=True)

    # extract
    extract_parser = subparsers.add_parser('extract', help='extract *.cpk to directory')
    extract_parser.add_argument('-i', '--input', required=True, help='*.cpk file')
    extract_parser.add_argument('-o', '--output', required=True, help='output directory')

    # repack
    replace_parser = subparsers.add_parser('repack', help='repack the target dir all file to a cpk pack')
    replace_parser.add_argument('-i', '--input', required=True, help='target pack dir')
    replace_parser.add_argument('-o', '--output', required=True, help='output cpk file')

    args = parser.parse_args()

    cmd = get_command_prefix()

    cmd.append(cpk_tool_path)

    if args.command == 'extract':
        cmd.extend([args.input, args.output])

        try:
            result = subprocess.run(
                cmd,
                check=False,
                stdout=sys.stdout,
                stderr=sys.stderr,
                text=True,
                encoding='utf-8',
                errors='ignore'
            )

            return result.returncode
        except Exception as e:
            print(f"Error: {e}")
            return 1
    elif args.command == 'repack':
        cmd.extend(
            [
                "replace", "-P",
                "-i", args.input,
                "--codec", "LAYLA",
                "-o", args.output
            ]
        )

        result = subprocess.run(
            cmd,
            check=False,
            stdout=sys.stdout,
            stderr=sys.stderr,
            text=True,
            encoding='utf-8',
            errors='ignore'
        )

        return result.returncode

    return -1


if __name__ == "__main__":
    sys.exit(main())
