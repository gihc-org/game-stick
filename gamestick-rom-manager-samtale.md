# Samtale: GUI-app til game stick ROM-håndtering

Dato: 13. december 2026

---

## Kristian

Jeg vil gerne bygge en applikation, med en GUI som skal virke både på Debian 13 og den nyeste Ubuntu. Hvad vil du foreslå

## Claude

Kort svar: vælg **GTK4 + libadwaita eller Qt6**, og pak den som **Flatpak** — så er forskellen mellem Debian 13 og nyeste Ubuntu stort set irrelevant, fordi runtime følger med pakken i stedet for at komme fra distroen.

**Toolkit**

- **GTK4 + libadwaita** — hjemme på både GNOME-Ubuntu og Debian, moderne look, god Rust-binding (gtk-rs). Men libadwaita-API'et flytter sig hurtigt, så Flatpak-runtime er næsten et krav hvis du vil ramme to distro-generationer.
- **Qt6** — mere konservativt API, bedre hvis GUI'en er "værktøjsagtig" (tabeller, træer, dock-paneler) frem for en GNOME-app. Virker også fint udenfor GNOME.
- **Tauri** — hvis du helst vil skrive frontend i HTML/CSS og backend i Rust. Lille binær, men du afhænger af systemets WebKitGTK, hvilket er netop den slags version-skævhed du prøver at undgå. Flatpak løser det igen.

**Distribution**

Flatpak først (Flathub eller dit eget repo), og eventuelt en `.deb` ved siden af hvis appen skal køre i et miljø uden Flatpak. AppImage er et alternativ, men du kommer selv til at slæbe afhængighederne. Snap kun hvis Ubuntu er den primære målgruppe — det er klodset på Debian.

Givet dine Rust-projekter ville **Rust + gtk-rs + Flatpak** være et oplagt valg, med `cargo` i et Jenkins/GitHub Actions-build der spytter en `.flatpak` ud.

---

## Kristian

Min søn har en game stick, med et sd-kort, som køre en linux der kan emulere forskellige spilkonsoller. For at tilføje et spil til f.eks. "PS 1" kan man tilføje en .pbp fil i roms/spx og rette en XML fil, og gemme logoet i en anden folder. Det er lidt omstændigt. Så det er vigtigt at appen har adgang til sd/usb

## Claude

Det ændrer anbefalingen: **drop Flatpak** til denne. En app hvis hele formål er at skrive på et flytbart medie er netop det sted hvor sandboxen gør ondt — du ender med `--filesystem=host`, og så har du betalt kompleksiteten uden at få sikkerheden.

**Forslag**

- **Rust + GTK4** (uden de nyeste libadwaita-widgets) eller **Qt6**, pakket som en simpel `.deb` du selv bygger. GTK 4.18 på Debian 13 er rigeligt moderne, så du rammer begge distroer med samme kode så længe du ikke bruger API fra sidste halve år.
- Qt6 hvis GUI'en bliver tabel-tung — en liste over spil med titel, logo-thumbnail og filsti er præcis hvad `QTableView`/`QAbstractItemModel` er lavet til. GTK4's `ColumnView` kan det også, men er mere fedtet.
- Find SD-kortet ved at læse `/proc/mounts` og lede efter en mappe med `roms/`-strukturen, med en "vælg mappe"-dialog som fallback. Gem stien, men valider den hver gang — mountpoint flytter sig.

**De fælder der faktisk vil koste tid**

- **XML'en**: pars og skriv den med et rigtigt bibliotek (quick-xml / lxml), aldrig med regex. Bevar encoding-deklarationen og rækkefølgen, ellers kan frontenden på sticken brokke sig. Lav en `gamelist.xml.bak` ved første skrivning.
- **FAT32/exFAT**: ingen rettigheder, ingen symlinks, case-insensitivt men case-preserving. Atomisk "skriv til temp + rename" virker, men kald `sync()` før du siger til brugeren at kortet kan tages ud — ellers ligger halve skrivninger i page cache.
- **Logoer**: find ud af hvilket format og hvilken maks-opløsning frontenden forventer, og skalér automatisk ved import. Det er sandsynligvis den største tidsbesparelse i hele appen.
- **4 GB-grænsen** på FAT32, hvis kortet er formateret sådan — relevant for større PBP-filer.

---

## Kristian

Filen hedder gamelist.xml

## Claude

Så er det EmulationStation-familien, og formatet er dokumenteret. Filen ligger i systemets ROM-mappe som `[SYSTEM_PATH]/gamelist.xml` — altså `roms/spx/gamelist.xml`.

En minimal post ser sådan ud:

```xml
<?xml version="1.0"?>
<gameList>
  <game>
    <path>./Crash Bandicoot.pbp</path>
    <name>Crash Bandicoot</name>
    <image>./images/Crash Bandicoot.png</image>
    <genre>Platform</genre>
    <players>1</players>
  </game>
</gameList>
```

**Formatdetaljer der er værd at kode rigtigt**

- Stier er relative til ROM-mappen og skrives med `./`-præfiks.
- `rating` er et float mellem 0 og 1 — ikke 0–5 eller 0–10.
- `releasedate` er en ISO-streng på formen `%Y%m%dT%H%M%S`, fx `19950311T000000`. Tiden ignoreres i visningen.
- De tags der faktisk læses er `name`, `path`, `desc`, `image`, `video`, `marquee`, `thumbnail`, `rating`, `releasedate`, `developer` plus `publisher`, `genre` og `players`.

**To ting der vil overraske dig senere**

- Frontenden skriver selv filen tilbage når den lukker, og tags hvis værdi matcher standarden bliver ikke skrevet — ukendte tags bliver smidt væk. Så alt hvad appen lægger ind af ekstra felter kan forsvinde efter en tur i menuen på sticken. Hold dig til de officielle tags.
- Billedstien er fri, men vær konsistent: `./images/<romnavn>.png` er konventionen, og den gør at logo-stien kan udledes af filnavnet i stedet for at gemmes som separat state.

Datamodellen er altså lille og kendt — appen er i praksis: kopiér ROM ind, skalér og gem billede, tilføj ét `<game>`-element, skriv filen atomisk.

---

## Kilder

- EmulationStation / ES-DE `GAMELISTS.md` — formatbeskrivelse, feltyper og filplacering
  (https://repo.retrodeck.net/Xargon/ES-DE/src/commit/1cc96a2d21c2a04a085e7248f3b303e133ce5a16/GAMELISTS.md)
- EmulationStation-dokumentation — søgerækkefølge for `gamelist.xml`
  (https://docsearch.algolia.com/mcp/docs/repo/aloshi/emulationstation)
- RetroPie-forum — hvilke tags EmulationStation faktisk læser, og at ukendte tags fjernes ved genskrivning
  (https://retropie.org.uk/forum/post/86632)
