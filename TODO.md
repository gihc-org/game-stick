# TODO

## Definition af førsteversion

Førsteversion er færdig når et gyldigt PSX PBP-spil kan:

- importeres til en kopi af kortet uden tab af eksisterende data,
- vises korrekt i CubeGM efter genstart,
- startes på sticken,
- importeres til det rigtige kort med samme resultat,
- efterlade kortet synkroniseret og sikkert at tage ud,
- fungere fra samme PyInstaller-pakke på Debian 13 og nyeste Ubuntu.

## 0. Projektgrundlag

- [x] Vælg Python + PySide6/Qt6.
- [x] Vælg PyInstaller `--onedir` som primær pakkeform.
- [x] Afgræns førsteversion til PBP-import.
- [x] Dokumentér CubeGM-kortets observerede struktur.
- [x] Dokumentér sikkerheds- og rollbackkrav.
- [x] Opret Python-projekt med `pyproject.toml` og fastlåste versioner.
- [x] Tilføj `pytest`, lint og simpel CI/check-kommando.
- [x] Dokumentér første opstart og test på en ny maskine.

## 1. Read-only kortanalyse

- [x] Implementér kortfund via mountinformation og manuelt mappevalg.
- [x] Validér `roms/psx/gamelist.xml` og `cubegm/fileinfo`.
- [x] Vis filsystem, mountpoint, ledig plads og `ro`/`rw`.
- [x] Læs de aktive PSX-poster uden at ændre kortet.
- [x] Læs højeste globale `gameid` på tværs af alle `gamelist.xml`-filer.
- [ ] Kortlæg `fileinfo`-formatet med mindst to forskellige korttilstande.
- [x] Tilføj tydelig fejlvisning ved read-only, fuldt eller ukendt kort.

## 2. Fil- og formatparsing

- [x] Implementér PBP-signaturkontrol.
- [x] Implementér sikker læsning af PBP-header.
- [x] Implementér valgfri udtrækning af `PARAM.SFO`-titel.
- [x] Implementér valgfri udtrækning af `ICON0.PNG`/`PIC1.PNG`.
- [x] Implementér validering af valgt JPG/PNG-logo.
- [x] Implementér case-insensitive filnavnekontrol.
- [x] Tilføj syntetiske test-fixtures uden ophavsretligt indhold.

## 3. XML og metadata

- [x] Læs `gamelist.xml` med kommentarer og encoding bevaret.
- [x] Brug en eksisterende PBP-post som skabelon for nye poster.
- [x] Beregn nyt globalt `gameid` uden dubletter.
- [x] Generér XML-ændringen i hukommelsen først.
- [ ] Validér XML efter en midlertidig skrivning.
- [ ] Lav tidsstemplet backup uden at overskrive eksisterende backups.
- [ ] Implementér kontrolleret opdatering af `fileinfo`.
- [ ] Undlad at ændre `root.dat` indtil formatet er dokumenteret.

## 4. Dry-run

- [ ] Vis alle planlagte filkopieringer.
- [ ] Vis foreslået `gameid` og metadataændringer.
- [ ] Vis advarsler for plads, filnavne og eksisterende poster.
- [ ] Implementér import mod en midlertidig kopi af kortets struktur.
- [ ] Sammenlign resultatet med den oprindelige `gamelist.xml` og `fileinfo`.

## 5. Transaktionel PBP-import

- [ ] Kopiér til midlertidige `.part`-filer på samme filsystem.
- [ ] Understøt annullering og oprydning under kopiering.
- [ ] Synkronisér og omdøb først efter fuldført kopiering.
- [ ] Skriv XML og `fileinfo` via midlertidig fil og replace.
- [ ] Implementér rollback ved fejl i kopiering eller metadata.
- [ ] Verificér filer og metadata før succes vises.
- [ ] Synkronisér filsystemet før afslutning.
- [ ] Implementér sikker unmount via UDisks/`udisksctl`.

## 6. Qt-GUI

- [ ] Byg hovedskærm med kortstatus og eksisterende PSX-spil.
- [ ] Byg valg af én eller flere PBP-filer.
- [ ] Byg importdialog med titel, logo og destination.
- [ ] Byg preflight-/dry-run-visning.
- [ ] Byg fremdrift og fejlvisning.
- [ ] Flyt filoperationer væk fra Qt-hovedtråden.
- [ ] Test tastaturnavigation og tilgængelighed.

## 7. Pakning og kompatibilitet

- [ ] Opret PyInstaller `--onedir` build på Debian 13.
- [ ] Inkludér Qt-platformplugins og nødvendige oversættelser.
- [ ] Test på Debian 13 med X11.
- [ ] Test på Debian 13 med Wayland.
- [ ] Test på nyeste Ubuntu med X11.
- [ ] Test på nyeste Ubuntu med Wayland.
- [ ] Test læsning, skrivning og UDisks-unmount på begge platforme.
- [ ] Beslut senere om AppImage skal tilbydes som ekstra pakke.

## 8. Første rigtige import

- [ ] Kontrollér at SD-kortet er monteret read-write.
- [ ] Frigør tilstrækkelig plads eller vælg et lille testspil.
- [ ] Lav en ekstern kopi af `roms/psx/` og `cubegm/fileinfo`.
- [ ] Kør dry-run mod det rigtige kort.
- [ ] Gennemfør import af ét testspil.
- [ ] Genstart sticken og bekræft visning og spilstart.
- [ ] Bekræft at alle gamle spil stadig vises.
- [ ] Bekræft sikker udtagning.

## 9. Efter førsteversion

- [ ] Afklar om CubeGM accepterer og bevarer redigerede metadata.
- [ ] Test og fastlæg understøttede billedstørrelser/formater.
- [ ] Undersøg om `root.dat` skal regenereres.
- [ ] Vurder cue/bin-konvertering som separat funktion.
- [ ] Vurder import til andre konsolsystemer.
- [ ] Vurder spilredigering og sletning med sikker backup.

## Handover-prompt til næste session

Kopiér prompten nedenfor til næste session.

```text
Du fortsætter udviklingen af GameStick ROM Manager i
/home/kristiannj/projects/game-stick.

Læs først AGENTS.md, README.md, PLAN.md, DEVELOPMENT.md og TODO.md. Undersøg
derefter git status, aktuel branch og git log. Commit-SHA'er kan være ændret af
rebases, og dokumentation kan være uncommitted. Bevar eksisterende arbejde, og
antag ikke at en bestemt SHA stadig er HEAD.

AKTUEL TILSTAND

- Projektet bruger Python 3.13, PySide6 Essentials/Qt6 og uv.
- Alle runtime- og udviklingsafhængigheder er låst i uv.lock.
- `./scripts/check.sh` kører låskontrol, Ruff, formateringskontrol, mypy og
  pytest. Ved overdragelsen bestod alle 81 tests.
- Kortanalysen er read-only og viser mountpoint, filsystem, ro/rw, skrivbarhed,
  ledig plads, aktive PSX-spil og højeste globale `gameid`.
- `pbp.py` validerer PBP-header, læser en afgrænset `PARAM.SFO`-titel og kan
  hente `ICON0`/`PIC1` som begrænsede bytes. `DATA.PSAR` kan ikke læses gennem
  metadata-API'en.
- `images.py` validerer lokal PNG/JPEG-artwork. `fat32.py` normaliserer Unicode
  og finder navne, som kun adskiller sig i store/små bogstaver.
- `gamelist.py` kan læse og serialisere XML med den oprindelige declaration,
  encoding, kommentarer og ukendte CubeGM-felter bevaret.
- `gamelist.py` kan finde en aktiv PBP-post og oprette en uafhængig deep copy med
  nyt `gameid` og ny `.pbp`-sti uden at mutere skabelonen.
- Den manuelt indsatte testpost med `gameid 19984` og UUID-navnet
  `84efa24e-9387-4092-9876-bfde8339b2f8` er udelukket fra skabelonvalg.
- `gameid.py` finder højeste aktive ID i alle gamelists og kræver, at det
  matcher `fileinfo`. Ulæselige gamelists eller dubletter blokerer beregningen.
- `mutation.py` kombinerer skabelon, beregnet ID og eksplicitte metadatafelter i
  en in-memory `GameListMutationPlan` med serialiserede XML-bytes og
  `FieldChange`-oversigt.
- Eksisterende identitetsfelter som lokale titler, `name` og `image` skal
  eksplicit ændres eller fjernes med `None`; gamle skabelonværdier må ikke følge
  med til den nye post.
- `uv run gamestick-manager scan` finder monterede kort, og
  `uv run gamestick-manager scan /sti/til/kort` analyserer en valgt sti.
- Der findes endnu ingen GUI, importskrivning eller PyInstaller-pakke.
- Det undersøgte SD-kort er CubeGM med 23 gamelist.xml-filer, 15 aktive PSX-spil
  og højeste gameid 20457. Kortet var read-only og havde cirka 341 MiB ledigt.
- XML og `fileinfo` havde begge højeste ID 20457, så den aktuelle beregning
  foreslår 20458.
- Kortets GBA-gamelist har en eksisterende advarsel: ét aktivt spil mangler
  gameid. Det skal rapporteres, men ikke rettes som en del af denne opgave.
- Kortlægningen af fileinfo med to forskellige korttilstande er stadig åben,
  fordi der kun er undersøgt ét kort. Gæt ikke på formatet.

NÆSTE OPGAVE

Fortsæt med afsnit 3, "XML og metadata", i TODO.md, og løs det næste åbne punkt:
"Validér XML efter en midlertidig skrivning."

Implementér en funktion, som tager en `GameListMutationPlan` og skriver
`plan.serialized_xml` til en eksplicit, sikker lokal testfil. Filen skal oprettes
med eksklusiv oprettelse og begrænsede rettigheder, hvorefter den læses igen med
`load_gamelist_document()` og valideres. Brug en midlertidig mappe eller
`tmp_path` i tests. SD-kortets `gamelist.xml` må aldrig være destinationssti.

FORSLAG TIL ACCEPTKRITERIER

- Den serialiserede XML kan skrives og læses igen fra en lokal midlertidig sti.
- Genlæsningen indeholder den nye post og alle ændringer fra planens
  `FieldChange`-oversigt.
- Ukendte felter, attributter, kommentarer, declaration og encoding bevares.
- Den oprindelige XML-fil er byte-identisk før og efter hele operationen.
- Den midlertidige fil fjernes efter både succes og kontrolleret fejl.
- Manglende adgang, eksisterende destinationsfil, ugyldig XML eller uventede
  værdier giver en kontrolleret fejl.
- Hele `./scripts/check.sh` består.
- Det rigtige SD-kort må kun læses. Ingen import, metadataændring, sync eller
  unmount skal gennemføres i denne opgave.

SIKKERHED OG ARBEJDSMÅDE

- Programmet må aldrig kræve sudo.
- Brug `apply_patch` til redigeringer og hold ændringerne afgrænset til XML-
  validering.
- Start ikke GUI- eller importarbejdet, før TODO-afsnit 3 er færdigt og testet.
- Hvis uv-cachen ikke kan skrives i sandboxen, brug eksempelvis
  UV_CACHE_DIR=/tmp/gamestick-uv-cache.
- Opdatér relevante afkrydsninger i TODO.md og dokumentationen, når funktionalitet
  faktisk er implementeret.
- Følg AGENTS.md: når opgaven er gennemført og testet, skal den committes straks
  uden at vente på separat godkendelse. Hold eventuelt andet arbejde ude af
  commit'en.
- Hver commit skal som sidste linje indeholde præcis:
Assisted-by: Codex (deepseek-flash)

Når opgaven er gennemført og committet, opsummer følgende: nye filer,
XML-valideringens sikkerhedsgrænser, testresultat, eventuelle åbne metadatafelter,
commit-hash og den naturlige næste TODO-opgave.
```
