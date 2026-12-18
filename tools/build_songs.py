"""Build the game's song list from the iTunes Search API.

Steps: match the existing songs (cover, 30 s preview, title check), add the Apple Music
most-played charts and the top songs of popular artists, drop duplicates, then
download every cover into ภาพปกเพลง.

  python tools/build_songs.py            # search + download (slow: ~3 s per API call)
Output: tools/songs.json, tools/corrections.txt, ภาพปกเพลง/*.jpg
"""
import json, re, sys, time, urllib.parse, urllib.request
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'tools' / 'songs.json'
CACHE = ROOT / 'tools' / 'api_cache.json'
COVERS = ROOT / 'ภาพปกเพลง'

TH_ARTISTS = """Bodyslam|Big Ass|Potato|Palmy|Cocktail|Clash|Silly Fools|Labanoon|Getsunova|Polycat|Scrubb|Tilly Birds
Three Man Down|Musketeers|Paper Planes|The TOYS|Paradox|Slot Machine|Retrospect|Lomosonic|Klear|Pop Pongkool;ป๊อบ ปองกูล
Atom Chanakan;Atom ชนกันต์;อะตอม ชนกันต์|Ink Waruntorn|Violette Wautier|BOWKYLION|Billkin|PP Krit|Jeff Satur|Nont Tanont
Ploychompoo|Gene Kasidit|Lipta|YOUNGOHM|TWOPEE|F.HERO|MILLI|URBOYTJ|Txrbo|LAZYLOXY|OG-ANIC|Diamond MQT|SPRITE|GAVIN:D
D GERRARD|Bonnadol|Timethai|ZEAL|Lula|Pause|Endorphine|LOSO|Sek Loso|Carabao;คาราบาว|Pongsit Kamphee;พงษ์สิทธิ์ คำภีร์
Bird Thongchai;Thongchai McIntyre;เบิร์ด ธงไชย|Tata Young|Mai Charoenpura;ใหม่ เจริญปุระ|Christina Aguilar;คริสติน่า อากีล่าร์
Asanee & Wasan;อัสนี & วสันต์|Bie Sukrit;บี้ สุกฤษฎิ์|Peck Palitchoke;เป๊ก ผลิตโชค|Stamp Apiwat;แสตมป์ อภิวัชร์|Num Kala|Moderndog
TATTOO COLOUR|Mild|Wanyai;ว่านไฉ|Ammy The Bottom Blues|Joey Phuwasit|Taitosmith|Safeplanet|The Parkinson|Whal & Dolph
Fellow Fellow|Tongtang Family|4EVE|PROXIE|BUS|BLVCKHEART|PUN|1ST|Instinct|Room39|Singular|Bedroom Audio|Zom Marie|GUNGUN
Pae Arak|Morvasu|Nuvo|Flure|The Yers|ETC.|Da Endorphine|Takkatan Chonlada;ตั๊กแตน ชลดา|Lamyai Haithongkham;ลำไย ไหทองคำ
Phai Pongsathorn;ไผ่ พงศธร|Jintara Poonlarp;จินตหรา พูนลาภ|Pumpuang Duangjan;พุ่มพวง ดวงจันทร์|Mike Piromporn;ไมค์ ภิรมย์พร
Tai Orathai;ต่าย อรทัย|Got Jakrapun;ก๊อท จักรพันธ์|Siriporn Ampaipong;ศิริพร อำไพพงษ์|Maithai Jaitawan;ไหมไทย ใจตะวัน
Mangpor Chonticha;แมงปอ ชลธิชา|Earth Patravee;เอิ๊ต ภัทรวี|Kratae R Siam;กระแต อาร์ สยาม|Pee Saderd;พี สะเดิด
Kong Huayrai;ก้อง ห้วยไร่|Yinglee Srijumpa;ยิ่งลี ศรีจุมพล|Monkan Kankoon;มนต์แคน แก่นคูน|Dao Mayuree;ดาว มยุรี
Bowwie;บ่าววี|Jaonaay|Hugo Chakrabongse|Sin Sitthiphon|Singto Numchok;สิงโต นำโชค|Kangsom Tanatat;แกงส้ม ธนทัต|Lydia
Jennifer Kim|Ice Sarunyu;ไอซ์ ศรัณยุ|Golf Fukkling Hero|Bell Warisara|Earn The Star|The Rube|Big Ass|Jetset'er|Mr.Team"""
EN_ARTISTS = """Taylor Swift|Bruno Mars|Ed Sheeran|Justin Bieber|The Weeknd|Dua Lipa|Maroon 5|Billie Eilish|Ariana Grande
Olivia Rodrigo|Harry Styles|Imagine Dragons|Coldplay|Sabrina Carpenter|Charlie Puth|Selena Gomez|Katy Perry|Lady Gaga
Rihanna|Adele|Shawn Mendes|Post Malone|Doja Cat|SZA|Lauv|Jason Mraz|Mariah Carey|Avril Lavigne|Backstreet Boys|Westlife
Black Eyed Peas|Pitbull|BTS|BLACKPINK|NewJeans|TWICE|Jung Kook|LISA|ROSÉ|Benson Boone|Tate McRae|Chappell Roan|Teddy Swims
OneRepublic|Calvin Harris|Alan Walker|Linkin Park|Green Day|Queen|Michael Jackson|ABBA|Beyoncé|Eminem|Shakira|Sia
One Direction|Camila Cabello|Khalid|Lewis Capaldi|LANY|Keshi|Joji|Conan Gray|Lana Del Rey|The Chainsmokers|Avicii"""
TH_PER_ARTIST, EN_PER_ARTIST = 6, 3

BAD = re.compile(r'live|แสดงสด|concert|คอนเสิร์ต|karaoke|คาราโอเกะ|instrumental|บรรเลง|acoustic|remix|\bver\b|ver\.|version|'
                 r'medley|เมดเล่ย์|cover|demo|intro\b|interlude|minus ?one|backing|sped up|slowed|8d|edit\)|mashup|ทำนอง', re.I)
DROP_PAREN = re.compile(r'\s*[\(\[][^\)\]]*(?:feat\.|ft\.|featuring|เพลงประกอบ|เพลงจาก|ประกอบละคร|ประกอบภาพยนตร์|soundtrack|ost|'
                        r'from |prod\.|remaster|radio|single|ซนซน|original|theme|ละคร|series|ซีรีส์)[^\)\]]*[\)\]]', re.I)
FEAT = re.compile(r'[\(\[]\s*(?:feat\.|ft\.|featuring)\s*([^\)\]]+)[\)\]]', re.I)
THAI = re.compile(r'[\u0E00-\u0E7F]')

cache = json.loads(CACHE.read_text('utf8')) if CACHE.exists() else {}
last = [0.0]


def api(url):
    if url in cache:
        return cache[url]
    for attempt in range(5):
        wait = 3.2 - (time.time() - last[0])
        if wait > 0:
            time.sleep(wait)
        last[0] = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'song-game-builder'}), timeout=30) as r:
                data = json.loads(r.read().decode('utf8'))
            cache[url] = data
            if len(cache) % 10 == 0:
                CACHE.write_text(json.dumps(cache, ensure_ascii=False), 'utf8')
            return data
        except Exception as e:  # 403/429 = rate limit
            print('  retry', attempt, e, flush=True)
            time.sleep(20 * (attempt + 1))
    return {'results': []}


def search(term, country='TH', limit=25, attr=None):
    q = {'term': term, 'country': country, 'entity': 'song', 'limit': limit}
    if attr:
        q['attribute'] = attr
    return api('https://itunes.apple.com/search?' + urllib.parse.urlencode(q)).get('results', [])


def norm(s):
    s = re.sub(r'[\(\[].*?[\)\]]', '', s or '')
    return re.sub(r'[^\w\u0E00-\u0E7F]+|_', '', s.lower())


def clean_title(t):
    t = DROP_PAREN.sub('', t)
    return re.sub(r'\s+', ' ', t).strip(' -')


def feat_of(t):
    m = FEAT.search(t or '')
    return m.group(1).strip() if m else ''


def art_tokens(a):
    return [norm(x) for x in re.split(r'\s+(?:ft\.|feat\.|x|&|and)\s+|,|;', a, flags=re.I) if norm(x)]


def artist_ok(ours, theirs):
    th = norm(theirs)
    return bool(th) and any(tok and (tok in th or th in tok) for tok in art_tokens(ours))


def track_ok(r):
    name = r.get('trackName', '')
    if BAD.search(name) or BAD.search(r.get('collectionName', '') or '') and 'live' in (r.get('collectionName', '') or '').lower():
        return False
    return (r.get('trackTimeMillis') or 0) > 90000


def rec(r, t=None, a=None):
    art = r.get('artworkUrl100', '')
    feat = feat_of(r.get('trackName', ''))
    artist = a or (r['artistName'] + (f' ft. {feat}' if feat and feat.lower() not in r['artistName'].lower() else ''))
    title = t or clean_title(r['trackName'])
    return {'t': title, 'a': artist,
            'g': 'th' if THAI.search(title + artist) or r.get('_th') else 'in',
            'c': art.replace('100x100bb', '300x300bb'), 'big': art.replace('100x100bb', '600x600bb'),
            'p': r.get('previewUrl', ''), 'tid': r.get('trackId')}


def match_existing(s):
    title, artist = s['t'], s['a']
    best = None
    for country in (['TH', 'US'] if s['g'] == 'in' else ['TH']):
        for term in (f'{title} {art_tokens(artist)[0] if art_tokens(artist) else ""}', title):
            for r in search(term, country, 25):
                if r.get('kind') != 'song':
                    continue
                ts = SequenceMatcher(None, norm(title), norm(r['trackName'])).ratio()
                if norm(title) and (norm(title) in norm(r['trackName']) or norm(r['trackName']) in norm(title)):
                    ts = max(ts, 0.9)
                ok = artist_ok(artist, r['artistName']) or artist_ok(artist, r['trackName'])
                score = ts + (0.6 if ok else 0) + (0.05 if track_ok(r) else 0)
                if (ok and ts >= 0.7) or (ts == 1 and s['g'] == 'in' and ok):
                    if not best or score > best[0]:
                        best = (score, r, ts)
            if best and best[2] >= 0.99:
                return best
    return best


def main():
    base = json.loads((ROOT / 'tools' / 'base_songs.json').read_text('utf8'))
    out, corrections, keys = [], [], set()

    def key(t, a):
        toks = art_tokens(a)
        return norm(t) + '|' + (toks[0] if toks else '')

    print('== existing', len(base), flush=True)
    for i, s in enumerate(base):
        m = match_existing(s)
        item = dict(s)
        if m:
            r = m[1]
            rr = rec(r)
            item.update(c=rr['c'], big=rr['big'], p=rr['p'], tid=rr['tid'])
            if m[2] < 0.99 and norm(clean_title(r['trackName'])) != norm(s['t']):
                corrections.append(f"{s['id']}\t{s['t']} - {s['a']}\t=>\t{clean_title(r['trackName'])} - {r['artistName']}\t{m[2]:.2f}")
        else:
            corrections.append(f"{s['id']}\t{s['t']} - {s['a']}\tNO MATCH")
        print(f"  {i+1}/{len(base)} {s['t']} {'ok' if m else '--'}", flush=True)
        out.append(item)
        keys.add(key(s['t'], s['a']))

    new = []

    def add(r, g=None):
        if not track_ok(r):
            return False
        x = rec(r)
        if g:
            x['g'] = g
        k = key(x['t'], x['a'])
        if not x['t'] or k in keys or any(norm(x['t']) == norm(o['t']) and artist_ok(o['a'], x['a']) for o in out + new):
            return False
        keys.add(k)
        new.append(x)
        return True

    print('== charts', flush=True)
    for sf, n in (('th', 100), ('us', 40), ('gb', 30)):
        feed = api(f'https://rss.marketingtools.apple.com/api/v2/{sf}/music/most-played/{n}/songs.json')
        ids = [x['id'] for x in feed.get('feed', {}).get('results', [])]
        res = api(f'https://itunes.apple.com/lookup?id={",".join(ids)}&country={sf.upper()}').get('results', [])
        for r in res:
            if r.get('kind') == 'song' and 'christmas' not in (r.get('trackName', '') + r.get('collectionName', '')).lower():
                add(r)

    for label, names, per in (('th', TH_ARTISTS, TH_PER_ARTIST), ('in', EN_ARTISTS, EN_PER_ARTIST)):
        for line in re.split(r'[|\n]', names):
            aliases = [a.strip() for a in line.split(';') if a.strip()]
            got = 0
            for alias in aliases:
                res = search(alias, 'TH' if label == 'th' else 'US', 40)
                names_ok = {norm(a) for a in aliases}
                res = [r for r in res if r.get('kind') == 'song' and names_ok & set(art_tokens(r['artistName']))]
                for r in res:
                    if got >= per:
                        break
                    if add(r, label):
                        got += 1
                if res:
                    break
            print(f'  {label} {aliases[0]}: +{got}', flush=True)

    for x in new:
        x['id'] = f's{len(out)}'
        out.append(x)

    CACHE.write_text(json.dumps(cache, ensure_ascii=False), 'utf8')
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=0), 'utf8')
    (ROOT / 'tools' / 'corrections.txt').write_text('\n'.join(corrections), 'utf8')
    th = sum(1 for x in out if x['g'] == 'th')
    print(f'== total {len(out)} th {th} in {len(out)-th} new {len(new)} covers {sum(1 for x in out if x.get("c"))}', flush=True)


if __name__ == '__main__':
    main()
