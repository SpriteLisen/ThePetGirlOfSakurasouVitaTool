#!/usr/bin/env python3
"""
CriPakTools - Python版本
基于Falo在Xentax论坛发布的代码，由FuwaNovels的Nanashi3修改
插入代码由EsperKnight提供
"""

import os
import sys
import struct
import io
from pathlib import Path
from typing import List, Dict, Any, Optional, Union
from enum import Enum
import argparse


class ColumnFlags(Enum):
    STORAGE_MASK = 0xf0
    STORAGE_NONE = 0x00
    STORAGE_ZERO = 0x10
    STORAGE_CONSTANT = 0x30
    STORAGE_PERROW = 0x50

    TYPE_MASK = 0x0f
    TYPE_DATA = 0x0b
    TYPE_STRING = 0x0a
    TYPE_FLOAT = 0x08
    TYPE_8BYTE2 = 0x07
    TYPE_8BYTE = 0x06
    TYPE_4BYTE2 = 0x05
    TYPE_4BYTE = 0x04
    TYPE_2BYTE2 = 0x03
    TYPE_2BYTE = 0x02
    TYPE_1BYTE2 = 0x01
    TYPE_1BYTE = 0x00


class EndianReader:
    def __init__(self, data: Union[bytes, io.BufferedReader], is_little_endian: bool = True):
        if isinstance(data, bytes):
            self.stream = io.BytesIO(data)
        else:
            self.stream = data
        self.is_little_endian = is_little_endian

    def read_bytes(self, count: int) -> bytes:
        return self.stream.read(count)

    def read_byte(self) -> int:
        return struct.unpack('B', self.stream.read(1))[0]

    def read_int16(self) -> int:
        data = self.stream.read(2)
        if self.is_little_endian:
            return struct.unpack('<h', data)[0]
        else:
            return struct.unpack('>h', data)[0]

    def read_uint16(self) -> int:
        data = self.stream.read(2)
        if self.is_little_endian:
            return struct.unpack('<H', data)[0]
        else:
            return struct.unpack('>H', data)[0]

    def read_int32(self) -> int:
        data = self.stream.read(4)
        if self.is_little_endian:
            return struct.unpack('<i', data)[0]
        else:
            return struct.unpack('>i', data)[0]

    def read_uint32(self) -> int:
        data = self.stream.read(4)
        if self.is_little_endian:
            return struct.unpack('<I', data)[0]
        else:
            return struct.unpack('>I', data)[0]

    def read_int64(self) -> int:
        data = self.stream.read(8)
        if self.is_little_endian:
            return struct.unpack('<q', data)[0]
        else:
            return struct.unpack('>q', data)[0]

    def read_uint64(self) -> int:
        data = self.stream.read(8)
        if self.is_little_endian:
            return struct.unpack('<Q', data)[0]
        else:
            return struct.unpack('>Q', data)[0]

    def read_single(self) -> float:
        data = self.stream.read(4)
        if self.is_little_endian:
            return struct.unpack('<f', data)[0]
        else:
            return struct.unpack('>f', data)[0]

    def read_double(self) -> float:
        data = self.stream.read(8)
        if self.is_little_endian:
            return struct.unpack('<d', data)[0]
        else:
            return struct.unpack('>d', data)[0]

    def seek(self, position: int, origin: int = io.SEEK_SET):
        self.stream.seek(position, origin)

    def tell(self) -> int:
        return self.stream.tell()

    def close(self):
        if hasattr(self.stream, 'close'):
            self.stream.close()


class EndianWriter:
    def __init__(self, stream: io.BufferedWriter, is_little_endian: bool = True):
        self.stream = stream
        self.is_little_endian = is_little_endian

    def write_bytes(self, data: bytes):
        self.stream.write(data)

    def write_byte(self, value: int):
        self.stream.write(struct.pack('B', value))

    def write_int16(self, value: int):
        if self.is_little_endian:
            self.stream.write(struct.pack('<h', value))
        else:
            self.stream.write(struct.pack('>h', value))

    def write_uint16(self, value: int):
        if self.is_little_endian:
            self.stream.write(struct.pack('<H', value))
        else:
            self.stream.write(struct.pack('>H', value))

    def write_int32(self, value: int):
        if self.is_little_endian:
            self.stream.write(struct.pack('<i', value))
        else:
            self.stream.write(struct.pack('>i', value))

    def write_uint32(self, value: int):
        if self.is_little_endian:
            self.stream.write(struct.pack('<I', value))
        else:
            self.stream.write(struct.pack('>I', value))

    def write_int64(self, value: int):
        if self.is_little_endian:
            self.stream.write(struct.pack('<q', value))
        else:
            self.stream.write(struct.pack('>q', value))

    def write_uint64(self, value: int):
        if self.is_little_endian:
            self.stream.write(struct.pack('<Q', value))
        else:
            self.stream.write(struct.pack('>Q', value))

    def write_single(self, value: float):
        if self.is_little_endian:
            self.stream.write(struct.pack('<f', value))
        else:
            self.stream.write(struct.pack('>f', value))

    def write_double(self, value: float):
        if self.is_little_endian:
            self.stream.write(struct.pack('<d', value))
        else:
            self.stream.write(struct.pack('>d', value))

    def seek(self, position: int, origin: int = io.SEEK_SET):
        self.stream.seek(position, origin)

    def tell(self) -> int:
        return self.stream.tell()

    def close(self):
        self.stream.close()


class Tools:
    @staticmethod
    def read_cstring(reader: EndianReader, max_length: int = -1, offset: int = -1, encoding: str = 'shift_jis') -> str:
        if max_length == -1:
            max_length = 255

        old_pos = reader.tell()

        if offset > -1:
            reader.seek(offset)

        bytes_read = []
        i = 0
        while i < max_length:
            byte_val = reader.read_byte()
            if byte_val == 0:
                break
            bytes_read.append(byte_val)
            i += 1

        result_bytes = bytes(bytes_read)

        if offset > -1:
            reader.seek(old_pos)
            try:
                return result_bytes.decode(encoding)
            except UnicodeDecodeError:
                return result_bytes.decode(encoding, errors='replace')
        else:
            reader.seek(old_pos + max_length)
            try:
                return result_bytes.decode(encoding)
            except UnicodeDecodeError:
                return result_bytes.decode(encoding, errors='replace')

    @staticmethod
    def delete_file_if_exists(path: str):
        if os.path.exists(path):
            os.remove(path)

    @staticmethod
    def get_path(input_path: str) -> str:
        directory = os.path.dirname(input_path)
        filename = os.path.splitext(os.path.basename(input_path))[0]
        return os.path.join(directory, filename)

    @staticmethod
    def get_data(reader: EndianReader, offset: int, size: int) -> bytes:
        old_pos = reader.tell()
        reader.seek(offset)
        data = reader.read_bytes(size)
        reader.seek(old_pos)
        return data


class Column:
    def __init__(self):
        self.flags = 0
        self.name = ""


class Row:
    def __init__(self):
        self.type = -1
        self.uint8 = 0
        self.uint16 = 0
        self.uint32 = 0
        self.uint64 = 0
        self.ufloat = 0.0
        self.str = ""
        self.data = b""
        self.position = 0

    def get_value(self):
        if self.type in [0, 1]:
            return self.uint8
        elif self.type in [2, 3]:
            return self.uint16
        elif self.type in [4, 5]:
            return self.uint32
        elif self.type in [6, 7]:
            return self.uint64
        elif self.type == 8:
            return self.ufloat
        elif self.type == 0xA:
            return self.str
        elif self.type == 0xB:
            return self.data
        else:
            return None

    def get_value_type(self):
        if self.type in [0, 1]:
            return type(self.uint8)
        elif self.type in [2, 3]:
            return type(self.uint16)
        elif self.type in [4, 5]:
            return type(self.uint32)
        elif self.type in [6, 7]:
            return type(self.uint64)
        elif self.type == 8:
            return type(self.ufloat)
        elif self.type == 0xA:
            return type(self.str)
        elif self.type == 0xB:
            return type(self.data)
        else:
            return None


class Rows:
    def __init__(self):
        self.rows: List[Row] = []


class UTF:
    def __init__(self, tools: Tools):
        self.tools = tools
        self.columns: List[Column] = []
        self.rows: List[Rows] = []
        self.table_size = 0
        self.rows_offset = 0
        self.strings_offset = 0
        self.data_offset = 0
        self.table_name = 0
        self.num_columns = 0
        self.row_length = 0
        self.num_rows = 0

    def read_utf(self, reader: EndianReader) -> bool:
        offset = reader.tell()

        # Read UTF header
        if self.tools.read_cstring(reader, 4) != "@UTF":
            return False

        self.table_size = reader.read_int32()
        self.rows_offset = reader.read_int32() + offset + 8
        self.strings_offset = reader.read_int32() + offset + 8
        self.data_offset = reader.read_int32() + offset + 8
        self.table_name = reader.read_int32()
        self.num_columns = reader.read_int16()
        self.row_length = reader.read_int16()
        self.num_rows = reader.read_int32()

        # Read columns
        self.columns = []
        for i in range(self.num_columns):
            column = Column()
            column.flags = reader.read_byte()
            if column.flags == 0:
                reader.seek(3, io.SEEK_CUR)  # Skip 3 bytes
                column.flags = reader.read_byte()

            name_offset = reader.read_int32()
            column.name = self.tools.read_cstring(reader, -1, self.strings_offset + name_offset)
            self.columns.append(column)

        # Read rows
        self.rows = []
        for j in range(self.num_rows):
            reader.seek(self.rows_offset + (j * self.row_length))
            current_entry = Rows()

            for i in range(self.num_columns):
                current_row = Row()
                storage_flag = self.columns[i].flags & ColumnFlags.STORAGE_MASK.value

                if storage_flag in [ColumnFlags.STORAGE_NONE.value,
                                    ColumnFlags.STORAGE_ZERO.value,
                                    ColumnFlags.STORAGE_CONSTANT.value]:
                    current_entry.rows.append(current_row)
                    continue

                # STORAGE_PERROW
                current_row.type = self.columns[i].flags & ColumnFlags.TYPE_MASK.value
                current_row.position = reader.tell()

                if current_row.type in [0, 1]:
                    current_row.uint8 = reader.read_byte()
                elif current_row.type in [2, 3]:
                    current_row.uint16 = reader.read_uint16()
                elif current_row.type in [4, 5]:
                    current_row.uint32 = reader.read_uint32()
                elif current_row.type in [6, 7]:
                    current_row.uint64 = reader.read_uint64()
                elif current_row.type == 8:
                    current_row.ufloat = reader.read_single()
                elif current_row.type == 0xA:
                    str_offset = reader.read_int32()
                    current_row.str = self.tools.read_cstring(reader, -1, self.strings_offset + str_offset)
                elif current_row.type == 0xB:
                    data_offset = reader.read_int32()
                    data_size = reader.read_int32()
                    current_row.position = self.data_offset + data_offset
                    current_row.data = self.tools.get_data(reader, self.data_offset + data_offset, data_size)
                else:
                    raise NotImplementedError(f"Unknown row type: {current_row.type}")

                current_entry.rows.append(current_row)

            self.rows.append(current_entry)

        return True


class FileEntry:
    def __init__(self):
        self.dir_name = None
        self.file_name = None
        self.file_size = None
        self.file_size_pos = -1
        self.file_size_type = None
        self.extract_size = None
        self.extract_size_pos = -1
        self.extract_size_type = None
        self.file_offset = 0
        self.file_offset_pos = -1
        self.file_offset_type = None
        self.offset = 0
        self.id = None
        self.user_string = None
        self.update_date_time = 0
        self.local_dir = None
        self.toc_name = ""
        self.encrypted = False
        self.file_type = ""


class CPK:
    def __init__(self, tools: Tools):
        self.tools = tools
        self.is_utf_encrypted = False
        self.file_table: List[FileEntry] = []
        self.cpk_data: Dict[str, Any] = {}
        self.utf: Optional[UTF] = None
        self.files: Optional[UTF] = None

        # UTF packet data
        self.unk1 = 0
        self.utf_size = 0
        self.utf_packet = b""
        self.cpk_packet = b""
        self.toc_packet = b""
        self.itoc_packet = b""
        self.etoc_packet = b""
        self.gtoc_packet = b""

        # Offsets
        self.toc_offset = 0
        self.etoc_offset = 0
        self.itoc_offset = 0
        self.gtoc_offset = 0
        self.content_offset = 0

    def read_cpk(self, path: str) -> bool:
        if not os.path.exists(path):
            return False

        with open(path, 'rb') as f:
            br = EndianReader(f, True)

            # Check CPK header
            if self.tools.read_cstring(br, 4) != "CPK ":
                br.close()
                return False

            self._read_utf_data(br)
            self.cpk_packet = self.utf_packet

            # Create CPK file entry
            cpak_entry = FileEntry()
            cpak_entry.file_name = "CPK_HDR"
            cpak_entry.file_offset_pos = br.tell() + 0x10
            cpak_entry.file_size = len(self.cpk_packet)
            cpak_entry.encrypted = self.is_utf_encrypted
            cpak_entry.file_type = "CPK"
            self.file_table.append(cpak_entry)

            # Parse CPK UTF
            ms = io.BytesIO(self.cpk_packet)
            utfr = EndianReader(ms, False)
            self.utf = UTF(self.tools)
            if not self.utf.read_utf(utfr):
                br.close()
                return False

            utfr.close()

            # Extract CPK data
            self.cpk_data = {}
            try:
                for i in range(len(self.utf.columns)):
                    col_name = self.utf.columns[i].name
                    value = self.utf.rows[0].rows[i].get_value()
                    self.cpk_data[col_name] = value
            except Exception as e:
                print(f"Error extracting CPK data: {e}")

            # Get offsets
            self.toc_offset = self._get_columns_data2(self.utf, 0, "TocOffset", 3)
            toc_offset_pos = self._get_column_position(self.utf, 0, "TocOffset")

            self.etoc_offset = self._get_columns_data2(self.utf, 0, "EtocOffset", 3)
            etoc_offset_pos = self._get_column_position(self.utf, 0, "EtocOffset")

            self.itoc_offset = self._get_columns_data2(self.utf, 0, "ItocOffset", 3)
            itoc_offset_pos = self._get_column_position(self.utf, 0, "ItocOffset")

            self.gtoc_offset = self._get_columns_data2(self.utf, 0, "GtocOffset", 3)
            gtoc_offset_pos = self._get_column_position(self.utf, 0, "GtocOffset")

            self.content_offset = self._get_columns_data2(self.utf, 0, "ContentOffset", 3)
            content_offset_pos = self._get_column_position(self.utf, 0, "ContentOffset")

            self.file_table.append(self._create_file_entry("CONTENT_OFFSET", self.content_offset,
                                                           type(self.content_offset), content_offset_pos,
                                                           "CPK", "CONTENT", False))

            files_count = self._get_columns_data2(self.utf, 0, "Files", 2)
            align = self._get_columns_data2(self.utf, 0, "Align", 1)

            # Read TOC
            if self.toc_offset != 0xFFFFFFFFFFFFFFFF:
                entry = self._create_file_entry("TOC_HDR", self.toc_offset,
                                                type(self.toc_offset), toc_offset_pos,
                                                "CPK", "HDR", False)
                self.file_table.append(entry)
                if not self._read_toc(br, self.toc_offset, self.content_offset):
                    return False

            # Read ETOC
            if self.etoc_offset != 0xFFFFFFFFFFFFFFFF:
                entry = self._create_file_entry("ETOC_HDR", self.etoc_offset,
                                                type(self.etoc_offset), etoc_offset_pos,
                                                "CPK", "HDR", False)
                self.file_table.append(entry)
                if not self._read_etoc(br, self.etoc_offset):
                    return False

            # Read ITOC
            if self.itoc_offset != 0xFFFFFFFFFFFFFFFF:
                entry = self._create_file_entry("ITOC_HDR", self.itoc_offset,
                                                type(self.itoc_offset), itoc_offset_pos,
                                                "CPK", "HDR", False)
                self.file_table.append(entry)
                if not self._read_itoc(br, self.itoc_offset, self.content_offset, align):
                    return False

            # Read GTOC
            if self.gtoc_offset != 0xFFFFFFFFFFFFFFFF:
                entry = self._create_file_entry("GTOC_HDR", self.gtoc_offset,
                                                type(self.gtoc_offset), gtoc_offset_pos,
                                                "CPK", "HDR", False)
                self.file_table.append(entry)
                if not self._read_gtoc(br, self.gtoc_offset):
                    return False

            br.close()

        return True

    def _create_file_entry(self, file_name: str, file_offset: int, file_offset_type: type,
                           file_offset_pos: int, toc_name: str, file_type: str, encrypted: bool) -> FileEntry:
        entry = FileEntry()
        entry.file_name = file_name
        entry.file_offset = file_offset
        entry.file_offset_type = file_offset_type
        entry.file_offset_pos = file_offset_pos
        entry.toc_name = toc_name
        entry.file_type = file_type
        entry.encrypted = encrypted
        return entry

    def _read_toc(self, br: EndianReader, toc_offset: int, content_offset: int) -> bool:
        add_offset = 0

        if content_offset < 0:
            add_offset = toc_offset
        else:
            if toc_offset < 0:
                add_offset = content_offset
            else:
                if content_offset < toc_offset:
                    add_offset = content_offset
                else:
                    add_offset = toc_offset

        br.seek(toc_offset)
        if self.tools.read_cstring(br, 4) != "TOC ":
            br.close()
            return False

        self._read_utf_data(br)
        self.toc_packet = self.utf_packet

        # Update TOC entry
        for entry in self.file_table:
            if entry.file_name == "TOC_HDR":
                entry.encrypted = self.is_utf_encrypted
                entry.file_size = len(self.toc_packet)
                break

        ms = io.BytesIO(self.toc_packet)
        utfr = EndianReader(ms, False)
        self.files = UTF(self.tools)
        if not self.files.read_utf(utfr):
            br.close()
            return False

        utfr.close()

        # Process file entries
        for i in range(self.files.num_rows):
            temp = FileEntry()
            temp.toc_name = "TOC"
            temp.dir_name = self._get_column_data(self.files, i, "DirName")
            temp.file_name = self._get_column_data(self.files, i, "FileName")
            temp.file_size = self._get_column_data(self.files, i, "FileSize")
            temp.file_size_pos = self._get_column_position(self.files, i, "FileSize")
            temp.file_size_type = self._get_column_type(self.files, i, "FileSize")
            temp.extract_size = self._get_column_data(self.files, i, "ExtractSize")
            temp.extract_size_pos = self._get_column_position(self.files, i, "ExtractSize")
            temp.extract_size_type = self._get_column_type(self.files, i, "ExtractSize")
            temp.file_offset = self._get_column_data(self.files, i, "FileOffset") + add_offset
            temp.file_offset_pos = self._get_column_position(self.files, i, "FileOffset")
            temp.file_offset_type = self._get_column_type(self.files, i, "FileOffset")
            temp.file_type = "FILE"
            temp.offset = add_offset
            temp.id = self._get_column_data(self.files, i, "ID")
            temp.user_string = self._get_column_data(self.files, i, "UserString")
            self.file_table.append(temp)

        self.files = None
        return True

    def _read_itoc(self, br: EndianReader, start_offset: int, content_offset: int, align: int) -> bool:
        br.seek(start_offset)
        if self.tools.read_cstring(br, 4) != "ITOC":
            br.close()
            return False

        self._read_utf_data(br)
        self.itoc_packet = self.utf_packet

        # Update ITOC entry
        for entry in self.file_table:
            if entry.file_name == "ITOC_HDR":
                entry.encrypted = self.is_utf_encrypted
                entry.file_size = len(self.itoc_packet)
                break

        ms = io.BytesIO(self.itoc_packet)
        utfr = EndianReader(ms, False)
        self.files = UTF(self.tools)
        if not self.files.read_utf(utfr):
            br.close()
            return False

        utfr.close()

        # Process ITOC data
        data_l = self._get_column_data(self.files, 0, "DataL")
        data_l_pos = self._get_column_position(self.files, 0, "DataL")
        data_h = self._get_column_data(self.files, 0, "DataH")
        data_h_pos = self._get_column_position(self.files, 0, "DataH")

        size_table = {}
        size_pos_table = {}
        size_type_table = {}
        csize_table = {}
        csize_pos_table = {}
        csize_type_table = {}
        ids = []

        if data_l is not None:
            ms = io.BytesIO(data_l)
            utfr = EndianReader(ms, False)
            utf_data_l = UTF(self.tools)
            utf_data_l.read_utf(utfr)

            for i in range(utf_data_l.num_rows):
                file_id = self._get_column_data(utf_data_l, i, "ID")
                file_size = self._get_column_data(utf_data_l, i, "FileSize")
                size_table[file_id] = file_size

                pos = self._get_column_position(utf_data_l, i, "FileSize")
                size_pos_table[file_id] = pos + data_l_pos

                col_type = self._get_column_type(utf_data_l, i, "FileSize")
                size_type_table[file_id] = col_type

                extract_size = self._get_column_data(utf_data_l, i, "ExtractSize")
                if extract_size is not None:
                    csize_table[file_id] = extract_size
                    pos = self._get_column_position(utf_data_l, i, "ExtractSize")
                    csize_pos_table[file_id] = pos + data_l_pos
                    col_type = self._get_column_type(utf_data_l, i, "ExtractSize")
                    csize_type_table[file_id] = col_type

                ids.append(file_id)

            utfr.close()

        if data_h is not None:
            ms = io.BytesIO(data_h)
            utfr = EndianReader(ms, False)
            utf_data_h = UTF(self.tools)
            utf_data_h.read_utf(utfr)

            for i in range(utf_data_h.num_rows):
                file_id = self._get_column_data(utf_data_h, i, "ID")
                file_size = self._get_column_data(utf_data_h, i, "FileSize")
                size_table[file_id] = file_size

                pos = self._get_column_position(utf_data_h, i, "FileSize")
                size_pos_table[file_id] = pos + data_h_pos

                col_type = self._get_column_type(utf_data_h, i, "FileSize")
                size_type_table[file_id] = col_type

                extract_size = self._get_column_data(utf_data_h, i, "ExtractSize")
                if extract_size is not None:
                    csize_table[file_id] = extract_size
                    pos = self._get_column_position(utf_data_h, i, "ExtractSize")
                    csize_pos_table[file_id] = pos + data_h_pos
                    col_type = self._get_column_type(utf_data_h, i, "ExtractSize")
                    csize_type_table[file_id] = col_type

                ids.append(file_id)

            utfr.close()

        # Sort IDs and create file entries
        ids.sort()
        base_offset = content_offset

        for file_id in ids:
            temp = FileEntry()
            temp.toc_name = "ITOC"
            temp.dir_name = None
            temp.file_name = f"{file_id:04d}"
            temp.file_size = size_table.get(file_id, 0)
            temp.file_size_pos = size_pos_table.get(file_id, -1)
            temp.file_size_type = size_type_table.get(file_id, None)

            if file_id in csize_table:
                temp.extract_size = csize_table[file_id]
                temp.extract_size_pos = csize_pos_table[file_id]
                temp.extract_size_type = csize_type_table[file_id]

            temp.file_type = "FILE"
            temp.file_offset = base_offset
            temp.id = file_id
            temp.user_string = None
            self.file_table.append(temp)

            # Update base offset
            file_size = temp.file_size
            if file_size % align > 0:
                base_offset += file_size + (align - (file_size % align))
            else:
                base_offset += file_size

        self.files = None
        return True

    def _read_etoc(self, br: EndianReader, start_offset: int) -> bool:
        br.seek(start_offset)
        if self.tools.read_cstring(br, 4) != "ETOC":
            br.close()
            return False

        self._read_utf_data(br)
        self.etoc_packet = self.utf_packet

        # Update ETOC entry
        for entry in self.file_table:
            if entry.file_name == "ETOC_HDR":
                entry.encrypted = self.is_utf_encrypted
                entry.file_size = len(self.etoc_packet)
                break

        ms = io.BytesIO(self.etoc_packet)
        utfr = EndianReader(ms, False)
        self.files = UTF(self.tools)
        if not self.files.read_utf(utfr):
            br.close()
            return False

        utfr.close()

        # Update local directories
        file_entries = [entry for entry in self.file_table if entry.file_type == "FILE"]
        for i, entry in enumerate(file_entries):
            if i < self.files.num_rows:
                entry.local_dir = self._get_column_data(self.files, i, "LocalDir")

        return True

    def _read_gtoc(self, br: EndianReader, start_offset: int) -> bool:
        br.seek(start_offset)
        if self.tools.read_cstring(br, 4) != "GTOC":
            br.close()
            return False

        # Skip header data
        br.seek(0xC, io.SEEK_CUR)
        return True

    def _read_utf_data(self, br: EndianReader):
        self.is_utf_encrypted = False
        br.is_little_endian = True

        self.unk1 = br.read_int32()
        self.utf_size = br.read_int64()
        self.utf_packet = br.read_bytes(self.utf_size)

        # Check for UTF header
        if (self.utf_packet[0] != 0x40 or self.utf_packet[1] != 0x55 or
                self.utf_packet[2] != 0x54 or self.utf_packet[3] != 0x46):  # @UTF
            self.utf_packet = self._decrypt_utf(self.utf_packet)
            self.is_utf_encrypted = True

        br.is_little_endian = False

    def _decrypt_utf(self, input_data: bytes) -> bytes:
        result = bytearray(len(input_data))
        m = 0x0000655f
        t = 0x00004115

        for i in range(len(input_data)):
            d = input_data[i]
            d = d ^ (m & 0xff)
            result[i] = d
            m = (m * t) & 0xFFFFFFFF  # Keep within 32-bit range

        return bytes(result)

    def decompress_crilayla(self, input_data: bytes, uncompressed_size: int) -> bytes:
        br = EndianReader(io.BytesIO(input_data), True)
        br.seek(8)  # Skip CRILAYLA header

        uncompressed_size_from_header = br.read_int32()
        uncompressed_header_offset = br.read_int32()

        result = bytearray(uncompressed_size_from_header + 0x100)

        # Copy uncompressed header
        header_start = uncompressed_header_offset + 0x10
        result[0:0x100] = input_data[header_start:header_start + 0x100]

        input_end = len(input_data) - 0x100 - 1
        input_offset = input_end
        output_end = 0x100 + uncompressed_size_from_header - 1
        bit_pool = 0
        bits_left = 0
        bytes_output = 0
        vle_lens = [2, 3, 5, 8]

        def get_next_bits(bit_count: int) -> int:
            nonlocal input_offset, bit_pool, bits_left
            out_bits = 0
            num_bits_produced = 0

            while num_bits_produced < bit_count:
                if bits_left == 0:
                    bit_pool = input_data[input_offset]
                    bits_left = 8
                    input_offset -= 1

                bits_this_round = min(bits_left, bit_count - num_bits_produced)
                out_bits <<= bits_this_round
                out_bits |= (bit_pool >> (bits_left - bits_this_round)) & ((1 << bits_this_round) - 1)
                bits_left -= bits_this_round
                num_bits_produced += bits_this_round

            return out_bits

        while bytes_output < uncompressed_size_from_header:
            if get_next_bits(1) > 0:
                backreference_offset = (output_end - bytes_output +
                                        get_next_bits(13) + 3)
                backreference_length = 3
                vle_level = 0

                for vle_level in range(len(vle_lens)):
                    this_level = get_next_bits(vle_lens[vle_level])
                    backreference_length += this_level
                    if this_level != ((1 << vle_lens[vle_level]) - 1):
                        break

                if vle_level == len(vle_lens):
                    while True:
                        this_level = get_next_bits(8)
                        backreference_length += this_level
                        if this_level != 255:
                            break

                for i in range(backreference_length):
                    result[output_end - bytes_output] = result[backreference_offset]
                    bytes_output += 1
                    backreference_offset -= 1
            else:
                # Verbatim byte
                result[output_end - bytes_output] = get_next_bits(8)
                bytes_output += 1

        br.close()
        return bytes(result)

    def _get_columns_data2(self, utf: UTF, row: int, name: str, data_type: int):
        temp = self._get_column_data(utf, row, name)

        if temp is None:
            if data_type == 0:  # byte
                return 0xFF
            elif data_type == 1:  # short
                return 0xFFFF
            elif data_type == 2:  # int
                return 0xFFFFFFFF
            elif data_type == 3:  # long
                return 0xFFFFFFFFFFFFFFFF

        return temp

    def _get_column_data(self, utf: UTF, row: int, name: str):
        try:
            for i in range(utf.num_columns):
                if utf.columns[i].name == name:
                    return utf.rows[row].rows[i].get_value()
        except Exception as e:
            print(f"Error getting column data: {e}")
        return None

    def _get_column_position(self, utf: UTF, row: int, name: str) -> int:
        try:
            for i in range(utf.num_columns):
                if utf.columns[i].name == name:
                    return utf.rows[row].rows[i].position
        except Exception as e:
            print(f"Error getting column position: {e}")
        return -1

    def _get_column_type(self, utf: UTF, row: int, name: str):
        try:
            for i in range(utf.num_columns):
                if utf.columns[i].name == name:
                    return utf.rows[row].rows[i].get_value_type()
        except Exception as e:
            print(f"Error getting column type: {e}")
        return None

    def update_file_entry(self, file_entry: FileEntry):
        if file_entry.file_type not in ["FILE", "HDR"]:
            return

        update_me = None
        if file_entry.toc_name == "CPK":
            update_me = self.cpk_packet
        elif file_entry.toc_name == "TOC":
            update_me = self.toc_packet
        elif file_entry.toc_name == "ITOC":
            update_me = self.itoc_packet
        elif file_entry.toc_name == "ETOC":
            update_me = self.etoc_packet
        else:
            raise Exception(f"I need to implement this TOC: {file_entry.toc_name}")

        # Update values
        if file_entry.extract_size_pos > 0:
            update_me = self._update_value(update_me, file_entry.extract_size,
                                           file_entry.extract_size_pos, file_entry.extract_size_type)

        if file_entry.file_size_pos > 0:
            update_me = self._update_value(update_me, file_entry.file_size,
                                           file_entry.file_size_pos, file_entry.file_size_type)

        offset_adjustment = 0 if file_entry.toc_name == "TOC" else 0x800
        if file_entry.file_offset_pos > 0:
            update_me = self._update_value(update_me, file_entry.file_offset - offset_adjustment,
                                           file_entry.file_offset_pos, file_entry.file_offset_type)

        # Update the appropriate packet
        if file_entry.toc_name == "CPK":
            self.cpk_packet = update_me
        elif file_entry.toc_name == "TOC":
            self.toc_packet = update_me
        elif file_entry.toc_name == "ITOC":
            self.itoc_packet = update_me
        elif file_entry.toc_name == "ETOC":
            self.etoc_packet = update_me

    def _update_value(self, packet: bytes, value, pos: int, value_type) -> bytes:
        packet_list = bytearray(packet)

        if value_type == int:  # Assuming 32-bit int
            if pos + 4 <= len(packet_list):
                packet_list[pos:pos + 4] = struct.pack('<I', value)
        elif value_type == type(0):  # int
            if pos + 4 <= len(packet_list):
                packet_list[pos:pos + 4] = struct.pack('<I', value)
        # Add other type conversions as needed

        return bytes(packet_list)

    def write_cpk(self, writer: EndianWriter):
        self._write_packet(writer, "CPK ", 0, self.cpk_packet)
        writer.seek(0x800 - 6)
        writer.write_bytes(b"(c)CRI")

    def write_toc(self, writer: EndianWriter):
        self._write_packet(writer, "TOC ", self.toc_offset, self.toc_packet)

    def write_itoc(self, writer: EndianWriter):
        self._write_packet(writer, "ITOC", self.itoc_offset, self.itoc_packet)

    def write_etoc(self, writer: EndianWriter):
        self._write_packet(writer, "ETOC", self.etoc_offset, self.etoc_packet)

    def write_gtoc(self, writer: EndianWriter):
        self._write_packet(writer, "GTOC", self.gtoc_offset, self.gtoc_packet)

    def _write_packet(self, writer: EndianWriter, packet_id: str, position: int, packet: bytes):
        if position != 0xFFFFFFFFFFFFFFFF:
            writer.seek(position)
            encrypted = self._decrypt_utf(packet)  # Note: encryption/decryption is the same
            writer.write_bytes(packet_id.encode('ascii'))
            writer.write_int32(0)
            writer.write_uint64(len(encrypted))
            writer.write_bytes(encrypted)


def main():
    print("CriPakTools - Python版本")
    print("基于Falo在Xentax论坛发布的代码，由FuwaNovels的Nanashi3修改")
    print("插入代码由EsperKnight提供\n")

    parser = argparse.ArgumentParser(description='CriPakTools - CPK文件处理工具')
    parser.add_argument('cpk_file', help='CPK文件路径')
    parser.add_argument('extract_file', nargs='?', help='要提取的文件名或"ALL"提取所有文件')
    parser.add_argument('replace_with', nargs='?', help='用于替换的文件路径')
    parser.add_argument('output_file', nargs='?', help='输出CPK文件路径')

    args = parser.parse_args()

    if not args.cpk_file:
        print("CriPakTool 用法:")
        print("python cri_pak_tools.py IN_FILE - 显示所有包含的块")
        print("python cri_pak_tools.py IN_FILE EXTRACT_ME - 提取一个文件")
        print("python cri_pak_tools.py IN_FILE ALL - 提取所有文件")
        print("python cri_pak_tools.py IN_FILE REPLACE_ME REPLACE_WITH [OUT_FILE] - 用REPLACE_WITH替换REPLACE_ME")
        return

    cpk_name = args.cpk_file
    cpk_path = Path(cpk_name)
    input_name = cpk_path.name.replace(cpk_path.suffix, "")
    tools = Tools()
    cpk = CPK(tools)

    if not cpk.read_cpk(cpk_name):
        print(f"无法读取CPK文件: {cpk_name}")
        return

    with open(cpk_name, 'rb') as f:
        old_file = EndianReader(f, True)

        if not args.extract_file:
            # 显示所有文件
            entries = sorted([e for e in cpk.file_table if e.file_type == "FILE"],
                             key=lambda x: x.file_offset)
            for entry in entries:
                path = ""
                if entry.dir_name:
                    path = f"{entry.dir_name}/"
                print(f"{path}{entry.file_name}")

        elif not args.replace_with:
            # 提取文件
            extract_me = args.extract_file
            if extract_me.upper() == "ALL":
                entries = [e for e in cpk.file_table if e.file_type == "FILE"]
            else:
                entries = []
                for entry in cpk.file_table:
                    if entry.file_type == "FILE":
                        path = ""
                        if entry.dir_name:
                            path = f"{entry.dir_name}/"
                        full_path = f"{path}{entry.file_name}"
                        if full_path.lower() == extract_me.lower():
                            entries.append(entry)

            if not entries:
                print(f"找不到文件: {extract_me}")
                return

            for entry in entries:
                # 创建目录
                if entry.dir_name:
                    os.makedirs(entry.dir_name, exist_ok=True)

                old_file.seek(entry.file_offset)

                # 检查压缩
                is_comp = old_file.read_bytes(8)
                old_file.seek(entry.file_offset)

                chunk = old_file.read_bytes(entry.file_size)
                if is_comp == b"CRILAYLA":
                    size = entry.extract_size if entry.extract_size else entry.file_size
                    chunk = cpk.decompress_crilayla(chunk, size)

                output_path = f"{input_name}_extract/"
                os.makedirs(output_path, exist_ok=True)
                if entry.dir_name:
                    output_path = f"{entry.dir_name}/"
                output_path += str(entry.file_name)

                print(f"正在提取: {output_path}")
                with open(output_path, 'wb') as out_file:
                    out_file.write(chunk)

        else:
            # 替换文件
            if not args.replace_with:
                print("插入用法: python cri_pak_tools.py IN_CPK REPLACE_THIS REPLACE_WITH [OUT_CPK]")
                return

            ins_name = args.extract_file
            replace_with = args.replace_with

            # 确定输出文件名
            if args.output_file:
                output_name = args.output_file
            else:
                output_name = cpk_name + ".tmp"

            with open(output_name, 'wb') as new_file:
                new_cpk = EndianWriter(new_file, True)
                entries = sorted([e for e in cpk.file_table if e.file_type != "CONTENT"],
                                 key=lambda x: x.file_offset)

                for entry in entries:
                    if entry.file_type == "FILE":
                        # 填充到内容偏移量
                        if new_cpk.tell() < cpk.content_offset:
                            pad_length = cpk.content_offset - new_cpk.tell()
                            for _ in range(pad_length):
                                new_cpk.write_byte(0)

                    if str(entry.file_name) != ins_name:
                        old_file.seek(entry.file_offset)
                        entry.file_offset = new_cpk.tell()
                        cpk.update_file_entry(entry)

                        chunk = old_file.read_bytes(entry.file_size)
                        new_cpk.write_bytes(chunk)
                    else:
                        # 替换文件
                        with open(replace_with, 'rb') as replace_file:
                            newbie = replace_file.read()

                        entry.file_offset = new_cpk.tell()
                        entry.file_size = len(newbie)
                        if entry.extract_size is not None:
                            entry.extract_size = len(newbie)
                        cpk.update_file_entry(entry)
                        new_cpk.write_bytes(newbie)

                    # 对齐到0x800边界
                    if new_cpk.tell() % 0x800 > 0:
                        cur_pos = new_cpk.tell()
                        pad_count = 0x800 - (cur_pos % 0x800)
                        for _ in range(pad_count):
                            new_cpk.write_byte(0)
                    else:
                        # Content条目只更新位置
                        cpk.update_file_entry(entry)

                # 写入各个部分
                cpk.write_cpk(new_cpk)
                cpk.write_toc(new_cpk)
                cpk.write_itoc(new_cpk)
                cpk.write_etoc(new_cpk)
                cpk.write_gtoc(new_cpk)

                new_cpk.close()

            old_file.close()

            # 如果未指定输出文件，则替换原文件
            if not args.output_file:
                os.remove(cpk_name)
                os.rename(output_name, cpk_name)


if __name__ == "__main__":
    main()
