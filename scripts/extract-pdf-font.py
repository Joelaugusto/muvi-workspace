#!/usr/bin/env python3
"""Repackage one unmodified OpenType face from a trusted TTC for PDF embedding."""
import argparse
from pathlib import Path
import struct


def extract(source: Path, postscript_name: str, destination: Path) -> None:
    raw = source.read_bytes()
    if raw[:4] != b'ttcf':
        raise ValueError('Expected an OpenType collection')
    count = struct.unpack_from('>I', raw, 8)[0]
    for offset in struct.unpack_from(f'>{count}I', raw, 12):
        signature, tables = struct.unpack_from('>4sH', raw, offset)
        if signature not in (b'OTTO', b'\x00\x01\x00\x00'):
            raise ValueError('Unsupported SFNT signature')
        records = [struct.unpack_from('>4sIII', raw, offset + 12 + 16 * i) for i in range(tables)]
        name = next(record for record in records if record[0] == b'name')
        _, name_offset, name_length = name[1:]
        data = raw[name_offset:name_offset + name_length]
        _, names, strings = struct.unpack_from('>HHH', data)
        matched = False
        for i in range(names):
            platform, _, _, name_id, length, pos = struct.unpack_from('>HHHHHH', data, 6 + i * 12)
            if name_id == 6:
                value = data[strings + pos:strings + pos + length]
                value = value.decode('utf-16-be' if platform in (0, 3) else 'mac-roman')
                matched |= value == postscript_name
        if not matched:
            continue
        records = [record for record in records if record[0] != b'DSIG']
        count = len(records)
        power = 2 ** (count.bit_length() - 1)
        result = bytearray(struct.pack('>4sHHHH', signature, count, power * 16, power.bit_length() - 1, count * 16 - power * 16) + b'\0' * (16 * count))
        head = None
        for i, (tag, checksum, table_offset, length) in enumerate(records):
            if table_offset + length > len(raw):
                raise ValueError('Invalid font table bounds')
            start = len(result)
            result.extend(raw[table_offset:table_offset + length])
            result.extend(b'\0' * ((-len(result)) % 4))
            struct.pack_into('>4sIII', result, 12 + i * 16, tag, checksum, start, length)
            if tag == b'head':
                head = start
                struct.pack_into('>I', result, head + 8, 0)
        if head is None:
            raise ValueError('Missing head table')
        checksum = sum(struct.unpack(f'>{len(result)//4}I', result)) & 0xffffffff
        struct.pack_into('>I', result, head + 8, (0xb1b0afba - checksum) & 0xffffffff)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(result)
        return
    raise ValueError('Font face was not found')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('postscript_name')
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    extract(args.source, args.postscript_name, args.destination)
