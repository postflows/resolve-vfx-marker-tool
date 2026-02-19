# VFX Marker Tool

> Part of [PostFlows](https://github.com/postflows) toolkit for DaVinci Resolve

Add VFX markers with Netflix-style naming (template + 4-digit shot number) and sequential/intermediate/renumber modes. **Lua** script (canonical version).

## What it does

Adds markers at playhead with configurable template (e.g. showID_episode_scene_), color, and note. Modes: Sequential (next number +10), Intermediate (insert between with step 5 or 1), Renumber All (reapply step 10 to all matching markers). Uses SMPTE timecode conversion.

## Requirements

- DaVinci Resolve Studio 19.1+ recommended
- Open project and timeline

## Installation

Copy the **`vfx-marker-tool.lua`** file to:

- **macOS:** `~/Library/Application Support/Blackmagic Design/DaVinci Resolve/Fusion/Scripts/`
- **Windows:** `C:\ProgramData\Blackmagic Design\DaVinci Resolve\Fusion\Scripts\`

Run from **Workspace → Scripts** in Resolve (or from the Fusion page Scripts menu).

## Usage

Run script. Set Template, Color, Mode, Marker Note. Position playhead, click Add Marker.

## License

MIT © PostFlows
