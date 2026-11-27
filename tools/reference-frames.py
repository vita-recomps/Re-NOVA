"""Reference frames of the real game: one frame a second from a published playthrough video, for
comparing our picture against the Vita's (Phase 4's sweep). Frames are the video owner's material:
they stay in the ignored extracted/reference/ folder and are never committed or shared.

usage: python -X utf8 -I tools/reference-frames.py fetch <name> <video URL or id> [--fps 1] [--width 960]
           downloads the video (yt-dlp, video only, at most 720p), writes extracted/reference/<name>/
           f_<hh-mm-ss>.jpg (the frame's time in the video), then deletes the video
       python -X utf8 -I tools/reference-frames.py sheet <name> [--every 16] [--cols 4]
           contact sheets of 16 seconds each: extracted/reference/<name>/sheets/sheet_<hh-mm-ss>.jpg
       python -X utf8 -I tools/reference-frames.py list
           the fetched videos (extracted/reference/manifest.json: name, source, title, frame count)

Needs yt-dlp (as a Python module, with its default extras: `pip install "yt-dlp[default]"`), a JavaScript
runtime for YouTube (Deno, which yt-dlp uses by default) and ffmpeg, all on PATH. Where YouTube refuses
signed-out downloads, a cookies.txt exported (youtube.com only) from a signed-in browser in
extracted/cookies/youtube.txt (git-ignored): browsers' own cookie stores can't be read from outside
(Edge's are app-bound encrypted).
"""
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.join('extracted', 'reference')
# YouTube refuses signed-out video downloads from some connections ("video unavailable" signed out, 403 to
# tools): a cookies.txt exported from a signed-in browser here is passed on when it exists
COOKIES = os.path.join('extracted', 'cookies', 'youtube.txt')


def cookie_args():
    return ['--cookies', COOKIES] if os.path.exists(COOKIES) else []
MANIFEST = os.path.join(ROOT, 'manifest.json')


def manifest():
    if os.path.exists(MANIFEST):
        return json.load(open(MANIFEST, encoding='utf-8'))
    return {}


def save_manifest(m):
    os.makedirs(ROOT, exist_ok=True)
    with open(MANIFEST, 'w', encoding='utf-8') as f:
        json.dump(m, f, ensure_ascii=False, indent=1)


def opt(args, name, default):
    return args[args.index(name) + 1] if name in args else default


def fetch(name, source, fps, width):
    out = os.path.join(ROOT, name)
    tmp = os.path.join(ROOT, '_download', name)
    os.makedirs(out, exist_ok=True)
    os.makedirs(tmp, exist_ok=True)
    meta = subprocess.run([sys.executable, '-X', 'utf8', '-m', 'yt_dlp', '--print', '%(title)s|%(channel)s|%(duration)s|%(webpage_url)s',
                           '--skip-download', '--no-update', *cookie_args(), source], capture_output=True, text=True, encoding='utf-8')
    if meta.returncode:
        sys.exit(f'reference-frames: no such video ({meta.stderr.strip()[-300:]})')
    title, channel, duration, url = meta.stdout.strip().split('|', 3)
    r = subprocess.run([sys.executable, '-X', 'utf8', '-m', 'yt_dlp', '-f', 'bv*[height<=720]/b[height<=720]',
                        '-o', os.path.join(tmp, 'video.%(ext)s'), '--no-playlist', '--quiet', '--no-update',
                        '--retries', '30', '--fragment-retries', '30', '--socket-timeout', '60',
                        '--concurrent-fragments', '4', *cookie_args(), url])
    if r.returncode:
        sys.exit('reference-frames: the download failed')
    video = next(os.path.join(tmp, f) for f in os.listdir(tmp) if f.startswith('video.'))
    # one frame a second, named by its time in the video
    pattern = os.path.join(tmp, 'n_%06d.jpg')
    r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', video, '-vf', f'fps={fps},scale={width}:-2', '-q:v', '4', pattern])
    if r.returncode:
        sys.exit('reference-frames: ffmpeg failed')
    count = 0
    for f in sorted(os.listdir(tmp)):
        if not f.startswith('n_'):
            continue
        t = int((int(f[2:8]) - 1) / float(fps))
        dest = os.path.join(out, f'f_{t // 3600:02d}-{t // 60 % 60:02d}-{t % 60:02d}.jpg')
        os.replace(os.path.join(tmp, f), dest)
        count += 1
    shutil.rmtree(tmp)
    m = manifest()
    m[name] = {'title': title, 'channel': channel, 'url': url, 'duration_s': int(float(duration)),
               'frames': count, 'fps': fps, 'width': width}
    save_manifest(m)
    print(f'{name}: {count} frames from "{title}" ({channel})')


def sheet(name, every, cols):
    from PIL import Image, ImageDraw
    src = os.path.join(ROOT, name)
    frames = sorted(f for f in os.listdir(src) if f.startswith('f_'))
    os.makedirs(os.path.join(src, 'sheets'), exist_ok=True)
    rows = (every + cols - 1) // cols
    for i in range(0, len(frames), every):
        group = frames[i:i + every]
        first = Image.open(os.path.join(src, group[0]))
        w, h = first.width // 2, first.height // 2
        s = Image.new('RGB', (w * cols, h * rows))
        d = ImageDraw.Draw(s)
        for k, f in enumerate(group):
            im = Image.open(os.path.join(src, f)).convert('RGB').resize((w, h))
            x, y = (k % cols) * w, (k // cols) * h
            s.paste(im, (x, y))
            d.text((x + 4, y + 4), f[2:10].replace('-', ':'), fill='yellow')
        s.save(os.path.join(src, 'sheets', 'sheet_' + group[0][2:10] + '.jpg'), quality=85)
    print(f'{name}: {(len(frames) + every - 1) // every} sheets')


def main():
    a = sys.argv[1:]
    if a[:1] == ['fetch'] and len(a) >= 3:
        fetch(a[1], a[2], float(opt(a, '--fps', '1')), int(opt(a, '--width', '960')))
    elif a[:1] == ['sheet'] and len(a) >= 2:
        sheet(a[1], int(opt(a, '--every', '16')), int(opt(a, '--cols', '4')))
    elif a[:1] == ['list']:
        for k, v in manifest().items():
            print(f"{k}: {v['frames']} frames, {v['title']} ({v['channel']})")
    else:
        print(__doc__)
        sys.exit(2)


if __name__ == '__main__':
    main()
