"""Hand-checked fixes on top of build_songs.py output (tools/songs.json is rewritten in place).

Fixes come from tools/corrections.txt and the second search in fix_misses.py.
"""
import json, re, sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
import build_songs as B

P = B.ROOT / 'tools' / 'songs.json'
S = json.loads(P.read_text('utf8'))
by = {s['id']: s for s in S}

# id: (trackId to take cover/preview from, new title, new artist)
FIX = {
    's9': (1806634193, None, None), 's10': (1792752616, None, None), 's11': (1792752615, None, None),
    's13': (1847802066, None, None), 's14': (1793013554, None, None), 's16': (1366900293, None, None),
    's20': (1138672132, None, None), 's28': (280789090, None, None), 's29': (252128059, None, None),
    's30': (1792753731, None, None), 's31': (1792747897, None, None), 's38': (1793361451, None, None),
    's45': (1792838145, None, None), 's46': (1792749828, None, None),
    's50': (1754338042, 'แฟนพันธุ์ท้อ (Spy)', None), 's52': (1792998789, None, None), 's62': (1792968505, None, None),
    's63': (1779814487, None, 'YXPP! ft. MAIYARAP, NAMEMT & GALCHANIE'),
    's65': (1754334943, 'จั๊กกิ้มกับต๊กโต', None), 's68': (6777881108, None, None),
    's93': (1685270865, None, 'Bedroom Audio'), 's103': (1792749113, None, 'Potato'), 's104': (1792756006, None, None),
    's105': (1793077555, None, 'เพชร โอสถานุเคราะห์'),
    's108': (1635564114, 'ชอบตัวเองตอนอยู่กับเธอ (I Like Us)', 'BILLKIN'),
    's113': (1793184644, None, 'ลำเพลิน วงศกร ft. เต๊ะ ตระกูลตอ'),
    's114': (976726215, None, 'พุ่มพวง ดวงจันทร์'), 's115': (976726212, None, 'พุ่มพวง ดวงจันทร์'),
    's116': (1792838725, None, None), 's117': (1270213594, None, None), 's144': (6920394, None, None),
    's172': (1440862184, None, 'Frank Sinatra'),
    's15': (None, 'เด๋อ', None), 's97': (None, 'คิด(แต่ไม่)ถึง (Same Page?)', None),
    's40': (None, 'รักรักรักรักรักรักรัก (Talk Less)', None), 's54': (None, 'อยู่ได้ ได้อยู่ (ineednoone)', None),
    's76': (None, 'ชาร์จแบตหน่อยยย (My Charger)', None), 's171': (None, 'Boombastic', None),
}
REMOVE = {'s109'}            # พักก่อน - MILLI: no such song found
TAKE_FROM = {'s15': ('t', 'เด๋อ'), 's97': ('t', 'คิด(แต่ไม่)ถึง (Same Page?)')}  # copy data from the chart/artist copy

ids = ','.join(str(v[0]) for v in FIX.values() if v[0])
look = {r['trackId']: r for r in B.api(f'https://itunes.apple.com/lookup?id={ids}&country=TH').get('results', [])}
miss = [i for i, v in FIX.items() if v[0] and v[0] not in look]
if miss:
    print('lookup missing (US try):', miss)
    us = B.api('https://itunes.apple.com/lookup?id=' + ','.join(str(FIX[i][0]) for i in miss) + '&country=US').get('results', [])
    look.update({r['trackId']: r for r in us})

for sid, (tid, t, a) in FIX.items():
    s = by[sid]
    if tid:
        rec = B.rec(look[tid])
        s.update(c=rec['c'], p=rec['p'], tid=tid)
    if t:
        s['t'] = t
    if a:
        s['a'] = a

for sid, (field, val) in TAKE_FROM.items():
    src = next(x for x in S[271:] if x[field] == val or val in x[field])
    by[sid].update(c=src.get('c'), p=src.get('p'), tid=src.get('tid'))

# Apple's artist name for every existing song, so "ปาล์มมี่" and "Palmy" count as the same artist below
old = [s for s in S if int(s['id'][1:]) < 271 and s.get('tid')]
for i in range(0, len(old), 150):
    part = old[i:i + 150]
    res = {r['trackId']: r for r in B.api('https://itunes.apple.com/lookup?id=' + ','.join(str(x['tid']) for x in part) + '&country=TH').get('results', [])}
    for x in part:
        if x['tid'] in res:
            x['an'] = res[x['tid']]['artistName']

# songs that only came from the US/GB charts: mostly US rap, country and Christmas songs, not well known in Thailand
feeds = {sf: B.api(f'https://rss.marketingtools.apple.com/api/v2/{sf}/music/most-played/{n}/songs.json')
         for sf, n in (('th', 100), ('us', 40), ('gb', 30))}
fid = {sf: {int(x['id']) for x in f.get('feed', {}).get('results', [])} for sf, f in feeds.items()}
west = (fid['us'] | fid['gb']) - fid['th']

out, seen_tid = [], {}
for s in S:
    if s['id'] in REMOVE or (int(s['id'][1:]) >= 271 and s.get('tid') in west):
        continue
    dup = None
    for o in out:
        if (s.get('tid') and s.get('tid') == o.get('tid')) or (B.norm(s['t']) == B.norm(o['t']) and any(B.artist_ok(x, y) for x in (o['a'], o.get('an') or '#') for y in (s['a'], s.get('an') or '#'))):
            dup = o
            break
    if dup:
        if not dup.get('c') and s.get('c'):
            dup.update(c=s['c'], p=s.get('p'), tid=s.get('tid'))
        if not dup.get('h') and s.get('h'):
            dup['h'] = s['h']
        print('dup', s['id'], s['t'], '|', s['a'], ' == ', dup['id'], dup['t'], '|', dup['a'])
        continue
    out.append(s)

# Thai artists with English song titles belong in the Thai group
th_art = {B.norm(x) for s in out if s['g'] == 'th' for x in re.split(r' ft\. |, | & ', s['a'])}
for s in out:
    if s['g'] == 'in' and any(B.norm(x) in th_art for x in re.split(r' ft\. |, | & ', s['a'])):
        s['g'] = 'th'

# new songs get fresh consecutive ids (they have never been published); s0..s270 keep theirs
n = 271
for s in out:
    if int(s['id'][1:]) >= 271:
        s['id'] = f's{n}'
        n += 1
for s in out:
    s.pop('an', None)
P.write_text(json.dumps(out, ensure_ascii=False, indent=0), 'utf8')
th = sum(1 for s in out if s['g'] == 'th')
print(f'total {len(out)} th {th} in {len(out) - th} covers {sum(1 for s in out if s.get("c"))} previews {sum(1 for s in out if s.get("p"))}')
print('no cover:', [f"{s['t']} - {s['a']}" for s in out if not s.get('c')])
