# Hashes

SHA-256 unless noted. The files themselves are never committed.

## The dump (PCSG00351, NoNpDrm zip, "v1.05, English 08-25-2024")

Encrypted files as dumped (the SELFs; decrypted ELF hashes come with the
ELF dump).

| File | 1.00 (`app/`) | 1.05 (`patch/`) |
|---|---|---|
| `eboot.bin` | `245c3ec00d1baf318129b65b40c4bc39c5ac8b5a4b9de4ecc2992e793aa016f2` | `61310362411add2e32089218a4f5b72147d3a99752307de45cea623b9bcb09da` |
| `sce_module/libc.suprx` | `db7604952d813c38a7a5ff2ecfe632092623afbb3b822d13bf2e8e46b3ffd30c` | `7e5c4b4de61aa05385605ac0c3d509adc9c34ba10ff54c01250bcd70cddab0ff` |
| `sce_module/libfios2.suprx` | `ac59ec616e7b5c5600ee45be80dc0f7a5f00abeed22363911705473e0de13661` | `556cd74994caecc7e2900a8eb945048cda648bdde49a52db87401ecfb05fc738` |
| `sce_module/libult.suprx` | `65606212f6514841fa463a19c57665051a9125f2ce0a38db26b0e7e7620b92d0` | `cecc3bbe499d936a77179d19afe84d4f67af197127f463485cac6b615028d00b` |
| `sce_module/libsmart.suprx` | `df4fb5829e634ff181a98e64568d41470150dd32c2365c2a5e25ff5b5dfd9415` | `de7e1eab66ff9335930f199f06d7471aa671767aae184eb6d3daeaca8f5f7a63` |
| `sce_module/libface.suprx` | `2a7364557e4700290cb60616e5cf24ac945d85ce39b2ef76206859e2c3dc9cda` | `9640897fea3718d53fe9542577dc70ef5277b523d312b5c56aa72b2ec9a0d5e0` |

CRC32 from the zip: 1.00 eboot `e86fce8f`, 1.05 eboot `07cb5e67`;
`NOVA_FileList_Vita.cpk` `5e43015b`, original `NOVA_FileList_Vita_movie.cpk`
`9a342797`, 1.05 `NOVA_FileList_Vita_patch.cpk` `7453a8b0`.

## English patch builds (`NOVA_FileList_Vita_patch.cpk`, SHA-1)

| Build | Date | Size | SHA-1 |
|---|---|---|---|
| v1.0.1 (arks-layer.com zip; the reference, D3) | 2026-11-13 | 233,072,176 | `1327d7343a1918c742b5bf223832616e44825598` |
| "formal 1.0 release" (published in the GBATemp thread, MD5 `69ffafa966fd6932775c60c5d84f3b3d`) | 2026-11-12 | | `af1f1669bc8471ce80669baa6cc2f7c67d637d08` |
| the dump's | 2024-08-26 | 232,657,896 | `8e8625076e556ad53a86dc882cc380bc635aa358` |
| beta (Discord) | 2026-10-24 | 231,492,320 | `72cc638392dd72ee190b81face67b5e5888d74f6` |
| beta (Discord) | 2026-10-24 | 170,634,536 | `0b745c96e5643356fad4861dab72d78da8441944` |

English cutscenes (`NOVA_FileList_Vita_movie.cpk`, 2022 hard-subbed build):
395,276,064 bytes, CRC32 `5dee36d9` (the dump's copy).
