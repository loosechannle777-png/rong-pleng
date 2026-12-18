import json,sys,re
sys.path.insert(0,'.')
import build_songs as B
EN={'Atom ชนกันต์':'Atom Chanakan','ก้อง ห้วยไร่':'Kong Huayrai','โจอี้ ภูวศิษฐ์':'Joey Phuwasit','สุรพล สมบัติเจริญ':'Surapol','วัชราวลี':'Wachiravalee',
'คาราบาว':'Carabao','แอ๊ด คาราบาว':'Carabao','ปาล์มมี่':'Palmy','ปอ อรรณพ':'Por','สิงโต นำโชค':'Singto Numchok','พี สะเดิด':'Pee Saderd',
'เบิร์ด ธงไชย':'Bird Thongchai','แจ๊ส สปุ๊กนิค ปาปิยอง กุ๊กกุ๊ก':'Jazz','แกงส้ม ธนทัต':'Kangsom','นนท์ ธนนท์':'Nont Tanont','วงตั๊กโต อาร์สยาม':'Takto',
'นคร มงคลายน':'Nakorn','เป้ อารักษ์':'Pae Arak','เวียง นฤมล':'Viang','ลำไย ไหทองคำ':'Lamyai','ไผ่ พงศธร':'Phai Pongsathorn','จินตหรา พูนลาภ':'จินตหรา'}
base=json.load(open('base_songs.json',encoding='utf8'))
miss=[l.split('\t')[0] for l in open('corrections.txt',encoding='utf8').read().splitlines() if 'NO MATCH' in l]
out={}
for sid in miss:
    s=next(x for x in base if x['id']==sid)
    a0=re.split(r'\s+(?:ft\.|x|และ)\s+',s['a'])[0]
    terms=[s['t'].split(' (')[0]]
    if a0 in EN: terms.append(s['t'].split(' (')[0]+' '+EN[a0])
    cands=[]
    for t in terms:
        for r in B.search(t,'TH' if s['g']=='th' else 'US',25):
            if r.get('kind')=='song': cands.append(r)
    seen=set();rows=[]
    for r in cands:
        if r['trackId'] in seen: continue
        seen.add(r['trackId'])
        ts=B.SequenceMatcher(None,B.norm(s['t']),B.norm(r['trackName'])).ratio()
        if ts>=0.6: rows.append((round(ts,2),r['trackName'],r['artistName'],r['trackId']))
    rows.sort(key=lambda x:-x[0])
    out[sid]=[{'ts':a,'t':b,'a':c,'id':d} for a,b,c,d in rows[:6]]
    print(sid,s['t'],'-',s['a']);[print('    ',x) for x in rows[:6]]
B.CACHE.write_text(json.dumps(B.cache,ensure_ascii=False),'utf8')
json.dump(out,open('miss_cands.json','w',encoding='utf8'),ensure_ascii=False)
