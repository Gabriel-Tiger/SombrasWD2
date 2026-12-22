"""Leitura de um objeto de shader dos arquivos FAT5/11 de Watch Dogs 2 (PC)."""
from pathlib import Path
from struct import iter_unpack, pack, unpack_from

HEADER = bytes.fromhex("35544146 0b000000 01064600 ffffffff ffffffff 00000000")
DATA = Path(__file__).resolve().parents[2] / "data_win64"


def decompress(src, size):
    """LZ4LW: deslocamento estendido e final literal do bloco in-place."""
    pos = 0
    out = bytearray()

    def byte():
        nonlocal pos
        pos += 1
        return src[pos - 1]

    def length(value):
        if value == 15:
            while True:
                more = byte()
                value += more
                if more != 255:
                    break
        return value

    while pos < 4 and byte() & 128:
        pass
    while len(out) < size - len(src) + pos:
        token = byte()
        count = length(token >> 4)
        out.extend(src[pos:pos + count])
        pos += count
        distance = byte() | (byte() << 8)
        if distance >= 0xe000:
            distance += byte() << 13
        count = length(token & 15) + 4
        if not 0 < distance <= len(out) or len(out) + count > size:
            raise ValueError("Bloco LZ4LW invalido")
        run = out[-distance:][:count]
        out.extend((run * ((count + len(run) - 1) // len(run)))[:count])
    out.extend(src[len(src) - size + len(out):])
    if len(out) != size:
        raise ValueError("Tamanho de shader incorreto")
    return bytes(out)


def read_object(stem, key):
    fat = stem.with_suffix(".fat").read_bytes()
    if fat[:24] != HEADER or len(fat) != 32 + 20 * unpack_from("<I", fat, 24)[0]:
        raise ValueError(f"Indice incompativel: {stem}")
    for entry, location, flags in iter_unpack("<QQI", fat[28:-4]):
        if key != entry:
            continue
        with stem.with_suffix(".dat").open("rb") as dat:
            dat.seek(location >> 30)
            raw = dat.read(location & 0x3fffffff)
        if flags == 0:
            return raw
        if flags & 3 == 2 and flags >> 2 < 100000:
            return decompress(raw, flags >> 2)
        raise ValueError("Objeto inesperado")
    raise KeyError(hex(key))


def build_index(objects):
    data, fat = bytearray(), bytearray(HEADER + pack("<I", len(objects)))
    for key, obj in sorted(objects.items()):
        fat.extend(pack("<QQI", key, (len(data) << 30) | len(obj), 0))
        data.extend(obj)
    return bytes(fat) + bytes(4), bytes(data)
