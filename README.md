<p align="center"><img src="Pictures/DOOM4CODESYS_logo.png" alt="DOOM4CODESYS logo" width="500"></p>

# DOOM4CODESYS

**DOOM4CODESYS is a fully playable DOOM, written entirely in IEC 61131-3 Structured Text. Sound effects and music are included, with a choice of OPL2 or AWE32-style synthesis. The browser acts as the display.**

![DOOM in the browser, calculated by the PLC](Pictures/doom-on-the-plc.png)

**Why?** Nobody needed this, so I built it anyway. Just CODESYS. No C, no WebVisu, no good reason at all, just for fun.

> **Only use this on a test PLC.** A bug in the game can bring the whole PLC program to a halt. The game (port 666) and the demo (port 1993) have no password, so anyone on your network can watch and play.

## Get it running

You need:

- The CODESYS Development System. I used 3.5 SP22
- A PLC with CODESYS Control for Linux SL, or a Raspberry Pi with [CODESYS Control for Raspberry Pi SL](https://us.store.codesys.com/codesys-control-for-raspberry-pi-sl.html). A Pi 3 is the bare minimum. Without a license, the runtime stops after two hours, which is plenty for a first game
- A wired network connection, not Wi-Fi
- This repository on your computer

### 1. Open the project

In CODESYS, choose **File > Project Archive > Extract Archive** and pick `Archive/DOOM4CODESYS.projectarchive`. It includes all the libraries you need.

The project is set up for CODESYS Control for Linux SL. Got a different PLC? Right-click the PLC in the project tree, choose **Update Device** and pick yours. I've only tried Linux SL and a Raspberry Pi 3.

Then double-click the PLC in the project tree and connect to your own PLC under **Communication Settings**.

### 2. Put two files on the PLC

Both files are in the `doom-engine` folder:

- `DOOM1.WAD`, the shareware version of DOOM. **Rename it to `doom1.wad` first**, all lowercase, or the PLC won't find it
- `TimGM6mb.sf2`, the instruments for the wavetable music card. Without this file, OPL2 will still work

In the same window, open the **Files** tab. Your computer is on the left and the PLC is on the right. Press refresh on the right, open `PlcLogic`, and copy both files into it. It should look like this (the third file is just my save game):

![The Files tab in CODESYS, with doom1.wad, TimGM6mb.sf2 and a save game in the folder PlcLogic on the PLC](Pictures/doom1-wad-location.png)

If you'd rather use the command line, copy both files to the PLC and run this in the folder where you put them:

```sh
sudo cp doom1.wad TimGM6mb.sf2 /var/opt/codesys/PlcLogic/
```

### 3. Play

1. Log in, choose a full download instead of an online change, and press Start.
2. Open `http://<address of the PLC>:666` in your browser. If the page doesn't open, apply the [port 666 fix](#port-666).
3. Click anywhere on the page to turn on the sound, then press Esc for the menu.

That's it. Go shoot something.

### Port 666

Of course it had to be port 666. The catch is that on Linux, only root can open ports below 1024, and by default the runtime doesn't run as root. The game will run, but the page won't open. To fix that, run this on the PLC:

```sh
echo 'net.ipv4.ip_unprivileged_port_start=666' | sudo tee /etc/sysctl.d/90-doom.conf
sudo sysctl -p /etc/sysctl.d/90-doom.conf
```

You don't have to restart anything. If you'd rather use another port, change `uiPort` in `PRG_DoomGameServer` and download again.

## Keys

| Key | Action |
|---|---|
| Arrows | walk and turn |
| Ctrl | fire |
| Space | open doors, use switches |
| Shift | run |
| `,` and `.` | sidestep |
| 1 to 7 | choose a weapon |
| Tab | map |
| Esc, Enter | menu, select |
| F4 | sound volume |
| F2, F3 | save, load |
| F6, F9 | quick save, quick load |

There are six save slots. Your save games are stored on the PLC, next to `doom1.wad`.

You choose the music card on the web page, and you can turn the sound effects on or off there too. These settings apply to everyone who's watching.

## If it doesn't work

| What you see | What to check |
|---|---|
| `diResult` in `PRG_DoomGame` stays 0 | The game file is missing. Check the file name in `sWad` |
| `diResult` is -2 | DOOM has stopped. Check `sError` for the reason |
| "the game could not be saved!" | The runtime can't write to the folder that contains the game file, or the disk is full |
| The page doesn't open | Apply the [port 666 fix](#port-666) and check your firewall |
| No sound at all | Click anywhere on the page. If you last used an online change, do a full download |
| You can't choose the wavetable card | `TimGM6mb.sf2` is missing, or the file name is misspelled |

## Watch it

Click a picture to open the video.

| Part 1: the speed test | Part 2: the game |
|---|---|
| [![Video: the speed test in the browser, next to the live code in CODESYS](Pictures/video-speedtest.png)](Video/DOOM4CODESYS%20part1%20speedtest.mp4) | [![Video: DOOM played on the PLC](Pictures/video-gameplay.png)](Video/DOOM4CODESYS%20part2%20gameplay.mp4) |
| The first level at 1000 fps, and the PLC could easily go faster. The slowest part is my screen, which tops out at 60 Hz. | The game itself, with sound and music. Along the way, I stop, reset and restart the PLC. |

## The story

I'd seen DOOM running on a calculator, a pregnancy test and a satellite computer. So it should be possible on a PLC too!

It sounds like a joke, right? So before starting on the game, I wanted proof.

### First, get something on the screen

In CODESYS, you'd normally use a WebVisu to put something on a screen. By default, that only refreshes about [5 times per second](https://faq.codesys.com/x/OwC1Bg). DOOM needs 35.

So I skipped the WebVisu. The PLC draws into its own memory, and a small web server, also written in Structured Text, sends the picture to the browser. A slow browser never holds up the PLC.

The first thing I got on screen was a walk through level 1, drawn entirely in lines. It ran at 250 frames per second. That was already plenty, so naturally I wanted it faster. Today it runs at 1000, and the PLC calculates every frame live.

![The demo in the browser: 1000 frames per second received from the PLC](Pictures/demo-1000-fps.png)

That demo is still in the project. You'll find it at `http://<address of the PLC>:1993`, because DOOM came out in 1993. It also includes a speed test. On its best run, the PLC hit 7916 frames per second. Good luck finding a monitor for that.

![The results of PRG_SpeedTest in CODESYS](Pictures/speedtest-values.png)

I had my proof. Time for the real game.

### Throwing out the C code

Claude wrote the code. I directed, built every version in CODESYS and tested it on the PLC.

You could play the first version, but under the hood it was still the original C code with my web server around it. How much of it could I move to Structured Text?

All of it, as it turned out. First the 3D view, then the menus, the status bar and the map. The old and new code each drew the same tens of thousands of scenes, and only a single pixel came out different.

Then came the hard part: the game itself. I'd never thought of a game as software architecture, but look inside DOOM and you'll find a state machine with I/O. It's just a game, not a machine ;-)

That state machine is picky. DOOM rolls its dice from a fixed list of numbers, and everything in the level shares that list. If one monster takes a number too early, the next one gets the wrong number, and a few minutes later you're in a completely different fight. There's no such thing as "almost right". So the C version and the new version had to play the same games, with the same key presses, and match at every step.

They did, so the C code could go. What's left is about 26,000 lines of Structured Text.

### The compiler is always right

Plenty of code worked perfectly in the tests. Then I pressed Build in CODESYS.

The (CODESYS) compiler is always right. So I kept building until it had nothing left to complain about:

![The build in CODESYS: 0 errors, 0 warnings, ready for download](Pictures/build-0-errors-0-warnings.png)

### A PLC has no speakers

By now you could play, save, die and load again, all in complete silence.

For the sound effects I had an idea: let the browser store the sounds. It loads them from the PLC once, and after that the PLC only has to say "play this one now". The gunshot arrives with the picture, and the PLC hardly has to do any work.

That trick doesn't work for music, because DOOM's music isn't recorded. It's just a list of notes, like sheet music. In 1993, your sound card turned those notes into music, so now that's the PLC's job. You can choose between two cards:

- **OPL2**, the Yamaha chip on the AdLib and Sound Blaster cards. It creates most instruments by using one tone to shape another, and the PLC emulates the entire chip
- **Wavetable**, in the style of the AWE32. It plays short recordings of instruments, sped up for high notes and slowed down for low ones. It isn't an exact copy of an AWE32, which is fine by me

### How small can you go?

My PLC is a virtual machine on a NAS, with 2 cores and 4 GB of RAM. It runs the game and the demo side by side:

![PRG_DoomGame and PRG_SpeedTest online in CODESYS](Pictures/doom-and-speedtest-online.png)

![The virtual machine on the NAS: 1.5 of 4 GB of memory in use](Pictures/virtual-machine.png)

Then I tried a Raspberry Pi 3. It barely copes, and it stutters with either music card. I haven't tried a Pi 4 or 5.

And other PLCs? Here's how hard I suspect a port would be, in DOOM's own skill levels:

| PLC | Difficulty |
|---|---|
| Other CODESYS PLCs | Hey, not too rough |
| Beckhoff | Hurt me plenty |
| Siemens | Ultra-Violence |
| Rockwell | Nightmare! |

So, could a PLC do it? Yes :-)

## How it fits together

```mermaid
flowchart LR
    player["<b>Your browser</b><br/>picture, sound<br/>and keys"]

    subgraph plc["CODESYS soft PLC, all in Structured Text"]
        server["<b>PRG_DoomGameServer</b><br/>web server<br/>port 666"]
        ram["<b>GVL_DoomGame</b><br/>pictures, sounds<br/>and keys"]
        game["<b>PRG_DoomGame</b><br/>1. clock<br/>2. game step<br/>3. picture"]
        music["<b>PRG_DoomGameMusic</b><br/>music card"]
    end

    files["<b>PLC files</b><br/>doom1.wad<br/>TimGM6mb.sf2<br/>save games"]

    player <-- HTTP --> server
    server <-- RAM --> ram
    ram <-- RAM --> game
    game <-- SysFile --> files
    game -- song --> music
    files -- instruments --> music
    music -- music --> server

    classDef outside fill:#1f6feb,stroke:#0b3d91,color:#ffffff
    classDef program fill:#b3261e,stroke:#6d120d,color:#ffffff
    classDef store fill:#5f6b7a,stroke:#323b46,color:#ffffff
    class player outside
    class server,game,music program
    class ram,files store
    style plc fill:transparent,stroke:#b3261e,stroke-width:2px
```

DOOM runs at 35 steps per second. At each step, the PLC updates everything in the level, draws the picture and leaves it in memory for the web server. The music runs in its own task at a lower priority, so the game always comes first. Stop the PLC and the game freezes. Start it again and you pick up right where you left off.

## Put DOOM in your own project

Go to **Tools > Scripting > Execute Script File** and run `doom-engine/DOOM_Game_import.py` for the game, `doom-engine/DOOM_Demo_import.py` for the demo, or both. They sort everything into folders:

![The project tree in CODESYS, with the folder Demo open](Pictures/project-tree.png)

To choose the music card from CODESYS, use `GVL_DoomGame.eSoundCard` for the game and `GVL_DoomMusic.eSoundCard` for the demo. To turn the sound effects on or off, use `GVL_DoomGame.xSoundEffects` and `GVL_DoomSound.xSoundEffects`.

To uninstall DOOM, remove its objects from your project and download the project again. Then delete `doom1.wad`, `TimGM6mb.sf2` and the `doomsav` files from `/var/opt/codesys/PlcLogic`. If you used the port 666 fix, also delete `/etc/sysctl.d/90-doom.conf`.

## Versions

| Version | What's new |
|---|---|
| V1 | You can play it, but the game is still C code |
| V2 | The 3D view moves to Structured Text |
| V3 | The menus, the status bar and the map follow |
| V4 | The game itself moves too. The C code is gone |
| V5 | Save games, tidy folders and a faster demo |
| V6 | Sound effects, and music with two sound cards |

## License

The code in this repository is available under the GNU General Public License, version 2. See [LICENSE](LICENSE). It's based on [doomgeneric](https://github.com/ozkl/doomgeneric), which has the same license.

Here's what you can and can't share:

| Part | Free to share? |
|---|---|
| The code of the game | **Yes**, under the GPL. id Software [released the DOOM source code](https://doomwiki.org/wiki/Doom_source_code) |
| `DOOM1.WAD`, the shareware game file with the first episode | **Yes**, as long as you don't modify it or charge for it. It isn't covered by the GPL, and id Software still holds the copyright |
| `DOOM.WAD`, the full game | **No**. It's [still being sold](https://store.steampowered.com/app/2280/DOOM_1993/), so it's not in this repository. Please don't add it |
| `TimGM6mb.sf2`, the instruments for the wavetable card | **Yes**, under the GPL version 2. Copyright 2004 Tim Brechbill and 2010 David Bolton, from the [Debian package](https://packages.debian.org/source/sid/timgm6mb-soundfont) |

As John Carmack of id Software wrote in 1999: ["The DOOM shareware wad is freely distributable."](https://metadata.ftp-master.debian.org/changelogs//non-free/d/doom-wad-shareware/doom-wad-shareware_1.9.fixed-2_copyright)

DOOM is a trademark of its owner, and CODESYS is a trademark of CODESYS GmbH. This is a hobby project and isn't affiliated with either company.

## Credits

Based on DOOM by id Software and on doomgeneric.

The sound cards and the music player build on the work of others:

- OPL2 card: [Nuked OPL3](https://github.com/nukeykt/Nuked-OPL3) 1.8, copyright (C) 2013-2020 Nuke.YKT, LGPL 2.1 or later
- Wavetable card: [FluidSynth](https://github.com/FluidSynth/fluidsynth/tree/v2.3.4) 2.3.4, copyright (C) 2003 Peter Hanappe and others, LGPL 2.1 or later
- OPL2 music player: [Chocolate Doom](https://github.com/chocolate-doom/chocolate-doom), copyright (C) 1993-1996 id Software and 2005-2014 Simon Howard, GPL 2 or later

Concept, direction and PLC testing by **Aliazzzz**. Code written by Claude (AI).

> In this day and age we humans are the software directors and AI is the actor.
