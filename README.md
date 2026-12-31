<p align="center"><img src="docs/icon.png" width="128" alt=""></p>
<h1 align="center">Cold Slab</h1>
<p align="center">Find out why your Mac app died or froze.<br><b><a href="https://lordr-dev.github.io/cold-slab/">Watch the trailer and try it in your browser</a></b></p>

![The Cold Slab window: a wall of iron drawers, one for each way an app died, beside the autopsy of the open one](docs/screenshot.png)

Your Mac writes a report when an app crashes or freezes, and most people can't read them. Cold Slab puts each kind of death in a drawer and gives you the cause, the evidence and what to try.

- **Evidence for every cause.** It quotes the line of the report behind each answer and says whether the report states it outright or it is only likely.
- **No guessing.** If the report doesn't say, the cause is "Undetermined".
- **Repeat victims share a drawer.** It bleeds more each time, and frosts over if the app froze.
- **Death certificates.** One click copies a plain summary to send to support. User names are taken out of file paths.
- **Nothing leaves your Mac.** There is no network code, and reports are only read, never changed.

## Install

Early version. Needs macOS 15 or newer.

1. Get the zip from [Releases](https://github.com/lordr-dev/cold-slab/releases), open it, and drag Cold Slab to Applications.
2. Open it. macOS will refuse, because the app isn't signed with a paid Apple certificate.
3. In **System Settings > Privacy & Security**, scroll down and press **Open Anyway**.

It has been run on one Intel Mac, and an [automatic check](https://github.com/lordr-dev/cold-slab/actions/workflows/try-download.yml) opens the download on Apple silicon. If it goes wrong on yours, [please open an issue](https://github.com/lordr-dev/cold-slab/issues).

## What it recognises

Missing libraries, apps made for another version of macOS, broken signatures, missing permissions, running out of memory, taking too long, uncaught errors, failed checks, empty values, reaching past the end of a list, damaged memory, endless recursion, division by zero, trouble with Rosetta, crashes while starting another program, and plug-ins that take an app down with them.

**For freezes:** deadlocks, and apps that were too busy to answer or were waiting for another program, a disk, the internet, a program they had started, or their own background work. If macOS says who the app was waiting for, Cold Slab names it.

The rules were checked against 801 real crash reports and 137 real freeze reports that people posted publicly on GitHub. None of those reports are in this repository.

The rules are in [`core/cause.blood`](core/cause.blood) and [`core/freeze.blood`](core/freeze.blood). It reads app crashes (`.ips` files with bug type 309) and freezes (`.hang` files), not kernel panics or iPhone reports. macOS keeps freezes in a folder that only administrators can open, so on other accounts you will only see crashes.

**A wrong answer is a bug.** Open an issue with the "Evidence" lines. Don't attach the whole report unless you have checked it for private details.

## Not the first

[App Crash History](https://flaviocopes.com/apps/) and [MacLogger](https://jasonchotchkiss.github.io/MacLogger/) also explain Mac crashes, and [Crashlight](https://github.com/sabatesduran/crashlight) hands them to an AI coding agent. Cold Slab is free, works offline and is soaked in blood.

## Build it

Needs a Mac with [Blood](https://github.com/anomalyco/blood) 0.0.28 and Apple's Command Line Tools. Blood is early pre-alpha, so other versions may not build this. Blood has no download for Intel Macs, but [blood-intel-mac](https://github.com/lordr-dev/blood-intel-mac) shows how to make one.

```sh
blood test
./make-app.sh                 # build/Cold Slab.app for this kind of Mac
./make-app.sh build universal # for both kinds, run on an Intel Mac
```

| Folder | What is in it |
|---|---|
| `core` | Reads reports and works out causes. Plain Blood, no windows. |
| `app` | The window. |
| `web` | The same autopsy as WebAssembly, for the website. |
| `art` | `forge.py` makes every picture from scratch. |
| `docs` | The website. |

On Intel Macs, Blood 0.0.28's window toolkit draws no text with its prebuilt shaders. Cold Slab compiles the same shaders when it starts, which adds about 0.7 seconds. [`app/shaders.blood`](app/shaders.blood) has the details.

## Credits

Built by Raj Prasad with Claude, which wrote most of the code and art under his direction. The look is inspired by [Bloodshed](https://github.com/yappologistic/bloodshed) and [BloodLust](https://github.com/yappologistic/BloodLust); none of their code or art is used.

[MIT](LICENSE). Fonts and shaders have their own notices in [THIRD_PARTY.md](THIRD_PARTY.md).
