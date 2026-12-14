SET NAMES utf8mb4;

CREATE TABLE IF NOT EXISTS kategorie (
  id INT UNSIGNED NOT NULL AUTO_INCREMENT,
  klic VARCHAR(50) NOT NULL,
  nazev VARCHAR(100) NOT NULL,
  mdcr_okruh VARCHAR(120) DEFAULT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_kategorie_klic (klic)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS otazky (
  id INT UNSIGNED NOT NULL,
  mdcr_code CHAR(8) DEFAULT NULL,
  kategorie_id INT UNSIGNED NOT NULL,
  typ ENUM('text', 'image') NOT NULL DEFAULT 'image',
  body TINYINT UNSIGNED NOT NULL DEFAULT 1,
  otazka TEXT NOT NULL,
  media_label VARCHAR(255) NOT NULL,
  obrazek VARCHAR(255) DEFAULT NULL,
  obrazek_alt VARCHAR(500) DEFAULT NULL,
  napoveda TEXT,
  PRIMARY KEY (id),
  UNIQUE KEY uq_otazky_mdcr_code (mdcr_code),
  KEY idx_otazky_kategorie (kategorie_id),
  CONSTRAINT fk_otazky_kategorie FOREIGN KEY (kategorie_id) REFERENCES kategorie (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS odpovedi (
  id INT UNSIGNED NOT NULL AUTO_INCREMENT,
  otazka_id INT UNSIGNED NOT NULL,
  klic CHAR(1) NOT NULL,
  poradi TINYINT UNSIGNED NOT NULL DEFAULT 1,
  text VARCHAR(255) NOT NULL,
  je_spravna TINYINT(1) NOT NULL DEFAULT 0,
  PRIMARY KEY (id),
  UNIQUE KEY uq_odpovedi_otazka_klic (otazka_id, klic),
  CONSTRAINT fk_odpovedi_otazka FOREIGN KEY (otazka_id) REFERENCES otazky (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Kategorie (odpovídá poli `category` v questionsData.js + mapování na okruhy MDČR)
INSERT INTO kategorie (id, klic, nazev, mdcr_okruh) VALUES
  (1, 'krizovatky', 'Křižovatky', 'Dopravní situace'),
  (2, 'znacky', 'Dopravní značky', 'Dopravní značky'),
  (3, 'rychlost_prednost', 'Rychlost a přednost v jízdě', 'Pravidla provozu na pozemních komunikacích'),
  (4, 'bezpecna_jizda', 'Zásady bezpečné jízdy', 'Zásady bezpečné jízdy'),
  (5, 'technika_doklady', 'Technika vozidla a doklady', 'Předpisy o podmínkách provozu vozidel');

-- Otázky (všechny mají přiřazenou cestu k obrázku v /images/theory/)
INSERT INTO otazky (id, mdcr_code, kategorie_id, typ, body, otazka, media_label, obrazek, obrazek_alt, napoveda) VALUES
  (1, NULL, 1, 'image', 3, 'Které vozidlo projede touto neřízenou křižovatkou bez dopravních značek jako první?', 'Křižovatka rovnocenných silnic – červené auto přijíždí zprava', '/images/theory/krizovatka-prednost-zprava.jpg', 'Křižovatka dvou rovnocenných silnic bez značek a semaforů: zprava přijíždí červený osobní automobil, zleva jiné vozidlo.', 'Na křižovatce nerozlišené dopravními značkami platí přednost zprava.'),
  (2, NULL, 3, 'image', 1, 'Jaká je nejvyšší dovolená rychlost osobního automobilu v obci, není-li značkou stanoveno jinak?', 'Dopravní značka IS 12a – Obec', '/images/theory/znacka-obec-is12a.jpg', 'Dopravní značka IS 12a označující začátek obce s nápisem a siluetou zástavby.', 'Základní rychlostní limit v obci je stejný pro osobní auta i motocykly.'),
  (3, NULL, 2, 'image', 2, 'Co znamená svislá dopravní značka „Dej přednost v jízdě!“?', 'Značka P 4 – Bílý trojúhelník s červeným okrajem postavený na vrchol', '/images/theory/znacka-dej-prednost-p4.jpg', 'Dopravní značka P 4 ve tvaru bílého trojúhelníku s červeným okrajem postaveného vrcholem dolů.', 'Na rozdíl od značky STOP nemusíš vždy zastavit, pokud nikoho neomezíš ani neohrozíš.'),
  (4, NULL, 3, 'image', 3, 'Odbočuješ vpravo na křižovatce a po přechodu pro chodce, na který odbočuješ, právě přechází chodec. Jak se zachováš?', 'Odbočení vpravo přes přechod pro chodce', '/images/theory/odboceni-vpravo-prechod.jpg', 'Křižovatka se zobrazeným vozidlem odbočujícím vpravo přes vyznačený přechod pro chodce, po němž jde chodec.', 'Při odbočování musí řidič dát přednost chodci přecházejícímu pozemní komunikaci, na niž odbočuje.'),
  (5, NULL, 4, 'image', 2, 'Jaký bezpečný odstup od vozidla jedoucího vpředu bys měl za normálních podmínek dodržovat podle pravidla dvou vteřin?', 'Bezpečná vzdálenost mezi vozidly', '/images/theory/bezpecny-odstup-dve-vteriny.jpg', 'Dvě vozidla jedoucí za sebou po silnici s vyznačeným časovým/vzdálenostním rozestupem.', 'Mezi průjezdem pevného bodu u krajnice vozidlem vpředu a tvým vozidlem by měly uplynout alespoň 2 vteřiny, za mokra či snížené viditelnosti i více.'),
  (6, NULL, 5, 'image', 1, 'Co z uvedeného NEPATŘÍ mezi povinnou výbavu osobního automobilu v ČR?', 'Povinná výbava vozidla', '/images/theory/povinna-vybava-vozidla.jpg', 'Přehled položek souvisejících s výbavou vozidla včetně lékárničky, výstražného trojúhelníku, reflexní vesty a sněhových řetězů.', 'Povinnou výbavou osobního auta je lékárnička, výstražný trojúhelník a reflexní vesta pro řidiče. Sada sněhových řetězů mezi ni nepatří.'),
  (7, NULL, 2, 'image', 2, 'Co znamená dopravní značka „Konec všech zákazů“?', 'Značka B 32 – Konec všech zákazů', '/images/theory/znacka-konec-vsech-zakazu-b32.jpg', 'Kulatá dopravní značka B 32 s šedým podkladem a šikmými pruhy označující konec všech zákazů.', 'Značka ruší platnost všech předchozích zákazových značek platných pro daný úsek najednou, nejen té poslední.'),
  (8, NULL, 1, 'image', 3, 'Kdo má přednost při vjíždění na kruhový objezd, který není opatřen dopravními značkami upravujícími přednost?', 'Kruhový objezd bez značek upravujících přednost', '/images/theory/kruhovy-objezd-bez-znacek.jpg', 'Kruhový objezd bez značek upravujících přednost s vozidly na okruhu i vjíždějícími vozidly.', 'Pokud není přednost na kruhovém objezdu upravena značkami, platí přednost zprava – vozidla vjíždějící na objezd dávají přednost těm, která už po objezdu jedou a přijíždí zprava.'),
  (9, NULL, 4, 'image', 3, 'Jaká je nejvyšší povolená hladina alkoholu v krvi při řízení motorového vozidla v ČR?', 'Nulová tolerance alkoholu za volantem', '/images/theory/alkohol-za-volantem-0-0.jpg', 'Grafika upozorňující na zákaz řízení pod vlivem alkoholu se symbolem volantu a hodnotou 0,0 promile.', 'V ČR platí pro řidiče motorových vozidel nulová tolerance alkoholu – jakékoliv zjištěné množství je porušením zákona.'),
  (10, NULL, 1, 'image', 3, 'Na obrázku je křižovatka se značkou „Dej přednost v jízdě!“ na tvé straně. Které vozidlo projede křižovatkou jako první?', 'Křižovatka – řidič se značkou „Dej přednost v jízdě“, zprava přijíždí vozidlo po hlavní silnici', '/images/theory/krizovatka-dej-prednost.jpg', 'Pohled řidiče na křižovatku: před vozidlem stojí značka P4 „Dej přednost v jízdě“, zleva doprava vede hlavní silnice beze značek, po níž zprava přijíždí osobní automobil.', 'Značka „Dej přednost v jízdě“ ti ukládá dát přednost všem vozidlům jedoucím po hlavní pozemní komunikaci bez ohledu na to, z které strany přijíždí.'),
  (11, NULL, 2, 'image', 1, 'Jak se nazývá dopravní značka zobrazená na obrázku a co řidiči přikazuje?', 'Svislá dopravní značka – modrý kruh s bílou šipkou doprava', '/images/theory/znacka-prikazany-smer-vpravo.jpg', 'Modrá kruhová dopravní značka C2c s bílou šipkou směřující šikmo doprava, umístěná před křižovatkou.', 'Modré kruhové značky se šipkou patří mezi příkazové značky a stanovují jediný povolený směr jízdy křižovatkou.'),
  (12, NULL, 1, 'image', 2, 'Na obrázku odbočuješ vlevo a v protisměru přijíždí tramvaj i osobní automobil jedoucí rovně. Jak se zachováš?', 'Odbočení vlevo přes protisměr s tramvají', '/images/theory/krizovatka-odboceni-vlevo-tramvaj.jpg', 'Křižovatka shora: vozidlo řidiče se šipkou odbočení vlevo, v protisměru jedoucí tramvaj v kolejišti uprostřed vozovky a osobní automobil jedoucí rovně.', 'Při odbočování vlevo dáváš přednost všem protijedoucím vozidlům i tramvaji bez ohledu na to, ze kterého jízdního pruhu přijíždí.'),
  (13, NULL, 2, 'image', 2, 'Jakou informaci dává dodatková tabulka umístěná pod značkou na obrázku?', 'Značka „Zákaz stání“ s dodatkovou tabulkou s časovým omezením', '/images/theory/znacka-zakaz-stani-dodatkova-tabulka.jpg', 'Kulatá modrá značka se dvěma červenými diagonálními pruhy (zákaz stání) a pod ní obdélníková dodatková tabulka s textem omezujícím platnost na všední dny 8–17 hodin.', 'Dodatková tabulka upřesňuje nebo omezuje platnost značky nad ní – zde zákaz stání platí pouze v uvedeném čase, mimo něj je stání dovoleno.'),
  (14, NULL, 3, 'image', 2, 'Na dálničním portálu nad tebou svítí proměnná značka z obrázku. Jak se zachováš?', 'Proměnné dopravní značení nad dálnicí – rychlost omezena na 80 km/h', '/images/theory/dalnice-promenna-znacka-80.jpg', 'Portál nad dálnicí se třemi pruhy, nad středním pruhem svítí elektronická značka s číslem 80 v červeném kruhu, nad krajními pruhy svítí zelené šipky.', 'Proměnné dopravní značky mají stejnou závaznost jako ty pevné – zobrazený limit je aktuálně platnou nejvyšší dovolenou rychlostí.'),
  (15, NULL, 4, 'image', 2, 'Tvé vozidlo má poruchu mimo obec a stojíš na krajnici. V jaké vzdálenosti před vozidlem musíš umístit výstražný trojúhelník podle obrázku?', 'Odstavené vozidlo mimo obec s výstražným trojúhelníkem na krajnici', '/images/theory/vystrazny-trojuhelnik-mimo-obec.jpg', 'Pohled na silnici mimo obec: osobní automobil s rozsvícenými výstražnými světly stojí na krajnici, za ním je na vozovce vyznačena vzdálenost 100 metrů ke stojícímu výstražnému trojúhelníku.', 'Mimo obec se výstražný trojúhelník umisťuje nejméně 100 metrů před vozidlem, v obci stačí nejméně 50 metrů.');

-- Odpovědi (otazka_id, klic odpovídá `answers[].id` v questionsData.js; je_spravna=1 == correctAnswerId)
INSERT INTO odpovedi (otazka_id, klic, poradi, text, je_spravna) VALUES
  (1, 'a', 1, 'Vozidlo přijíždějící zprava', 1),
  (1, 'b', 2, 'Vozidlo jedoucí rovně bez ohledu na směr', 0),
  (1, 'c', 3, 'Vozidlo přijíždějící zleva', 0),
  (2, 'a', 1, '40 km/h', 0),
  (2, 'b', 2, '50 km/h', 1),
  (2, 'c', 3, '60 km/h', 0),
  (3, 'a', 1, 'Povinnost vždy zastavit vozidlo na hranici křižovatky', 0),
  (3, 'b', 2, 'Zákaz vjezdu všech motorových vozidel', 0),
  (3, 'c', 3, 'Povinnost dát přednost v jízdě vozidlům jedoucím po hlavní pozemní komunikaci', 1),
  (4, 'a', 1, 'Dám přednost chodci a počkám, až přejde', 1),
  (4, 'b', 2, 'Pokračuji v odbočení, pokud jsem dal znamení o změně směru jízdy', 0),
  (4, 'c', 3, 'Mám přednost, protože chodec teprve vstupuje do vozovky', 0),
  (5, 'a', 1, 'Takovou, aby mezi průjezdem obou vozidel pevným bodem uplynuly alespoň 2 vteřiny', 1),
  (5, 'b', 2, 'Stačí dodržet odstup 1 metr na každých 10 km/h rychlosti', 0),
  (5, 'c', 3, 'Odstup není potřeba dodržovat, pokud má vozidlo ABS', 0),
  (6, 'a', 1, 'Sada zimních sněhových řetězů', 1),
  (6, 'b', 2, 'Lékárnička', 0),
  (6, 'c', 3, 'Výstražný trojúhelník', 0),
  (7, 'a', 1, 'Ruší platnost všech dosud platných zákazových značek v daném úseku', 1),
  (7, 'b', 2, 'Ruší pouze poslední předcházející zákazovou značku', 0),
  (7, 'c', 3, 'Znamená konec obce a s ním i konec místní úpravy provozu', 0),
  (8, 'a', 1, 'Vozidla, která se na objezdu již pohybují', 1),
  (8, 'b', 2, 'Vozidla vjíždějící na objezd zleva', 0),
  (8, 'c', 3, 'Vozidlo, které je na křižovatce první bez ohledu na směr', 0),
  (9, 'a', 1, '0,0 ‰', 1),
  (9, 'b', 2, '0,3 ‰', 0),
  (9, 'c', 3, '0,5 ‰', 0),
  (10, 'a', 1, 'Vozidlo jedoucí po hlavní silnici', 1),
  (10, 'b', 2, 'Moje vozidlo, pokud už stojím na křižovatce', 0),
  (10, 'c', 3, 'Vozidlo, které je blíže ke středu křižovatky', 0),
  (11, 'a', 1, 'Přikázaný směr jízdy – jen šikmo vpravo', 1),
  (11, 'b', 2, 'Přednost zprava', 0),
  (11, 'c', 3, 'Doporučený, nikoli povinný směr jízdy', 0),
  (12, 'a', 1, 'Počkám, až projede tramvaj i protijedoucí automobil', 1),
  (12, 'b', 2, 'Projedu první, protože tramvaj musí dávat přednost zprava', 0),
  (12, 'c', 3, 'Dám přednost jen tramvaji, automobil může počkat', 0),
  (13, 'a', 1, 'Zákaz stání platí jen v uvedeném čase, jinak je stání dovoleno', 1),
  (13, 'b', 2, 'Zákaz stání platí nepřetržitě, tabulka jen informuje o kontrolách', 0),
  (13, 'c', 3, 'Tabulka ruší platnost značky nad ní', 0),
  (14, 'a', 1, 'Přizpůsobím rychlost na nejvýše 80 km/h', 1),
  (14, 'b', 2, 'Značku mohu ignorovat, nejde o stálé dopravní značení', 0),
  (14, 'c', 3, 'Limit platí jen pro nákladní vozidla', 0),
  (15, 'a', 1, 'Nejméně 100 metrů', 1),
  (15, 'b', 2, 'Nejméně 50 metrů', 0),
  (15, 'c', 3, 'Nejméně 20 metrů', 0);