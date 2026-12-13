# Start på en ny maskine

Denne guide beskriver den nuværende kildebaserede version. Programmet har en
read-only kortanalyse, et read-only PBP-parserlag, en read-only XML-round-trip,
en read-only ID-beregning og en CLI, men endnu ingen GUI, SD-kortskrivning eller
selvstændig PyInstaller-pakke.

## Forudsætninger

- Debian 13 eller en nyere Ubuntu på x86_64.
- Netværksadgang første gang afhængighederne skal hentes.
- `git` og `curl`.
- En almindelig brugerkonto. Programmet må ikke køres med `sudo`.

Python behøver ikke være installeret på forhånd. `uv` kan installere den
krævede Python-version i brugerens miljø.

## 1. Hent koden

Den primære udviklingsbranch er `trunk`.

Med SSH-adgang til repositoryet:

```bash
git clone --branch trunk git@github.com:gihc-org/game-stick.git
cd game-stick
```

Med HTTPS:

```bash
git clone --branch trunk https://github.com/gihc-org/game-stick.git
cd game-stick
```

Hvis repositoryet er privat, skal den anden maskine have en gyldig GitHub-nøgle
eller være logget ind med GitHub CLI.

### Overførsel uden remote-adgang

En Git bundle kan overføres via USB eller netværk:

```bash
git bundle create game-stick.bundle --all
```

Kopiér `game-stick.bundle` til den anden maskine, og klon den der:

```bash
git clone game-stick.bundle game-stick
cd game-stick
git switch trunk
```

En bundle indeholder Git-historikken, men ikke Python-afhængighederne. De skal
stadig hentes med `uv` på den nye maskine.

## 2. Installér uv

Installér `uv` som almindelig bruger:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Åbn en ny terminal, så `~/.local/bin` kommer med i `PATH`, og kontrollér:

```bash
uv --version
```

Installér Python 3.13 og projektets præcist låste afhængigheder:

```bash
uv python install 3.13
uv sync --locked
```

Brug `uv sync --locked`, så installationen følger `uv.lock`. Undlad at
installere PySide6 eller `lxml` med distributionens `apt`-pakker.

## 3. Kontrollér installationen

Kør hele projektets check-suite:

```bash
./scripts/check.sh
```

Dette kontrollerer låsen og kører Ruff, formateringskontrol, mypy og pytest.
Første gang skal alle tests bestå.

Kontrollér derefter programversionen:

```bash
uv run gamestick-manager --version
```

Forventet output:

```text
gamestick-manager 0.1.0
```

## 4. Start kortanalysen

Sæt GameStick SD-kortet i maskinen, og prøv automatisk fund:

```bash
uv run gamestick-manager scan
```

Hvis kortet ikke findes automatisk, findes mountpoint med:

```bash
findmnt -t vfat
```

Kør derefter analysen med den fundne sti:

```bash
uv run gamestick-manager scan /media/<bruger>/<label>
```

På det undersøgte kort svarer det til:

```bash
uv run gamestick-manager scan /media/kristiannj/78DA-3AB5
```

Analysen er read-only og ændrer hverken spil eller metadata. Den viser:

- kortets mountpoint og filsystem,
- om mountet er read-only,
- om kortet er skrivbart for en senere import,
- ledig og samlet plads,
- antal PSX-spil,
- højeste globale `gameid`,
- antal scannede spilmapper og aktive spil,
- advarsler fra den eksisterende metadata.

## 5. Forventet resultat på det aktuelle kort

Følgende værdier er et øjebliksbillede fra 13. december 2026:

```text
Filesystem: vfat
Read-only: yes
Writable for import: no
PSX games: 15
Highest game ID: 20457
Game lists scanned: 23
```

Kortet er aktuelt monteret read-only og har kun cirka 341 MiB ledigt. Det er
korrekt, at `Writable for import` viser `no`. Der er endnu ingen
importfunktionalitet.

Analysen rapporterer også en eksisterende metadatafejl i
`roms/gba/gamelist.xml`, hvor ét aktivt spil mangler `gameid`. Fejlen påvirker
ikke den read-onlye PSX-analyse.

## 6. Opdatér en eksisterende installation

Hent de nyeste commits og synkronisér igen:

```bash
git pull --ff-only origin trunk
uv sync --locked
./scripts/check.sh
```

Kør ikke `git reset --hard`, hvis der findes lokale ændringer.

## Fejlfinding

### `uv: command not found`

Åbn en ny terminal. Hvis kommandoen stadig mangler, må `~/.local/bin` ikke være
kommet i `PATH` under installationen.

### Python 3.13 findes ikke

Kør:

```bash
uv python install 3.13
uv sync --locked
```

### SSH-adgang til GitHub fejler

Brug HTTPS-klonen eller opsæt en SSH-nøgle til den konto, som har adgang til
repositoryet.

### Der findes ikke et kort

Kontrollér at kortet er monteret:

```bash
findmnt -t vfat
```

Brug derefter den viste mountpoint som argument til `scan`.

### Kortet vises som read-only

Det er en korrekt analyse af mountet, ikke en fejl i programmet. Kortet skal
genmonteres read-write, før en fremtidig import kan fungere. Brug ikke `sudo` til
at starte programmet.

### Programmet skal senere distribueres uden Python

PyInstaller `--onedir` er valgt til distribution, men er ikke implementeret
endnu. Indtil den milepæl er færdig, er `uv`-metoden ovenfor den understøttede
måde at starte programmet på en ny maskine.
