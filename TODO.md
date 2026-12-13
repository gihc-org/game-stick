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

## 1. Read-only kortanalyse

- [x] Implementér kortfund via mountinformation og manuelt mappevalg.
- [x] Validér `roms/psx/gamelist.xml` og `cubegm/fileinfo`.
- [x] Vis filsystem, mountpoint, ledig plads og `ro`/`rw`.
- [x] Læs de aktive PSX-poster uden at ændre kortet.
- [x] Læs højeste globale `gameid` på tværs af alle `gamelist.xml`-filer.
- [ ] Kortlæg `fileinfo`-formatet med mindst to forskellige korttilstande.
- [x] Tilføj tydelig fejlvisning ved read-only, fuldt eller ukendt kort.

## 2. Fil- og formatparsing

- [ ] Implementér PBP-signaturkontrol.
- [ ] Implementér sikker læsning af PBP-header.
- [ ] Implementér valgfri udtrækning af `PARAM.SFO`-titel.
- [ ] Implementér valgfri udtrækning af `ICON0.PNG`/`PIC1.PNG`.
- [ ] Implementér validering af valgt JPG/PNG-logo.
- [ ] Implementér case-insensitive filnavnekontrol.
- [ ] Tilføj syntetiske test-fixtures uden ophavsretligt indhold.

## 3. XML og metadata

- [ ] Læs `gamelist.xml` med kommentarer og encoding bevaret.
- [ ] Brug en eksisterende PBP-post som skabelon for nye poster.
- [ ] Beregn nyt globalt `gameid` uden dubletter.
- [ ] Generér XML-ændringen i hukommelsen først.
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
