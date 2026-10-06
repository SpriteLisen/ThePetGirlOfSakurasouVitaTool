import csv
import os
import sys
import tempfile
from pathlib import Path
from typing import Dict, Iterable, List, Sequence, Tuple


ROOT = Path(__file__).resolve().parent
INPUT_DIRS = (
    ROOT / "scripts" / "ssb" / "after",
    ROOT / "scripts" / "ssb" / "after_extra",
    ROOT / "scripts" / "ssb" / "final",
)
TARGET_PATH = ROOT / "scripts" / "ssb_translate_table.csv"


class SourceFileError(ValueError):
    pass


def read_csv(path: Path) -> List[List[str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return [
            row
            for row in csv.reader(stream)
            if row and any(cell.strip() for cell in row)
        ]


def read_source(path: Path) -> Tuple[List[str], List[str], List[str], bool]:
    rows = read_csv(path)
    keys = []
    second_values = []
    translations = []
    has_extra_columns = False

    for line_number, row in enumerate(rows, 1):
        if len(row) < 3:
            raise SourceFileError(
                f"{path}:{line_number}: expected at least 3 columns, got {len(row)}"
            )
        keys.append(row[0])
        second_values.append(row[1])
        translations.append(",".join(row[2:]))
        has_extra_columns |= len(row) > 3

    if not rows:
        raise SourceFileError(f"{path}: file is empty")

    return keys, second_values, translations, has_extra_columns


def find_sequence(values: Sequence[str], pattern: Sequence[str]) -> List[int]:
    size = len(pattern)
    if not size or size > len(values):
        return []
    return [
        start
        for start in range(len(values) - size + 1)
        if list(values[start:start + size]) == list(pattern)
    ]


def collect_updates(
    target_rows: List[List[str]], input_dirs: Iterable[Path]
) -> Tuple[Dict[int, str], List[str], int]:
    if any(len(row) != 3 for row in target_rows):
        line_number = next(
            index for index, row in enumerate(target_rows, 1) if len(row) != 3
        )
        raise ValueError(
            f"target table has a row with a column count other than 3: line {line_number}"
        )

    target_keys = [row[0] for row in target_rows]
    target_second_values = [row[1] for row in target_rows]
    updates: Dict[int, str] = {}
    skipped: List[str] = []
    processed_files = 0
    files = []

    for input_dir in input_dirs:
        if not input_dir.is_dir():
            raise FileNotFoundError(f"input directory does not exist: {input_dir}")
        files.extend(sorted(input_dir.glob("*.csv")))

    for path in files:
        try:
            source_keys, source_second_values, translations, has_extra_columns = read_source(path)
        except SourceFileError as error:
            print(f"[WARN] skip {path}: {error}")
            skipped.append(str(path))
            continue

        if has_extra_columns:
            print(f"[WARN] {path}: joining columns 3+ as the translation field")

        first_matches = find_sequence(target_keys, source_keys)
        if len(first_matches) == 1:
            second_matches = first_matches
        else:
            second_matches = [
                start
                for start in first_matches
                if target_second_values[start:start + len(source_second_values)]
                == source_second_values
            ]

        if len(second_matches) != 1:
            if not first_matches:
                reason = "no full first-column block"
            elif not second_matches:
                reason = "no full second-column match"
            else:
                reason = f"{len(second_matches)} full first-and-second-column blocks"
            print(f"[WARN] skip {path}: {reason}")
            skipped.append(str(path))
            continue

        start = second_matches[0]
        for offset, translation in enumerate(translations):
            target_index = start + offset
            if target_index in updates and updates[target_index] != translation:
                raise ValueError(
                    "two source files produce different translations for target line "
                    f"{target_index + 1}: {path}"
                )
            updates[target_index] = translation
        processed_files += 1

    print(
        f"[INFO] exact files: {processed_files}; skipped files: {len(skipped)}; "
        f"rows to update: {len(updates)}"
    )
    return updates, skipped, processed_files


def write_target(path: Path, rows: List[List[str]]) -> None:
    file_descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.name}.", suffix=".tmp", dir=path.parent
    )
    try:
        with os.fdopen(file_descriptor, "w", encoding="utf-8", newline="") as stream:
            csv.writer(stream, lineterminator="\n").writerows(rows)
        os.chmod(temporary_name, path.stat().st_mode)
        os.replace(temporary_name, path)
    except Exception:
        try:
            os.unlink(temporary_name)
        except FileNotFoundError:
            pass
        raise


def main() -> int:
    target_rows = read_csv(TARGET_PATH)
    updates, skipped, _ = collect_updates(target_rows, INPUT_DIRS)

    if skipped:
        print("[ERROR] unmatched input files found; target was not changed")
        return 1

    for target_index, translation in updates.items():
        target_rows[target_index][2] = translation

    write_target(TARGET_PATH, target_rows)
    print(f"[OK] wrote {len(updates)} translations to {TARGET_PATH}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (FileNotFoundError, ValueError) as error:
        print(f"[ERROR] {error}", file=sys.stderr)
        raise SystemExit(1)
