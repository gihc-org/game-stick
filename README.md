# GameStick ROM Manager

En lille Linux-desktopapp til at importere PlayStation-spil i PBP-format til en
GameStick/CubeGM SD-kort.

Projektet har en read-only kortanalyse og et read-only PBP-parserlag. GUI,
SD-kortskrivning og import er endnu ikke implementeret.

## Første mål

Brugeren skal kunne:

1. vælge eller få fundet et monteret GameStick SD-kort,
2. kontrollere at kortet er skrivbart og har plads nok,
3. vælge en eller flere `.pbp`-filer,
4. kontrollere titel og eventuelt spillogo,
5. se hvad importen vil ændre, før der skrives noget,
6. importere spillet sikkert til `roms/psx/`,
7. opdatere frontendens metadata uden at ødelægge eksisterende spil,
8. få besked når alle data er synkroniseret og kortet kan tages ud.

## Ikke en del af første version

- Konvertering af cue/bin til PBP eller ISO.
- Import af andre konsolformater end PlayStation PBP.
- Download af spil eller coverbilleder fra internettet.
- Redigering af spil, der allerede ligger på kortet.
- Automatisk sletning eller "oprydning" på SD-kortet.
- Cloud-synkronisering eller samling på tværs af flere computere.

## Valgt teknologi

- Python 3.13 som udviklingsbaseline.
- PySide6/Qt6 til GUI.
- `lxml` til XML, med kommentarer og encoding bevaret.
- `pytest` til automatiske tests.
- PyInstaller `--onedir` som primær distributionsform.
- AppImage kan senere tilbydes som sekundær pakkeform.

Flatpak er fravalgt i første omgang. Appen skal have direkte adgang til et
flytbart medie, og den begrænsede sikkerhedsgevinst opvejer ikke kompleksiteten
med filsystemrettigheder, portals og UDisks.

## Udviklingsmiljø

Projektet bruger Python 3.13 og `uv`. Afhængighederne låses præcist i
`uv.lock`.

Se [DEVELOPMENT.md](DEVELOPMENT.md) for installation og første opstart på en ny
Debian/Ubuntu-maskine.

```bash
uv sync --locked
./scripts/check.sh
uv run gamestick-manager --version
uv run gamestick-manager scan
uv run gamestick-manager scan /media/<bruger>/<label>
```

`scripts/check.sh` kontrollerer låsen og kører Ruff, mypy og pytest. Den samme
kommando bruges af CI.

`scan` finder og inspicerer monterede CubeGM-kort uden at ændre dem. Kommandoen
viser mountpoint, filsystem, read-only-status, ledig plads, PSX-spil og højeste
globale `gameid`.

## Kodestruktur

Følgende er den planlagte målstruktur. Kataloger og moduler oprettes, efterhånden
som de får et ansvar:

```text
src/gamestick_manager/
  __main__.py
  app.py
  ui/
  core/
    card.py
    gameid.py
    pbp.py
    images.py
    fat32.py
    gamelist.py
    fileinfo.py
    mutation.py
    importer.py
tests/
packaging/
```

Ansvarsfordelingen skal være:

- `ui/`: Qt-widgets og brugerdialoger. Ingen direkte filmanipulation.
- `card.py`: find monteret kort, kontrollér skrivbarhed og ledig plads.
- `gameid.py`: foreslå et nyt globalt `gameid`, når XML og `fileinfo` stemmer.
- `pbp.py`: valider PBP-header og udtræk eventuel titel/artwork med afgrænsede
  læsninger.
- `images.py`: validér lokal PNG/JPEG-artwork uafhængigt af kortoperationer.
- `fat32.py`: sammenlign destinationsnavne sikkert på FAT32.
- `gamelist.py`: læs og opdater `gamelist.xml`.
- `fileinfo.py`: læs og opdater CubeGM `fileinfo`.
- `mutation.py`: kombinér skabelon, `gameid` og metadata til en in-memory
  dry-run-plan.
- `importer.py`: koordinér preflight, kopiering, metadata, synkronisering og
  rollback.

## PBP-metadata

PBP-parseren kontrollerer filendelse og signaturen `00 50 42 50`, læser kun
den 40-byte store header og accepterer kun monotone sektionsoffsets inden for
filens størrelse. `PARAM.SFO` er begrænset til 4 MiB, `ICON0`/`PIC1` til
16 MiB, og `DATA.PSAR` kan ikke læses gennem metadata-API'en. En gyldig
`TITLE` bruges som titelforslag; ellers bruges filnavnet med en advarsel.

Valgt artwork skal være PNG eller JPEG, matche filendelsen og kunne dekodes af
Qt. FAT32-navnekontrol normaliserer Unicode og opdager navne, som kun adskiller
sig i store/små bogstaver. Disse kontroller skriver ikke til SD-kortet.

`load_gamelist_document()` læser `gamelist.xml` med eksterne entiteter og
netværksadgang deaktiveret. Dokumenttræet bevarer kommentarer og ukendte felter.
Ved serialisering i hukommelsen gendannes den oprindelige XML-declaration,
declarationens encoding og eventuel UTF-8 BOM. Intet skrives til filen.

`append_game_from_template()` finder den første aktive `.pbp`-post og laver en
uafhængig deep copy med et nyt numerisk `gameid` og en ny `.pbp`-sti. Kun
eksplicit angivne, eksisterende felter ændres. Ukendte felter, attributter og
kommentarer bevares, og skabelonposten muteres ikke.

Den manuelt indsatte testpost `gameid 19984`
(`84efa24e-9387-4092-9876-bfde8339b2f8`) er som standard udelukket fra
skabelonvalg. `MANUAL_TEST_GAME_IDS` gør udelukkelsen synlig, og API’et accepterer
en alternativ eksklusionsliste.

`propose_next_game_id()` læser alle aktive gamelists og `cubegm/fileinfo`.
Forslaget er højeste fundne ID plus én, men kun hvis alle gamelistfiler kunne
læses, ingen dubletter findes, og højeste XML-ID matcher `fileinfo`. Enkelte
poster uden gyldigt `gameid` rapporteres som advarsler. Funktionen skriver intet
til kortet.

`plan_game_addition()` kombinerer PBP-skabelonen, det beregnede `gameid` og
brugerens metadatafelter i en ny XML-post i hukommelsen. Alle eksisterende
identitetsfelter som titler, `name` og `image` skal angives eksplicit; `None`
fjerner feltet fra klonen. Resultatet indeholder serialiserede XML-bytes,
feltændringer og advarsler, men `gamelist.xml` på kortet ændres ikke.

## Sikkerhedsprincipper

- Appen kører som den indloggede bruger og må aldrig kræve `sudo`.
- Import skal altid have en read-only analyse og en bekræftelsesdialog.
- Eksisterende metadata skal sikkerhedskopieres med tidsstempel.
- Filkopiering skal ske til en midlertidig fil og først derefter omdøbes.
- Antallet af spil og tildelte ID'er skal kontrolleres på tværs af alle
  `gamelist.xml`-filer.
- Ukendte CubeGM-felter og XML-kommentarer skal bevares.
- En fejl under import skal forsøge rollback og må ikke efterlade et aktivt
  metadataelement, der peger på en manglende fil.
- Appen må først melde "kortet kan tages ud", når relevante data er
  synkroniseret.

Se [PLAN.md](PLAN.md) for teknisk plan og [TODO.md](TODO.md) for den konkrete
implementeringsrækkefølge.

## Observeret SD-kort

Følgende blev undersøgt 13. december 2026:

- mountpoint: `/media/kristiannj/78DA-3AB5`
- filsystem: `vfat`
- størrelse: 15 GB
- ledig plads: cirka 341 MB
- aktuel mountstatus: read-only
- frontend: CubeGM
- PSX-spil: 15 aktive poster i `roms/psx/gamelist.xml`
- PSX-logoer: blanding af PNG og JPEG samt forskellige opløsninger

Dette er et øjebliksbillede. Appen skal altid kontrollere den aktuelle tilstand
og må ikke hardcode mountpoint, ledig plads eller read-only-status.

## Kildemateriale

De oprindelige samtaler er bevaret som reference:

- [gamestick-rom-manager-samtale.md](gamestick-rom-manager-samtale.md)
- [ps1-bin-cue-conversion-chat.md](ps1-bin-cue-conversion-chat.md)

Konklusionerne i `PLAN.md` bygger på observationer fra det konkrete SD-kort og
har forrang over generelle EmulationStation-antagelser i samtalerne.
