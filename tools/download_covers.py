"""Download every song's 600x600 cover from tools/songs.json into ภาพปกเพลง/ (skips files already there)."""
import io, json, re, urllib.request
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

root = Path(__file__).resolve().parent.parent
dest = root / 'ภาพปกเพลง'
dest.mkdir(exist_ok=True)
songs = json.loads((root / 'tools' / 'songs.json').read_text('utf8'))


def name(s):
    base = f"{int(s['id'][1:]):03d} {s['t']} - {s['a']}"
    return re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', base)[:120].rstrip(' .') + '.jpg'


def get(s):
    if not s.get('c'):
        return 'none'
    f = dest / name(s)
    if f.exists() and f.stat().st_size > 1000:
        return 'have'
    url = s['c'].replace('300x300bb', '600x600bb')
    for _ in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'song-game-builder'}), timeout=30) as r:
                data = r.read()
            if 'ytimg' in url:  # YouTube frame is 16:9: crop the centre square
                im = Image.open(io.BytesIO(data)).convert('RGB')
                w, h = im.size
                if abs(w / h - 4 / 3) < 0.02:  # sd/hq thumbnails: 16:9 frame between black bars
                    top = (h - w * 9 // 16) // 2
                    im = im.crop((0, top, w, h - top))
                    w, h = im.size
                im = im.crop(((w - h) // 2, 0, (w + h) // 2, h)).resize((600, 600), Image.LANCZOS)
                im.save(f, 'JPEG', quality=90)
            else:
                f.write_bytes(data)
            return 'ok'
        except Exception:
            pass
    return 'fail'


# remove covers of songs that are no longer in the list or were renamed
want = {name(s) for s in songs if s.get('c')}
for f in dest.glob('*.jpg'):
    if f.name not in want:
        f.unlink()
with ThreadPoolExecutor(8) as ex:
    res = list(ex.map(get, songs))
print({k: res.count(k) for k in set(res)})
for s, r in zip(songs, res):
    if r in ('none', 'fail'):
        print(r, s['id'], s['t'], '-', s['a'])
