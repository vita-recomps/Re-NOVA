Re:NOVA for Linux x86-64 and Steam Deck
Phantasy Star Nova (PCSG00351, update 1.05)

Thank you to Arks-Layer for the English translation.
https://arks-layer.com/nova.html
This archive contains no game, firmware or translation files.

Extract the complete archive to a writable folder on a Linux filesystem.
Use Desktop Mode on Steam Deck for the first launch. Open a terminal in
this folder and run ./re-nova.x86_64. You need Vulkan. The compiler and
Python are included.

Select your own game dump and update 1.05. Encrypted dumps need their
licences. Choose Japanese, local English files or a download from
Arks-Layer. For offline setup, put PSVUPDAT.PUP and PSP2UPDAT.PUP in
offline/ beside the executable and use Japanese or local files.

Keep the device plugged in while setup compiles the game. Use
./re-nova.x86_64 --install to revisit setup. To play from Gaming Mode,
add re-nova.x86_64 to Steam as a non-Steam game and leave Proton off.
Circle confirms and Cross cancels by default. Start skips the opening.

Close the game and back up your installation before updating. Keep
the complete folder together, including setup/ and your local saves.
https://github.com/vita-recomps/Re-NOVA/blob/main/docs/INSTALLING.md
