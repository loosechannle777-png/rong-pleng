"""Write index.html from tools/template.html + tools/songs.json (fields kept: id t a g h c p)."""
import json
from pathlib import Path
root = Path(__file__).resolve().parent.parent
songs = json.loads((root / 'tools' / 'songs.json').read_text('utf8'))
keep = [{k: s[k] for k in ('id', 't', 'a', 'g', 'h', 'c', 'p', 'y') if s.get(k)} for s in songs]
data = json.dumps(keep, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
tpl = (root / 'tools' / 'template.html').read_text('utf8')
page = tpl.replace('/*SEED*/[]/*END*/', '/*SEED*/' + data + '/*END*/')
(root / 'index.html').write_text(page, 'utf8', newline='\n')
lines = ['== เพลงไทย =='] + [f"{s['t']} - {s['a']}" for s in songs if s['g'] == 'th'] + ['', '== เพลงสากล =='] + [f"{s['t']} - {s['a']}" for s in songs if s['g'] != 'th']
(root / 'รายชื่อเพลง.txt').write_text('\n'.join(lines) + '\n', 'utf8')
print(len(keep), 'songs ->', len(page) // 1024, 'KB')
