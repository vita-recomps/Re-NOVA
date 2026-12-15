Re:NOVA brings Phantasy Star Nova (PCSG00351, update 1.05) to Windows.

The English translation is by Arks-Layer. Their page is
https://arks-layer.com/nova.html and the translation sources are at
https://github.com/Arks-Layer/PSNovaTranslations. This folder ships none
of their files.

Save transfers
--------------
Close the game. Run re-nova.exe --export-save backup to copy your saves
to an empty folder. Use re-nova.exe --import-save backup to import a
decrypted save folder or ZIP. The previous saves go to a dated folder
under re-nova/save-backups. Add --slot 0 to transfer only the first slot
without system data. Use --player 2 through 4 for another local player.

First start
-----------
Extract the full release to a writable folder and run re-nova.exe.
Choose your own PCSG00351 dump as a ZIP or folder. Include update 1.05
and any optional add-ons. Encrypted NoNpDrm dumps also need their
licence files. Setup installs the firmware and compiles the game on your
PC. To reopen setup, run re-nova.exe --install.

Fresh installs default to Japanese with rePatch disabled. Select
"Download patch + movies" to download both from Arks-Layer. In "Local
files", choose a ZIP or a patch CPK. You can also supply a movie CPK.

Firmware
--------
For offline setup, put PSVUPDAT.PUP and PSP2UPDAT.PUP in the offline
folder next to re-nova.exe. Setup downloads missing firmware. Choose
Japanese or supply local English files to avoid downloading the
translation.

Command line
------------
re-nova.exe --dump GAME.zip hands a game straight to the importer.
The setup also runs on its own with the bundled interpreter.

    setup\python\python.exe -I setup\kit\tools\setup.py --install "GAME.zip" --translation download

Replace download with japanese or a local path to a ZIP, patch CPK or
folder.
--cutscenes PATH adds an optional local movie CPK.

Controls
--------
Circle confirms and Cross cancels, as on the Vita. The mouse acts as the
touchscreen. Press Tab to capture the cursor and aim, then press it
again or Esc to release. Start skips the opening movie.

Before an upgrade
-----------------
Back up the fs folder and re-nova.ini before upgrading to a new build.
Close the game and extract the new release over the same folder.

Credits
-------
* Arks-Layer, the English translation of Phantasy Star Nova.
* The Vita3K project, https://github.com/Vita3K/Vita3K, the runtime
  this release is built on.
