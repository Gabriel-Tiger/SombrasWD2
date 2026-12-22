"""Gera SombrasWD2/arquivos/patch3.{fat,dat} sem instalar nada."""
from hashlib import sha256
from pathlib import Path
from struct import pack, pack_into, unpack_from
from tempfile import TemporaryDirectory

from pacote import DATA, build_index, read_object


# Versões exatas de SkyLightComputation. A versão do patch usa um cbuffer
# diferente. Não se deve substituir uma versão pela outra.
TARGETS = (
    ("shadersobj", 0xB610ACC6F155C31E,
     "e3a1e21de0d906e5a5478e95cfd8994f29d8fc5edd083f9f93bcf4eba131df80",
     "e4d7d2186c286cdd632c9e7986f9a540"),
    ("patch", 0xBDA417D90674CED7,
     "2665513db3b15ffce9da5ffbece9b7a642c09b8b15285544fbc17ba81fce01b3",
     "59441c291d251610d8db1d6c93349d36"),
)
OUTPUT = Path(__file__).resolve().parents[1] / "arquivos"
SYNC = pack("<I", 0x010048BE)  # DeviceMemoryBarrierWithGroupSync / sync_uglobal_t


def repair(obj, expected, checksum):
    if sha256(obj).hexdigest() != expected or obj[:8] != b"\0\0\0\0DXBC":
        raise ValueError("Shader diferente do esperado. Confira a versao do jogo.")
    dx = bytearray(obj[4:])
    shex, stat = unpack_from("<II", dx, 44)
    if dx[shex:shex + 4] != b"SHEX" or dx[stat:stat + 4] != b"STAT":
        raise ValueError("Layout DXBC inesperado")

    # São oito etapas (128, 64, ..., 1) de redução de SkyTempAccumulationBuffer
    # e uma leitura final para SkyLightBufferWrite. A barreira tem de estar
    # ANTES de cada IF, onde todas as 256 threads ainda participam.
    pos = shex + 16
    branches = []
    while pos < stat:
        token = unpack_from("<I", dx, pos)[0]
        opcode = token & 0x7ff
        words = (token >> 24) & 127
        if opcode == 53:  # CUSTOMDATA: tamanho no token seguinte
            words = unpack_from("<I", dx, pos + 4)[0]
        if not words or opcode == 190:
            raise ValueError("Instrucao inesperada ou shader ja sincronizado")
        if opcode == 31:  # IF
            branches.append((pos, token))
        pos += 4 * words
    if pos != stat or [t for _, t in branches] != [0x0304001F] * 8 + [0x0200001F]:
        raise ValueError("Reducao de luz nao reconhecida")

    count = len(branches)
    # Tamanho do contêiner, posição de STAT, comprimentos de SHEX em bytes
    # e DWORDs, contadores de instruções e de sincronizações em STAT.
    for offset, delta in ((24, 4 * count), (48, 4 * count), (shex + 4, 4 * count),
                          (shex + 12, count), (stat + 8, count), (stat + 8 + 34 * 4, count)):
        pack_into("<I", dx, offset, unpack_from("<I", dx, offset)[0] + delta)
    for offset, _ in reversed(branches):
        dx[offset:offset] = SYNC

    # Soma DXBC pré-calculada para este resultado exato, validado pelo D3D11.
    dx[4:20] = bytes.fromhex(checksum)
    return obj[:4] + dx


def main():
    objects = {}
    for name, key, expected, checksum in TARGETS:
        obj = read_object(DATA / name, key)
        objects[key] = repair(obj, expected, checksum)
    fat, dat = build_index(objects)
    # Os checksums DXBC só valem para o bytecode exato testado na GPU.
    if (sha256(fat).hexdigest() != "a6983f68cb1b62ae4201a00ee7b3d51b847a5998fa5bc7706d6fbcf922171596"
            or sha256(dat).hexdigest() != "2984b0857579b05df8a5816d5ce29d61032b1811cbd857140cc78a783b8ab4df"):
        raise ValueError("O pacote difere da versao validada em Direct3D 11")
    OUTPUT.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=OUTPUT) as folder:
        stem = Path(folder) / "patch3"
        stem.with_suffix(".fat").write_bytes(fat)
        stem.with_suffix(".dat").write_bytes(dat)
        for key, obj in objects.items():
            if read_object(stem, key) != obj:
                raise ValueError("Falha na verificacao do pacote")
        for ext in (".dat", ".fat"):
            src = stem.with_suffix(ext)
            src.replace(OUTPUT / src.name)
    print("Pacote gerado e relido em", OUTPUT)


if __name__ == "__main__":
    main()
