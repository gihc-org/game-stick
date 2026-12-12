# Converting PS1 .cue/.bin files for a game stick

*Chat from Saturday, 12 December 2026*

## You

I have a game stick with a sd-card, that contains games from differen platforms including playstation. The games on the card har all .iso or .pbp files. I tried to download a  PS1 game rom zip from the internet, but it contained a .cue and .bin file. I tried to link to the game dir in the configuration, but it didnt work. Is there any way to convert a cue and bin into a playable iso. I am working on a GNU/Linux Ubuntu mate 22.04.5 LTS

## Claude

Yes, you can. Since your stick already uses `.pbp`, I'd convert to that rather than `.iso`. Unzip the download first and keep the `.cue` and `.bin` files together.

### Option 1: Convert to PBP (recommended)

[PSXPackager](https://github.com/RupertAvery/PSXPackager) is a command-line tool that runs on Linux and also merges multi-track discs, so games with several `.bin` files work too.

1. Install the .NET runtime it needs:
   ```bash
   sudo apt update
   sudo apt install dotnet-runtime-8.0
   ```
2. Download the Linux command-line zip from the [releases page](https://github.com/RupertAvery/PSXPackager/releases) and extract it.
3. In the extracted folder, run:
   ```bash
   chmod +x psxpackager
   ./psxpackager -i "/path/to/Game.cue"
   ```
   If there's no `psxpackager` file, only `psxpackager.dll`, use `dotnet psxpackager.dll -i "/path/to/Game.cue"`.

### Option 2: Quick test without converting

If there's only **one** `.bin` file, copy it and give the copy an `.iso` name:

```bash
cp "Game.bin" "Game.iso"
```

It isn't a true ISO, but many PS1 emulators read the raw data anyway. It takes a minute to try.

You may see `bchunk` recommended for making ISOs. I'd avoid it for PS1, because an ISO conversion can lose music tracks or video data.

### If the game still doesn't appear

Put the new file in the same folder as the PS1 games that already work. Some game sticks only show games listed in their own index file, so a new file can be ignored even when its format is fine.

If that happens, tell me the stick's model and send the output of this, with your SD card's path:

```bash
find /media/$USER/CARDNAME -maxdepth 3 | head -50
```

That should show how the menu finds its games. Back up the card before changing any configuration files.
