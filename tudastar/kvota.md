# Kvóták és korlátozások

A túlterhelés elkerülése érdekében minden csomagnak percenkénti kéréskorlátja van. Az alap csomag percenként legfeljebb 60 kérést, a pro csomag legfeljebb 600 kérést enged.

Ha a kérések száma meghaladja a korlát 80 százalékát, a rendszer lassít: a kéréseket kis késleltetéssel szolgálja ki. A korlát fölött a kéréseket elutasítja, és 429-es HTTP-válaszkódot küld.

A 429-es válasz esetén a kliensnek várnia kell, és később újra kell próbálkoznia. Javasolt az exponenciális várakozás: először 1, aztán 2, majd 4 másodperc.

Csomagot váltani a fiókbeállításokban lehet. Az alapról pro csomagra váltás azonnal érvényes, a visszaváltás a következő hónap első napján lép életbe.

A napi kérésszámnak nincs külön korlátja, de a szokatlanul nagy forgalmat a biztonsági csapat ellenőrizheti.
