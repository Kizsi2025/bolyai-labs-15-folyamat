# API-kulcsok kezelése

Az API-kulcs a fiókhoz tartozó titkos azonosító. Aki ismeri, a fiók nevében és költségére küldhet kéréseket, ezért úgy kell kezelni, mint egy jelszót.

A kulcsot soha ne írd a forráskódba, és ne töltsd fel verziókezelőbe. Tárold környezeti változóban vagy .env fájlban, és a .env fájlt vedd fel a .gitignore listára.

Ha egy kulcs kiszivárgott, azonnal tiltsd le a fiókbeállítások Kulcsok oldalán, és hozz létre újat. A git-előzményekből a véletlenül feltöltött kulcs nem tűnik el, ezért a csere minden esetben kötelező.

Egy fiókhoz legfeljebb 5 aktív kulcs tartozhat. Javasoljuk, hogy minden alkalmazás saját kulcsot kapjon, így egy kiszivárgott kulcs letiltása nem állítja le a többit.

A kulcsokat 90 naponként érdemes cserélni. A rendszer a lejárat előtt 7 nappal e-mailben figyelmeztet.
