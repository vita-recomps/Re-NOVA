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

## Decrypted 1.05 archives (Vita3K's install, `extracted/decrypted-1.05/`)

| File | SHA-256 |
|---|---|
| `NOVA_FileList_Vita_patch.cpk` (1.05, 154,735,600 bytes) | `ddd82122dd8cb6436566266879251b85c0b41cd758791bfd4f1e16239d9f9ba9` |
| `NOVA_FileList_Vita_movie.cpk` (original, 395,112,448 bytes) | `b006fcbf06008c1271b47b3999798e042243c6c99de570a6e069188ec971a01e` |

The dump's own copies of these (`app/`, `patch/`) are encrypted.

## Decrypted modules (1.05, `re-nova.exe --dump-elfs`, relocated as loaded)

| Module | Load address | SHA-256 |
|---|---|---|
| `eboot.bin` as installed by Vita3K (decrypted SELF) | | `3bfc7a17c01c0cd3fa0a0c5971725615f12118f451a820bb758b569a6b046a2a` |
| `eboot.elf` | `0x81000000` | `abb45e179726d3021de144a900f912534fa6879061e068228cc0cd55286edcf3` |
| `libc.elf` | `0x80321000` | `ceae2efc53f53ca6ffd89af608d336c46904252d3f91c151a9420b389dadcdc6` |
| `libfios2.elf` | `0x80374000` | `7e098c052dda1daf63e42636c19986967e545f4c546d8f3b043fed4abcf16b89` |
| firmware `sysmodule` | `0x8031C000` | `9303509d5aa8c6cebd1bf942e9191475227d609bd8ea6243728800ade3829f0c` |
| firmware `libSceFt2` | `0x8039F000` | `e7f49c3daafc1af75e9023f2b9f6530156d1da5e45630786a63c2a207682b8dc` |
| firmware `libpvf` | `0x803F0000` | `a444f772730b4564a6206c6506896624a57cd0de06f3179f25c6609b13a0c690` |
| firmware `libsystemgesture` | `0x804F9000` | `ec445beafe377cd0bb81465e7797df4597a79a57e40efa2aa8ad74c62c31e905` |
| firmware `libscemp4` (first load) | `0x80876000` | `814d620c5a83e252ac777a2914d40db333e1a1edee3118aacb09c17cf01f4dd4` |
| firmware `libsceavplayer` | `0x80887000` | `884f1e86c7f345f6939a53d65ec0bece93902feadd7ce82c5b46266206a4def7` |

## English patch builds (`NOVA_FileList_Vita_patch.cpk`, SHA-1)

| Build | Date | Size | SHA-1 |
|---|---|---|---|
| "formal 1.0 release" = arks-layer.com's `Nova EN Patch v1.0.1.zip` (the reference, D3; MD5 `69ffafa966fd6932775c60c5d84f3b3d`, both hashes as published in the GBATemp thread) | 2026-11-12 (zip dated 11-13) | 233,072,176 | `af1f1669bc8471ce80669baa6cc2f7c67d637d08` |
| Arks-Layer direct download v1.1.0 | fetched 2026-12-13 | 239,715,792 | `b5977b1693e99d4d3c17de48d5c545d2889a4dbe` |
| the dump's | 2024-08-26 | 232,657,896 | `8e8625076e556ad53a86dc882cc380bc635aa358` |
| beta (Discord) | 2026-10-24 | 231,492,320 | `72cc638392dd72ee190b81face67b5e5888d74f6` |
| beta (Discord) | 2026-10-24 | 170,634,536 | `0b745c96e5643356fad4861dab72d78da8441944` |

English cutscenes (`NOVA_FileList_Vita_movie.cpk`, 2022 hard-subbed build):
395,276,064 bytes, CRC32 `5dee36d9` (the dump's copy). The direct download
on 2026-12-13 was 395,276,064 bytes, SHA-1 `ce6f017f8902b247ebec38840bb34270d7916bca`.

## Add-ons (plain dumps, `<id>/<id>.cpk`)

| File | Size | SHA-256 |
|---|---|---|
| `DITM000000000043` | 1,880,344 | `8abf4f37511cc44b3f1c3a3f5014338f96f8d321889d127a7d343d910f08a5bd` |
| `DITM000000000044` | 1,814,800 | `aa4bfab799daa030a9536a8ee063ea040c0846689676f8d1ed9caf46b74ab4f3` |
| `DITM000000000045` | 1,915,216 | `257ea7b83ee6471d285ce69b126eff7a124b4c914c0f9671b23308b5e37155dc` |
| `DITM000000000046` | 1,808,704 | `56eefdc902caef567efbfa55b1a8bd7648ae6a39057a0c7f763a8390a9d04f9e` |
| `DITM000000000047` | 1,859,904 | `9235b525364292cd004089bffb9b0aaa521fa77cab1c7ca5817e9c6655d7c5fc` |
| `DITM000000000048` | 1,693,928 | `908b38cb2ec5cdcaabc50902cf2fee2cb98c87ce633d05966bc624720f50f882` |
| `DITM000000000049` | 1,788,176 | `8ba403b1ce0700fe26e1093bb77e6d04af9b500a14662309f746227efd0d78fa` |
| `DQST000000000001` | 47,360 | `07874ea1538490fa262a29e857ba78683fdfb8b6db27f31a51f1812fd7e4d087` |
| `DQST000000000002` | 55,568 | `e22bc6a152d552f868cdc440d7372c649e114cdada1c845cfc365e203fca9f61` |
| `DQST000000000003` | 59,664 | `2aaa5b2a3f28a85f54701759c84c415bd3c7ecccc8eaf844e3d4418e180878d5` |
| `DQST000000000005` | 6,894,872 | `bdb97484d6f1141b835924a6dde87631f74d4e2abb1341540f96036eab4f34c5` |
| `DQST000000000006` | 5,494,072 | `75d73eaa9ec849daaeeaf9b50bb21ee054f9519a67804b94d17e1c7a5dd70fd5` |
| `DQST000000000007` | 10,548,808 | `38bec03bfe694716622cb239aeed1c8bf612f00b804bb6fadd4be3c8c13a106c` |
| `DQST000000000008` | 6,792,688 | `6cfe4fb48dd13ace404d9ee9926c27b7f605187a37a28b5c483bf38c50750217` |
| `DQST000000000009` | 7,759,672 | `2f998b92e60b1f25f6d91e9e79ceb238e9e3fa3dbcea4b5c8014ed870a1887d2` |
| `DQST000000000010` | 8,523,408 | `1a564fb2a8bbd640158a56275e191353bc3f57c1214ee71f398cb92fff154ecf` |
| `DQST000000000018` | 59,672 | `3888ff0beb200b56e1885be63050580d7c1c8180b2bdbc34502081a1c446e4cd` |
| `DQST000000000020` | 57,624 | `b190dc801f76ff61b592a6c87ce4db4efe9445f193aa94549b61ae6c43635096` |
| `DQST000000000021` | 55,576 | `59e5c44268da95ebec185552addaf0afac4b39820cb8fc3a8e62636627950d46` |
| `DQST000000000022` | 55,560 | `29b180fe826141d0535c971a7a5d067e1231f4894aa00d7a51ca6091e7a6fb25` |
| `DQST000000000023` | 51,464 | `5b65a0a545c0029515f3ee403bf275ace94728b768925c41a83a5cef589a0c76` |
| `DQST000000000024` | 80,240 | `1785b5ce565f3bc10b202bcb6b4411753df0fcca933d1fe4ffaf8563f5199311` |
| `DQST000000000025` | 74,080 | `f01464f4826a9d7799c732868253ed1ffa46ff1a6406e9239400552e7396aa6d` |
| `DQST000000000027` | 78,184 | `081243122bd63152548862beefb49ad92f4515c25fd88c066b15237595a21f38` |
| `DQST000000000028` | 74,080 | `e3d3ab206dbede58ebff7f5d820f16bf3139ece5cd1c30299e277555931c390e` |
