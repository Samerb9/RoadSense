"""Builds the final demo video from the raw screen recording and its marks file.
Captions come from the 'cap' marks; 'blur'/'unblur' marks wrap the screens that show private data
(the route of a drive, the GPS position), where a region is blurred. The result is sped up by SPEED."""
import subprocess, sys, os
D = os.path.dirname(os.path.abspath(__file__))
RAW, MARKS, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
SPEED = float(sys.argv[4]) if len(sys.argv) > 4 else 1.6
OFFSET = float(sys.argv[5]) if len(sys.argv) > 5 else 0.0   # video time minus mark time
PAD = float(os.environ.get("PAD", "3.0"))   # seconds of margin on each side, in recording time
# regions to blur (x, y, w, h) in the 470 x 1022 frame
REGIONS = {"route": (0, 140, 470, 300), "gps": (215, 562, 232, 52)}
ev = []
for line in open(MARKS):
    t, kind, text = (line.rstrip("\n").split("\t") + [""])[:3]
    ev.append(((float(t) if t else 0.0) + OFFSET, kind, text))
dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", RAW]))
# The screen stream arrives slower than the nominal rate, so the file is shorter than the real time the marks use.
# The scale between the two is constant: map mark time to video time with it.
K = 1.0 if os.environ.get("VIDEO_CLOCK") else dur / (ev[-1][0] + 1.0)
ev = [(t * K, k, x) for t, k, x in ev]
PAD *= K
caps = [(t, text) for t, k, text in ev if k == "cap"]
blurs, open_ = [], {}
for t, k, text in ev:
    if k == "blur": open_[text] = t
    elif k == "unblur" and text in open_:
        start = open_.pop(text)
        if text == "gps": blurs.append((text, start, t))
        else: blurs.append((text, start - PAD, t + 4.0))
filters = []
cur = "0:v"
n = 0
for name, a, b in blurs:
    x, y, w, h = REGIONS[name]
    if name == "gps":
        filters.append(f"[{cur}]drawbox=x={x}:y={y}:w={w}:h={h}:color=0x1c1f26@1:t=fill:enable='between(t,{a:.2f},{b:.2f})',drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text='position hidden':fontsize=16:fontcolor=0x9aa0aa:x={x}+(({w}-text_w)/2):y={y}+(({h}-text_h)/2):enable='between(t,{a:.2f},{b:.2f})'[v{n}]")
        cur = f"v{n}"; n += 1; continue
    filters.append(f"[{cur}]split[a{n}][b{n}];[b{n}]crop={w}:{h}:{x}:{y},boxblur=25:6[c{n}];[a{n}][c{n}]overlay={x}:{y}:enable='between(t,{a:.2f},{b:.2f})'[v{n}]")
    cur = f"v{n}"; n += 1
font = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
for i, (t, text) in enumerate(caps):
    if not text: continue
    end = caps[i + 1][0] if i + 1 < len(caps) else dur
    safe = text.replace("'", "").replace(":", "\\:").replace(",", "\\,")
    filters.append(f"[{cur}]drawtext=fontfile={font}:text='{safe}':fontsize=18:fontcolor=white:box=1:boxcolor=black@0.65:boxborderw=8:x=(w-text_w)/2:y=h-150:enable='between(t,{t:.2f},{end:.2f})'[v{n}]")
    cur = f"v{n}"; n += 1
filters.append(f"[{cur}]setpts=PTS/{SPEED}[out]")
subprocess.check_call(["ffmpeg", "-loglevel", "error", "-y", "-i", RAW, "-filter_complex", ";".join(filters), "-map", "[out]",
                       "-r", "15", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast", OUT])
print("wrote", OUT, "blurs", [(b[0], round(b[1], 1), round(b[2], 1)) for b in blurs])
