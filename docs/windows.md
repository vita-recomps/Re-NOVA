# Windows packaging

For player setup instructions, see [INSTALLING](INSTALLING.md#windows). For
general source builds and CI releases, see [BUILDING](BUILDING.md).

Start with a recursive checkout and the build prerequisites in
`third_party/recomp`. From a Windows x64 developer shell, build the
frontend and then package it with the kit's pinned desktop setup tools.

```powershell
python -I third_party/recomp/tools/build-vita3k.py --project . --games-only --reconfigure --target re-nova
python -I tools/build-windows.py release --bin build/vita3k-games/bin/RelWithDebInfo --out build/windows/re-nova --zip
python -I tools/build-windows.py check build/windows/re-nova
```

Reconfigure after updating the runtime pin. CMake records the Git
revision and remote at configure time. Use a public checkout for
distribution and check the reported revision against the submodule.
Use a new output directory each time. The wrapper checks the required
payload and rejects game archives, saves, generated modules and logs
before creating the ZIP. Leave the staging directory untouched. Test
an extracted copy in a separate writable folder. Never distribute an
installed copy, the local test folder made by `make-dist.py`, or any
downloaded patch files.

## Testing the installer

Start `re-nova.exe` for the setup window. To automate a test, run the
following from the extracted copy, replacing the example paths.

```powershell
$python = '.\setup\python\python.exe'
$setup = '.\setup\kit\tools\setup.py'
& $python -I $setup --install .\game.zip --offline .\offline --translation japanese
& $python -I $setup --translation .\english.zip --cutscenes .\NOVA_FileList_Vita_movie.cpk
& $python -I $setup --translation download
& $python -I $setup --install .\addcont
& $python -I $setup --update --console
```

Use repeated `--install` arguments for separate game, update and add-on
inputs in that order. The CLI leaves language settings unchanged when
`--translation` is omitted. When a dump includes an older mod, select
the desired translation explicitly. A local folder may hold the CPKs
directly or beneath `rePatch/PCSG00351`. Without a movie file the local
option keeps any existing cutscene override. The online option reads the
two direct links from [Arks-Layer](https://arks-layer.com/nova.html)
each time. The bundled compiler works offline. The firmware folder must
contain both supported PUPs to avoid fallback downloads.

For an upgrade test, record hashes of the four save files, the INI and
the nine native DLLs before unpacking the next release over the test
copy. Compare them after updating. A changed native build manifest can
require new DLLs. Confirm that Continue loads the same character and
that game settings survive a restart.
