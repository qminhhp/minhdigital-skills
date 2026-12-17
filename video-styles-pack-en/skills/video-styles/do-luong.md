# do-luong.md: processing time and AI quota per video

The tool writes the first ten columns after every render. **You (the AI) fill the last two** (`usage before`, `usage after`) as `weekly% / 5-hour%`:
in Antigravity on the command line run `agy usage`; inside the app ask the user to open View Usage and read both numbers.

| date time | name | style | format | video s | processing s | processing s per video s | frames drawn per s | machine | LUFS | usage before (weekly% / 5h%) | usage after (weekly% / 5h%) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-17 | bubbles | stick-world | vertical 1080x1920 | 31.5 | 123.4 | 3.92 | n/a | Mac M1 Max, busy (load 7-20) | -14.2 | 83 / 100 | 81 / 97 |
| 2026-12-17 | ballpoint pen | xray-cutaway | vertical 1080x1920 | 33.1 | 162.3 | 4.90 | n/a | Mac M1 Max, busy (load 7-20) | -14.1 | 81 / 97 | 80 / 95 |
| 2026-12-17 | bees and honey | whiteboard-marker | vertical 1080x1920 | 32.0 | 108.8 | 3.40 | n/a | Mac M1 Max, busy (load 7-20) | -14.1 | 80 / 95 | 80 / 94 |

These three rows are the author's own measurements (Antigravity, model Gemini 4 Hydrogen Medium, a **Pro** account, one video per style, usage read to +-1 %). "processing s" is the render only (the voice took 26 s more for the first video). They are NOT numbers for the free plan. On a free machine at normal priority expect several times faster (a machine with a discrete GPU rendered the same kind of video in about 3 s per video second).
Each render you make appends one row to `do-luong.md` in your project folder.
