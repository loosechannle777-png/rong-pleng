"""Write index.html from tools/template.html + tools/songs.json (fields kept: id t a g h c p y).

Hooks come only from tools/hooks.json (lines the owner typed, batch by batch); they also go to
'LOG เนื้อเพลง.txt' in the game folder, one song per block: "title - artist" then its lines."""
import json
from pathlib import Path
root = Path(__file__).resolve().parent.parent
songs = json.loads((root / 'tools' / 'songs.json').read_text('utf8'))
batches = json.loads((root / 'tools' / 'hooks.json').read_text('utf8'))['batches']
by = {s['id']: s for s in songs}
hooks = {e['id']: e['h'] for b in batches for e in b['songs']}  # a later batch wins
for s in songs:
    s['h'] = hooks.get(s['id'], '')

keep = [{k: s[k] for k in ('id', 't', 'a', 'g', 'h', 'c', 'p', 'y') if s.get(k)} for s in songs]
data = json.dumps(keep, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
tpl = (root / 'tools' / 'template.html').read_text('utf8')
page = tpl.replace('/*SEED*/[]/*END*/', '/*SEED*/' + data + '/*END*/')
(root / 'index.html').write_text(page, 'utf8', newline='\n')

lines = ['== เพลงไทย =='] + [f"{s['t']} - {s['a']}" for s in songs if s['g'] == 'th'] + ['', '== เพลงสากล =='] + [f"{s['t']} - {s['a']}" for s in songs if s['g'] != 'th']
(root / 'รายชื่อเพลง.txt').write_text('\n'.join(lines) + '\n', 'utf8')

log = [f'LOG เนื้อเพลง · {len(hooks)} เพลงที่มีเนื้อขึ้นบนการ์ด', '']
for b in batches:
    shown = [e for e in b['songs'] if hooks[e['id']] == e['h']]
    log += ['=' * 12 + f" {b['name']} ({len(shown)} เพลง) " + '=' * 12, '']
    for e in shown:
        s = by[e['id']]
        log += [f"{s['t']} - {s['a']}", e['h'], '']
(root / 'LOG เนื้อเพลง.txt').write_text('\n'.join(log), 'utf8', newline='\r\n')
todo = [s for s in songs if not s['h']]
th, en = [s for s in todo if s['g'] == 'th'], [s for s in todo if s['g'] != 'th']
lst = [f'เพลงที่ยังไม่มีเนื้อ · {len(todo)} เพลง', 'พิมพ์เนื้อใต้ชื่อเพลงที่หาได้ แล้วส่งกลับมาทั้งไฟล์หรือเฉพาะเพลงที่ใส่เนื้อแล้วก็ได้', '']
for name, group in (('เพลงไทย', th), ('เพลงสากล', en)):
    lst += ['=' * 12 + f' {name} ({len(group)} เพลง) ' + '=' * 12, '']
    for s in group:
        lst += [f"{s['t']} - {s['a']}", '']
(root / 'เพลงที่ยังไม่มีเนื้อ.txt').write_text('\n'.join(lst), 'utf8', newline='\r\n')
print(len(keep), 'songs,', len(hooks), 'with lyrics ->', len(page) // 1024, 'KB')
