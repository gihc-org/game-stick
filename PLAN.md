# Teknisk plan

## 1. Formål

GameStick ROM Manager skal gøre det sikkert at tilføje PlayStation PBP-spil til
en CubeGM-baseret GameStick. Den første version skal være et lille,
transaktionelt importværktøj, ikke en generel ROM-manager.

## 2. Afgrænsning

Første version understøtter:

- ét eller flere PBP-spil ad gangen,
- destinationen `roms/psx/`,
- valgfrit spillogo under `roms/psx/images/`,
- dry-run før skrivning,
- automatisk fundet eller manuelt valgt SD-kort,
- Debian 13 og nyeste Ubuntu på x86_64.

Første version understøtter ikke:

- cue/bin-konvertering,
- ISO/IMG/CHD-import,
- andre konsolmapper end `psx`,
- download af metadata eller coverbilleder,
- sletning af eksisterende spil.

## 3. Tekniske beslutninger

### GUI og sprog

Python 3.13 og PySide6/Qt6 vælges, fordi appen primært består af filvalg,
tabeller, statusvisning og fremdrift. Python giver en kortere vej til en
pålidelig førsteversion, mens PySide6 giver et modent Qt-GUI.

Python- og PySide6-versioner skal fastlåses. Applikationen må ikke afhænge af
distributionens Qt-pakker.

### XML

`lxml` bruges med:

- UTF-8 og eksisterende XML-declaration bevaret,
- XML-kommentarer bevaret,
- eksterne entiteter og netværksadgang deaktiveret,
- validering før og efter skrivning.

CubeGM-felter, som appen ikke kender betydningen af, skal kopieres eller
bevares uændret.

### Distribution

PyInstaller `--onedir` er primær pakkeform:

- den kører uden sandbox som en almindelig brugerproces,
- den har normal adgang til monterede medier under `/media`,
- den har færre opstartsproblemer end Qt-pakket med `--onefile`,
- Python, PySide6 og Qt-plugins følger med pakken.

Pakken bygges på Debian 13, som er ældste målplatform. Den skal smoke-testes på
både Debian 13 og nyeste Ubuntu med X11 og Wayland.

AppImage kan senere bygges fra samme `--onedir`-output. En AppImage har også
direkte adgang til SD-kortet, men kan kræve FUSE 2 eller
`--appimage-extract-and-run`. Det er en opstartsafhængighed, ikke en sandbox.

Flatpak fravælges til førsteversion.

## 4. CubeGM-kortets struktur

Den undersøgte stick bruger ikke standard EmulationStation. Derfor må
implementeringen tage udgangspunkt i den konkrete CubeGM-struktur.

### `roms/psx/gamelist.xml`

Et aktivt PSX-spil indeholder typisk:

- `gameid`
- `path`
- `image`
- `video_id`
- `class_type`
- `game_type`
- `timer`
- `zh_CN`, `en_US`, `zh_TW` og `ko_KR`
- `name`

Der findes både aktive og kommenterede spillposter. Antallet af aktive spil må
kun beregnes med en XML-parser, ikke med tekstdælling.

### `cubegm/fileinfo`

Filen er en kompakt, kommasepareret tekstfil uden afsluttende newline.
Observationer:

- første værdi er `20457`, som også er højeste fundne `gameid`,
- efterfølgende værdier ser ud til at være antal spil pr. frontendkategori,
- PSX-antallet er `15` og matcher de 15 aktive XML-poster.

Formatet skal bekræftes yderligere, før appen automatisk skriver til filen.
Førsteversionen skal som minimum:

- læse hele filen,
- bevare rækkefølge og manglende newline,
- kontrollere formatet før skrivning,
- stoppe importen hvis PSX-kategorien ikke entydigt kan identificeres.

### `roms/root.dat`

`root.dat` er en ZIP-container med interne `fileinfo.xxx`-filer. Det er endnu
uklart, om frontenden bruger den som en read-only database eller cache.
Appen må ikke ændre `root.dat` i førsteversion.

### `cubegm/fileinfo` og nye ID'er

Nye spil skal tildeles et globalt `gameid`, som ikke findes i nogen
`gamelist.xml` på kortet. Fremgangsmåden er:

1. scan alle aktive `<game>`-elementer,
2. find højeste numeriske `gameid`,
3. sammenlign med `fileinfo`,
4. foreslå `højeste + 1`,
5. kontrollér unikhed igen umiddelbart før skrivning.

Hvis `fileinfo` og XML ikke stemmer overens, skal importen stoppe med en
forståelig forklaring frem for at gætte.

## 5. PBP-håndtering

### Filkontrol

En fil accepteres kun som PBP, hvis:

- filendelsen er `.pbp` uden hensyn til store/små bogstaver,
- filen har CubeGM/PlayStation PBP-signaturen `00 50 42 50`,
- headeren kan læses,
- filstørrelsen er mindre end FAT32-grænsen på 4 GB.

En ukendt `.pbp`-fil skal give en tydelig fejl. Appen må ikke kun kontrollere
filendelsen.

### Titel og billede

PBP kan indeholde `PARAM.SFO`, `ICON0.PNG` og `PIC1.PNG`. Appen bør forsøge at
læse titel og artwork, men resultatet skal vises som et forslag. Brugeren skal
kunne rette titel og vælge et andet logo.

Eksisterende logoer på kortet er ikke ensartede:

- PNG i 640×480 og 800×600,
- mindst én JPEG-fil,
- filnavne og XML-stier kan indeholde mellemrum og Unicode.

Appen må derfor ikke antage PNG eller én bestemt opløsning, før frontendens
faktiske krav er testet. Bevar proportioner ved eventuel skalering og gem
billedstien eksplicit i XML.

## 6. Kortfund og preflight

Kortet findes via Linux-mountinformation, for eksempel
`/proc/self/mountinfo` eller `findmnt --json`. Et kandidatkort skal mindst have:

```text
<mount>/roms/psx/gamelist.xml
<mount>/cubegm/fileinfo
```

Brugeren skal altid kunne vælge mappen manuelt, hvis automatisk fund ikke
lykkes.

Preflight skal kontrollere:

- at kortet ikke er monteret read-only,
- at `roms/psx`, `roms/psx/images` og `cubegm` er skrivbare,
- at XML og `fileinfo` er læsbare og valide,
- at destinationens filnavne ikke kolliderer, også case-insensitivt,
- at spillet ikke allerede findes via `path`,
- at der er plads til kildefil, logo, midlertidige filer og metadata,
- at nye ID/kategorital kan beregnes entydigt.

Der bør afsættes en sikkerhedsmargin på mindst 64 MiB ud over de kendte
filstørrelser.

## 7. Importtransaktion

Importen skal følge denne rækkefølge:

1. Læs og validér al metadata.
2. Beregn destination, nyt ID og alle XML-ændringer i hukommelsen.
3. Kopiér PBP og eventuelt logo til midlertidige `.part`-filer på samme
   filsystem.
4. Synkronisér de midlertidige filer og omdøb dem til deres endelige navne.
5. Lav tidsstemplede backups af `gamelist.xml` og `fileinfo`.
6. Skriv opdateret `gamelist.xml` via midlertidig fil og replace.
7. Skriv opdateret `fileinfo` på samme måde.
8. Parse eller validér metadata igen.
9. Synkronisér filer og filsystem.
10. Vis først derefter at importen er gennemført.

Da FAT32 ikke understøtter en sand transaktion på tværs af flere filer, skal
`importer.py` have en eksplicit rollback-plan. Ved fejl:

- gendan metadata fra de netop oprettede backups,
- fjern filer, som appen selv har oprettet i denne import,
- bevar en fejllog, hvis rollback ikke kan gennemføres fuldstændigt.

Importen skal kunne afbrydes under kopiering uden at efterlade et aktivt
metadatapunkt.

## 8. GUI-flow

Første skærm skal vise:

- fundet kort og dets mountpoint,
- filsystem, ledig plads og `ro`/`rw`,
- eksisterende PSX-spil i en tabel,
- knap eller drag-and-drop for PBP-import.

Importdialogen skal vise:

- kildefil og filstørrelse,
- foreslået titel,
- logo og mulighed for at vælge et andet,
- destinationens filnavne,
- nyt `gameid`,
- planlagte metadataændringer,
- advarsler fra preflight.

Lange operationer skal køre uden at blokere Qt-hovedtråden. Fremdrift skal
vises for kopiering og synkronisering.

## 9. Sikker udtagning

Appen skal ikke køre `sudo`. Efter import skal den:

1. synkronisere relevante data,
2. tilbyde sikker unmount via UDisks/`udisksctl`,
3. kun vise "kan tages ud", når unmount er gennemført.

En eventuel autorisationsdialog håndteres af desktop-sessionen gennem polkit.

## 10. Teststrategi

### Automatiske tests

- PBP-header med gyldig og ugyldig signatur.
- Læsning af PBP-titel/artwork fra små syntetiske fixtures.
- XML med kommentarer, Unicode, ukendte felter og malformed input.
- `fileinfo` med korrekt og ukendt format.
- Case-insensitive dubletkontrol.
- ID-beregning på tværs af flere `gamelist.xml`-filer.
- Manglende plads og read-only-kort.
- Afbrudt kopiering og rollback.
- Import til en midlertidig kopi af kortets mappestruktur.

Ingen ophavsretligt beskyttede spil må lægges i repositoryet.

### Manuelle tests

1. Dry-run mod den aktuelle SD-kortkopi.
2. Import af et lille PBP-spil til en kopi.
3. Sammenlign alle aktive XML-poster og `fileinfo` før/efter.
4. Først derefter import til det rigtige kort.
5. Genstart sticken og bekræft at spillet vises og starter.
6. Kontrollér sikker udtagning.

## 11. Kompatibilitet

Acceptkriterier:

- buildet starter på Debian 13 med X11 og Wayland,
- samme build starter på nyeste Ubuntu med X11 og Wayland,
- appen kan læse et SD-kort på `/media/<bruger>/<label>`,
- appen har ingen Flatpak-sandbox eller krav om `sudo`,
- Qt-platformplugins og PySide6-moduler er inkluderet i `--onedir`-pakken.

Den fremtidige "nyeste Ubuntu" kan ændre sig. Derfor skal der findes en lille
smoke-test, som kører på begge målplatforme før en release.

## 12. Åbne spørgsmål

Følgende skal afklares med kontrollerede tests, før de betragtes som endelige:

1. Hvilke CubeGM-felter er obligatoriske for at et importeret PBP-spil vises?
2. Betyder `name` noget særligt, eller er de lokaliserede felter nok?
3. Præcis hvordan mapper `fileinfo`-værdierne til frontendens kategorier?
4. Skriver CubeGM selv `gamelist.xml` tilbage og fjerner ukendte felter?
5. Hvilken billedstørrelse og hvilke formater accepterer frontenden?
6. Er `root.dat` statisk data, cache eller begge dele?
7. Skal importen kræve en genstart af sticken for at blive synlig?

Indtil disse er besvaret, skal appen arbejde konservativt og kun ændre
metadata, som er dokumenteret gennem den konkrete kortstruktur.
