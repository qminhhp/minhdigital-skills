"""
assemble.py - Assemble the 16:9 Noah's Ark short film in Blender's Video Sequence Editor.

Run with:
    /Applications/Blender.app/Contents/MacOS/Blender -b -P assemble.py

Optional environment variables:
    LANG_CODE   "en", "vi", or "both" (default "both")
    ASPECT      "16:9" (1920x1080, default) or "9:16" (1080x1920)

Builds film-en.mp4 / film-vi.mp4 (16:9) or film-en-vertical.mp4 / film-vi-vertical.mp4 (9:16) from:
    renders/<16x9|9x16>/shot1.mp4 .. shot6.mp4
    voice/<lang>/01.wav .. 07.wav + voice/<lang>/lines.txt
    music/peaceful-desolation.mp3
    fonts/BeVietnamPro-Bold.ttf, fonts/BeVietnamPro-Regular.ttf

After VSE renders the video + mixed audio, /opt/homebrew/bin/ffmpeg applies two-pass
loudnorm (-14 LUFS, true peak <= -1.5 dBTP) while stream-copying the video (-c:v copy).
"""

import bpy
import json
import math
import os
import re
import subprocess
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
FFMPEG = "/opt/homebrew/bin/ffmpeg"
FPS = 24
ASPECT = os.environ.get("ASPECT", "16:9").strip().replace(" ", "")
VERTICAL = ASPECT == "9:16"
W, H = (1080, 1920) if VERTICAL else (1920, 1080)
RENDER_DIR = os.path.join(ROOT, "renders", "9x16" if VERTICAL else "16x9")
XFADE = 24            # 1 s cross-dissolve between shots
TITLE_FRAMES = 96     # 4 s title over start of shot 1
ENDCARD_FRAMES = 144  # 6 s end card on black

# Music is -18.4 LUFS vs voice ~-15.7 LUFS -> -15.5 dB puts music ~18 dB below voice
MUSIC_GAIN = 10.0 ** (-15.5 / 20.0)

CONFIGS = {
    "en": dict(
        out="film-en-vertical.mp4" if VERTICAL else "film-en.mp4",
        voice_dir=os.path.join(ROOT, "voice", "en"),
        title="Noah's Ark",
        subtitle="Genesis 6\u20139",
        end_heading="Genesis 6\u20139",
        end_music=("Music: Peaceful Desolation\nKevin MacLeod (incompetech.com), CC BY 4.0"
                   if VERTICAL else
                   "Music: Peaceful Desolation, Kevin MacLeod (incompetech.com), CC BY 4.0"),
        end_made="Made with Blender + AI",
    ),
    "vi": dict(
        out="film-vi-vertical.mp4" if VERTICAL else "film-vi.mp4",
        voice_dir=os.path.join(ROOT, "voice", "vi"),
        title="N\u00f4\u00ea v\u00e0 con t\u00e0u",
        subtitle="S\u00e1ng Th\u1ebf K\u00fd 6\u20139",
        end_heading="S\u00e1ng Th\u1ebf K\u00fd 6\u20139",
        end_music=("Nh\u1ea1c: Peaceful Desolation\nKevin MacLeod (incompetech.com), CC BY 4.0"
                   if VERTICAL else
                   "Nh\u1ea1c: Peaceful Desolation, Kevin MacLeod (incompetech.com), CC BY 4.0"),
        end_made="L\u00e0m b\u1eb1ng Blender + AI",
    ),
}


def strip_end(s):
    return int(s.right_handle) if hasattr(s, "right_handle") else int(s.frame_final_end)


def strip_dur(s):
    return int(s.right_handle - s.left_handle) if hasattr(s, "right_handle") else int(s.frame_final_duration)


def set_strip_end(s, end_frame):
    if hasattr(s, "right_handle"):
        s.right_handle = end_frame
    else:
        s.frame_final_end = end_frame


def key_linear(strip, prop, pairs):
    for f, v in pairs:
        setattr(strip, prop, v)
        strip.keyframe_insert(data_path=prop, frame=int(f))
    # Set linear interpolation so fades are clean with no overshoot
    sc = bpy.context.scene
    ad = sc.animation_data
    if ad and ad.action:
        for layer in getattr(ad.action, "layers", []):
            for st in getattr(layer, "strips", []):
                for cb in getattr(st, "channelbags", []):
                    for fc in cb.fcurves:
                        if strip.name in fc.data_path and fc.data_path.endswith(prop):
                            for kp in fc.keyframe_points:
                                kp.interpolation = 'LINEAR'
        for fc in getattr(ad.action, "fcurves", []):
            if strip.name in fc.data_path and fc.data_path.endswith(prop):
                for kp in fc.keyframe_points:
                    kp.interpolation = 'LINEAR'


def wrap_two_lines(text, max_line=52):
    """Wrap text cleanly into 1 or at most 2 balanced lines."""
    text = " ".join(text.split())
    if len(text) <= max_line:
        return text
    words = text.split(" ")
    best_i, best_score = 1, 10 ** 9
    for i in range(1, len(words)):
        l1 = " ".join(words[:i])
        l2 = " ".join(words[i:])
        over = max(0, len(l1) - max_line) + max(0, len(l2) - max_line)
        score = over * 100 + abs(len(l1) - len(l2))
        if score < best_score:
            best_score = score
            best_i = i
    return " ".join(words[:best_i]) + "\n" + " ".join(words[best_i:])


def split_subtitle_cards(line, max_line=50, max_card=92):
    """Split a narration line into sequential cards, each strictly <= 2 balanced lines."""
    line = " ".join(line.strip().split())
    if len(line) <= max_card:
        return [wrap_two_lines(line, max_line)]

    # First break at sentence/clause boundaries (. ; : ,)
    parts = [p.strip() for p in re.split(r"(?<=[.;:,])\s+", line) if p.strip()]
    # If any single clause is still too long for 2 lines, split it roughly in half at a word boundary
    clauses = []
    for p in parts:
        while len(p) > max_card:
            words = p.split(" ")
            acc, cut = [], 0
            for idx, w in enumerate(words):
                cand = " ".join(acc + [w])
                if len(cand) > max_card - 8 and acc:
                    break
                acc.append(w)
                cut = idx + 1
            clauses.append(" ".join(acc))
            p = " ".join(words[cut:])
        if p:
            clauses.append(p)

    # Greedily merge adjacent clauses when the combined card still fits cleanly in 2 lines
    cards = []
    cur = clauses[0]
    for nxt in clauses[1:]:
        comb = cur + " " + nxt
        # Prefer starting a fresh card after a full sentence if cur already has decent length
        if len(comb) <= max_card and not (cur.endswith((".", ";")) and len(cur) >= 34):
            cur = comb
        else:
            cards.append(cur)
            cur = nxt
    cards.append(cur)
    return [wrap_two_lines(c, max_line) for c in cards]


def make_text(strips, name, text, font, size, channel, start, length, loc,
              color=(1.0, 1.0, 1.0, 1.0), anchor_y='CENTER',
              use_box=False, box_color=(0.03, 0.04, 0.06, 0.64),
              box_margin=0.018, box_roundness=0.28,
              use_shadow=True, shadow_color=(0.0, 0.0, 0.0, 0.78)):
    s = strips.new_effect(name=name, type='TEXT', channel=channel,
                          frame_start=int(start), length=max(1, int(length)))
    s.text = text
    s.font = font
    s.font_size = size
    s.color = color
    s.location = loc
    s.alignment_x = 'CENTER'
    s.anchor_x = 'CENTER'
    s.anchor_y = anchor_y
    s.wrap_width = 0.0   # respect our explicit <=2-line breaks strictly
    s.blend_type = 'ALPHA_OVER'
    s.use_box = use_box
    if use_box:
        s.box_color = box_color
        s.box_margin = box_margin
        s.box_roundness = box_roundness
    s.use_shadow = use_shadow
    if use_shadow:
        s.shadow_color = shadow_color
        s.shadow_offset = 0.008
        s.shadow_blur = 0.12
    return s


def loudnorm_two_pass(src_mp4, dst_mp4):
    """Two-pass EBU R128 loudnorm (-14 LUFS, TP <= -1.5 dBTP) copying the video stream."""
    p1 = subprocess.run(
        [FFMPEG, "-y", "-hide_banner", "-i", src_mp4,
         "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json",
         "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p1.stderr, re.S)
    if not m:
        raise RuntimeError("Could not parse loudnorm pass-1 stats:\n" + p1.stderr[-800:])
    st = json.loads(m.group(0))
    filt = (
        "loudnorm=I=-14:TP=-1.5:LRA=11:linear=true:"
        "measured_I=%s:measured_TP=%s:measured_LRA=%s:measured_thresh=%s:offset=%s:"
        "print_format=summary"
        % (st["input_i"], st["input_tp"], st["input_lra"], st["input_thresh"], st["target_offset"])
    )
    p2 = subprocess.run(
        [FFMPEG, "-y", "-hide_banner", "-i", src_mp4,
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
         "-af", filt, "-movflags", "+faststart", dst_mp4],
        capture_output=True, text=True, check=True,
    )
    print("  loudnorm pass 1 input: I=%s LUFS, TP=%s dBTP" % (st["input_i"], st["input_tp"]))
    for ln in p2.stderr.splitlines():
        if "Output Integrated" in ln or "Output True Peak" in ln:
            print("  " + ln.strip())


def assemble_language(lang):
    t0 = time.time()
    cfg = CONFIGS[lang]
    print("\n=== Assembling %s (%s) ===" % (lang.upper(), cfg["out"]))

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.sequence_editor_create()
    se = sc.sequence_editor
    strips = se.strips if hasattr(se, "strips") else se.sequences

    # Pass-through color management so already-graded AgX shots keep exact colors
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = 0.0
    sc.view_settings.gamma = 1.0

    r = sc.render
    r.resolution_x = W
    r.resolution_y = H
    r.resolution_percentage = 100
    r.fps = FPS
    r.fps_base = 1.0
    r.use_sequencer = True
    r.use_compositing = False
    if hasattr(r.image_settings, "media_type"):
        r.image_settings.media_type = 'VIDEO'
    else:
        r.image_settings.file_format = 'FFMPEG'
    r.ffmpeg.format = 'MPEG4'
    r.ffmpeg.codec = 'H264'
    r.ffmpeg.constant_rate_factor = 'HIGH'
    r.ffmpeg.ffmpeg_preset = 'GOOD'
    r.ffmpeg.audio_codec = 'AAC'
    r.ffmpeg.audio_bitrate = 320
    r.ffmpeg.audio_mixrate = 48000
    r.ffmpeg.audio_channels = 'STEREO'

    font_bold = bpy.data.fonts.load(os.path.join(ROOT, "fonts", "BeVietnamPro-Bold.ttf"))
    font_reg = bpy.data.fonts.load(os.path.join(ROOT, "fonts", "BeVietnamPro-Regular.ttf"))

    # --- 1. Six shots with 1-second (24-frame) cross-dissolves ----------------
    # Alternate channels 2 & 3 so adjacent shots overlap cleanly, with CROSS on channel 4
    shot_strips = []
    shot_starts = []
    cur = 1
    for i in range(1, 7):
        mp4 = os.path.join(RENDER_DIR, "shot%d.mp4" % i)
        ch = 2 if (i % 2 == 1) else 3
        ms = strips.new_movie(name="Shot%d" % i, filepath=mp4, channel=ch, frame_start=cur)
        shot_starts.append(cur)
        shot_strips.append(ms)
        if i > 1:
            prev = shot_strips[-2]
            strips.new_effect(name="XFade%d_%d" % (i - 1, i), type='CROSS',
                              channel=4, frame_start=cur, input1=prev, input2=ms)
        print("  Shot %d: frames %d..%d (%.2f..%.2f s)"
              % (i, cur, strip_end(ms) - 1, (cur - 1) / FPS, (strip_end(ms) - 1) / FPS))
        cur = strip_end(ms) - XFADE

    shots_end = strip_end(shot_strips[-1])  # frame right after shot 6 finishes
    # Smooth 1-second fade to black at the very end of shot 6 before the 6s end card
    end_bg = strips.new_effect(name="EndBlack", type='COLOR', channel=1,
                               frame_start=shots_end - XFADE, length=XFADE + ENDCARD_FRAMES)
    end_bg.color = (0.0, 0.0, 0.0)
    strips.new_effect(name="FadeToEnd", type='CROSS', channel=4,
                      frame_start=shots_end - XFADE, input1=shot_strips[-1], input2=end_bg)

    total_frames = shots_end + ENDCARD_FRAMES - 1
    sc.frame_start = 1
    sc.frame_end = total_frames
    print("  End card: frames %d..%d  |  Total: %d frames (%.2f s)"
          % (shots_end, total_frames, total_frames, total_frames / FPS))

    # --- 2. Opening 4-second title over start of Shot 1 (cleanly in upper sky above the ark) ---
    t_main = make_text(
        strips, "TitleMain", cfg["title"], font_bold, 86 if VERTICAL else 112, channel=8,
        start=1, length=TITLE_FRAMES, loc=(0.5, 0.74 if VERTICAL else 0.78),
        color=(1.0, 0.98, 0.93, 1.0), anchor_y='CENTER', use_box=False,
    )
    t_sub = make_text(
        strips, "TitleSub", cfg["subtitle"], font_reg, 38 if VERTICAL else 46, channel=9,
        start=1, length=TITLE_FRAMES, loc=(0.5, 0.675 if VERTICAL else 0.67),
        color=(0.98, 0.92, 0.78, 1.0), anchor_y='CENTER', use_box=False,
    )
    for ts in (t_main, t_sub):
        key_linear(ts, "blend_alpha", [(1, 0.0), (20, 1.0), (72, 1.0), (TITLE_FRAMES + 1, 0.0)])

    # --- 3. Narration lines 1..6 + burned-in subtitles (<= 2 lines) -----------
    with open(os.path.join(cfg["voice_dir"], "lines.txt"), "r", encoding="utf-8") as fp:
        lines = [ln.strip() for ln in fp if ln.strip()]
    if len(lines) != 7:
        raise RuntimeError("Expected 7 lines in %s/lines.txt, got %d" % (cfg["voice_dir"], len(lines)))

    prev_end = None
    voice_ranges = []
    for i in range(1, 7):
        wav = os.path.join(cfg["voice_dir"], "%02d.wav" % i)
        ideal = shot_starts[i - 1] + FPS
        if prev_end is not None and prev_end > ideal:
            start_f = prev_end + int(round(0.8 * FPS))
        else:
            start_f = ideal
        snd = strips.new_sound(name="Voice%02d" % i, filepath=wav, channel=12 + (i % 2), frame_start=start_f)
        snd.volume = 1.0
        end_f = strip_end(snd)
        prev_end = end_f
        voice_ranges.append((i, start_f, end_f, lines[i - 1]))
        print("  Voice %02d: frames %d..%d (%.2f..%.2f s, dur %.2f s)"
              % (i, start_f, end_f - 1, (start_f - 1) / FPS, (end_f - 1) / FPS, (end_f - start_f) / FPS))

    # Narration line 7 on the 6-second black end card
    wav7 = os.path.join(cfg["voice_dir"], "07.wav")
    v7_start = max(shots_end + FPS, (prev_end + int(round(0.8 * FPS))) if prev_end else shots_end + FPS)
    snd7 = strips.new_sound(name="Voice07", filepath=wav7, channel=12, frame_start=v7_start)
    snd7.volume = 1.0
    v7_end = strip_end(snd7)
    voice_ranges.append((7, v7_start, v7_end, lines[6]))
    print("  Voice 07: frames %d..%d (%.2f..%.2f s, dur %.2f s)"
          % (v7_start, v7_end - 1, (v7_start - 1) / FPS, (v7_end - 1) / FPS, (v7_end - v7_start) / FPS))

    # Subtitle cards (strictly <= 2 lines on screen, white text on soft dark rounded box)
    # In 9:16, keep subtitles cleanly above the bottom 20% safe zone (y=0.225, box_margin=0.012 -> box bottom ~0.213)
    sub_max_line = 35 if VERTICAL else 50
    sub_max_card = 66 if VERTICAL else 92
    sub_size = 40 if VERTICAL else 42
    sub_y = 0.225 if VERTICAL else 0.055
    sub_margin = 0.012 if VERTICAL else 0.018
    for (idx, v_start, v_end, line_txt) in voice_ranges:
        cards = split_subtitle_cards(line_txt, max_line=sub_max_line, max_card=sub_max_card)
        weights = [len(c.replace("\n", " ")) + (10 if c.endswith((".", ";")) else 4 if c.endswith(",") else 0)
                   for c in cards]
        wsum = float(sum(weights))
        total_v = v_end - v_start
        c_cur = v_start
        for ci, (card, wt) in enumerate(zip(cards, weights)):
            assert card.count("\n") <= 1, "Subtitle exceeded 2 lines: %r" % card
            if ci == len(cards) - 1:
                c_end = v_end
            else:
                c_end = c_cur + max(12, int(round(total_v * wt / wsum)))
                c_end = min(c_end, v_end - 12 * (len(cards) - 1 - ci))
            clen = max(6, c_end - c_cur)
            sub_s = make_text(
                strips, "Sub%02d_%d" % (idx, ci + 1), card, font_reg, sub_size,
                channel=10, start=c_cur, length=clen, loc=(0.5, sub_y),
                color=(1.0, 1.0, 1.0, 1.0), anchor_y='BOTTOM',
                use_box=True, box_color=(0.03, 0.04, 0.06, 0.64),
                box_margin=sub_margin, box_roundness=0.25,
                use_shadow=True, shadow_color=(0.0, 0.0, 0.0, 0.65),
            )
            fade = min(4, clen // 4)
            key_linear(sub_s, "blend_alpha", [
                (c_cur, 0.0), (c_cur + fade, 1.0),
                (c_end - fade, 1.0), (c_end, 0.0),
            ])
            c_cur = c_end

    # --- 4. End card text on black (6 seconds) --------------------------------
    ec_title = make_text(
        strips, "EndHeading", cfg["end_heading"], font_bold, 66 if VERTICAL else 76, channel=8,
        start=shots_end, length=ENDCARD_FRAMES, loc=(0.5, 0.62 if VERTICAL else 0.60),
        color=(1.0, 0.97, 0.90, 1.0), anchor_y='CENTER', use_box=False,
    )
    ec_music = make_text(
        strips, "EndMusic", cfg["end_music"], font_reg, 28 if VERTICAL else 29, channel=9,
        start=shots_end, length=ENDCARD_FRAMES, loc=(0.5, 0.50 if VERTICAL else 0.44),
        color=(0.82, 0.84, 0.88, 1.0), anchor_y='CENTER', use_box=False,
    )
    ec_made = make_text(
        strips, "EndMade", cfg["end_made"], font_reg, 28 if VERTICAL else 29, channel=11,
        start=shots_end, length=ENDCARD_FRAMES, loc=(0.5, 0.41 if VERTICAL else 0.37),
        color=(0.76, 0.78, 0.82, 1.0), anchor_y='CENTER', use_box=False,
    )
    for es in (ec_title, ec_music, ec_made):
        key_linear(es, "blend_alpha", [
            (shots_end, 0.0), (shots_end + 18, 1.0),
            (total_frames - 24, 1.0), (total_frames + 1, 0.0),
        ])

    # --- 5. Background music (~18 dB below voice, 2 s fade in, 3 s fade out) --
    music_path = os.path.join(ROOT, "music", "peaceful-desolation.mp3")
    mus = strips.new_sound(name="Music", filepath=music_path, channel=15, frame_start=1)
    set_strip_end(mus, total_frames + 1)
    key_linear(mus, "volume", [
        (1, 0.0),
        (1 + 2 * FPS, MUSIC_GAIN),
        (total_frames - 3 * FPS, MUSIC_GAIN),
        (total_frames + 1, 0.0),
    ])

    # --- 6. Render VSE to raw MP4, then two-pass loudnorm copying video -------
    raw_mp4 = os.path.join(ROOT, "renders", "_raw_%s_%s.mp4" % (lang, "9x16" if VERTICAL else "16x9"))
    out_mp4 = os.path.join(ROOT, cfg["out"])
    r.filepath = raw_mp4
    t_ren = time.time()
    bpy.ops.render.render(animation=True)
    print("  VSE render done in %.1f s -> %s" % (time.time() - t_ren, raw_mp4))

    loudnorm_two_pass(raw_mp4, out_mp4)
    if os.path.exists(raw_mp4):
        os.remove(raw_mp4)
    print("  Finished %s in %.1f s total" % (out_mp4, time.time() - t0))


def main():
    code = os.environ.get("LANG_CODE", "both").strip().lower()
    langs = ["en", "vi"] if code == "both" else [code]
    for lg in langs:
        if lg not in CONFIGS:
            raise SystemExit("LANG_CODE must be en, vi, or both")
        assemble_language(lg)


if __name__ == "__main__":
    main()
