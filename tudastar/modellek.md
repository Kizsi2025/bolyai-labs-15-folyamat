# Modellek

Két modellt kínálunk. A kisebb modell gyors és olcsó, egyszerű feladatokra ajánljuk: osztályozás, rövid összefoglalás, adatkinyerés. Átlagos válaszideje 370 ezredmásodperc.

A nagyobb modell pontosabb, összetett feladatokra való: hosszabb szövegek írása, következtetés, kódgenerálás. Átlagos válaszideje 900 ezredmásodperc körül van, és csúcsidőben ennél lassabb is lehet.

Mindkét modell legfeljebb 32 000 token hosszú bemenetet fogad. A hosszabb dokumentumokat darabolni kell.

A hőmérséklet paraméterrel szabályozható, mennyire változatos a válasz. Osztályozáshoz és adatkinyeréshez 0 és 0,3 közötti értéket javasolunk, ötleteléshez 0,7 és 1 közöttit.

JSON módban a modell érvényes JSON-objektummal válaszol. A választ ettől függetlenül érdemes a kliensben is ellenőrizni.
