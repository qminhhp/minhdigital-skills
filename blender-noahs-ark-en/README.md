# Noah's Ark: a 3D short film made with Blender + AI

Everything you need to repeat the video "Blender + AI: a 3D Bible film from prompts" (8 Dec 2026, fix round 3 on 9 Dec): the 10 prompts, the `noah.py` the AI wrote (builds all 6 shots from an empty Blender scene, code only, no downloaded models or textures) and the `assemble.py` that edits the film in Blender's own Video Sequence Editor.

- Step-by-step post: https://minhdigital.com/en/posts/blender-ai-noahs-ark-film/
- Tutorial video (with fix round 3): https://youtu.be/WaeOVVDfwYY · 75-second version: https://youtube.com/shorts/rih7yrApR_M
- Vietnamese edition: [../blender-noahs-ark-vi/](../blender-noahs-ark-vi/)

## Files

| File | What it is |
|---|---|
| `PROMPTS.md` | The 10 prompts, in the order they were pasted in Antigravity (7 on 8 Dec, 3 for fix round 3 on 9 Dec) |
| `noah.py` | The scene script (final version, after fix round 3: Geometry Nodes grass with wildflowers, hand-built ark with scaffolding, ramp, logs and animals) |
| `assemble.py` | Edits the film: title, 1-second dissolves, narration, burned-in subtitles, music, end card |
| `narration-en.txt` | The 7 narration lines (King James Version quotes, Genesis 6–9) |

## Run it

Blender 5.3 (free, GPL): https://download.blender.org/release/Blender5.3/

Render one shot (Mac; on Windows use the path to `blender.exe` and `set` the variables first):
```
SHOT=1 FRAMES=all RES_PCT=100 ASPECT=16:9 OUT=renders/shot1 /Applications/Blender.app/Contents/MacOS/Blender -b -P noah.py
```
- `SHOT` 1 to 6, `FRAMES` "all" or a list like "1,144,288", `RES_PCT` 50 for quick tests, `ASPECT` "16:9" (1920x1080) or "9:16" (1080x1920), `OUT` folder for the PNG frames.
- Then one video per shot: `ffmpeg -framerate 24 -i renders/shot1/shot1_%04d.png -c:v libx264 -crf 14 -pix_fmt yuv420p renders/16x9/shot1.mp4`
- `assemble.py`: run `Blender -b -P assemble.py` for the 16:9 films, `ASPECT=9:16` for the vertical ones, `LANG_CODE=en` or `vi` for one language. It calls ffmpeg at `/opt/homebrew/bin/ffmpeg` (Mac Homebrew): change `FFMPEG` near the top on Windows or Linux. It expects `renders/16x9/shot1.mp4` … `shot6.mp4`, `voice/en/01.wav` … `07.wav` + `voice/en/lines.txt`, `music/peaceful-desolation.mp3` and `fonts/BeVietnamPro-*.ttf`. Record your own voice, one file per line.

## Measured (8 and 9 Dec 2026)

| Machine | Seconds per 1920x1080 frame |
|---|---|
| Mac, Apple silicon (first frame of a shot, includes shader compile) | 3.5 to 9 |
| Windows PC, GTX 1660 SUPER, final `noah.py` (9 Dec) | 3.5 on average (1.9 to 5.2 by shot): 1,800 wide frames in 109 min; vertical 3.0 on average, about 92 min |
| Windows PC, GTX 1660 SUPER, before fix round 3 (8 Dec) | 3.0 on average: wide 93 min, vertical 79 min |
| Windows PC, GTX 750 | 21 to 67 (too slow) |

## Licences
- `noah.py`, `assemble.py`, prompts: free to use for your own films (see the repo LICENSE, no resale).
- Music used in the film: "Peaceful Desolation" by Kevin MacLeod (incompetech.com), CC BY 4.0: credit the author.
- Font: Be Vietnam Pro, SIL Open Font License.
- Bible text: King James Version.

The film shows no image of God; people appear only as tiny far-away silhouettes.
