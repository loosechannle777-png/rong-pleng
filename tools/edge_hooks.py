# Read the game's localStorage (key rongtor-v1, origin loosechannle777-png.github.io) from a copy of Edge's leveldb.
import sys,os,re,json
d=sys.argv[1]; out=sys.argv[2]
def uv(b,p):
    r=s=0
    while True:
        c=b[p];p+=1;r|=(c&0x7f)<<s;s+=7
        if c<0x80:return r,p
def unsnappy(b):
    n,p=uv(b,0);o=bytearray()
    while p<len(b):
        t=b[p];p+=1;k=t&3
        if k==0:
            l=t>>2
            if l>=60:
                nb=l-59;l=int.from_bytes(b[p:p+nb],'little');p+=nb
            l+=1;o+=b[p:p+l];p+=l;continue
        if k==1:l=((t>>2)&7)+4;off=((t>>5)<<8)|b[p];p+=1
        elif k==2:l=(t>>2)+1;off=int.from_bytes(b[p:p+2],'little');p+=2
        else:l=(t>>2)+1;off=int.from_bytes(b[p:p+4],'little');p+=4
        for _ in range(l):o.append(o[-off])
    return bytes(o)
def entries(blk):
    nr=int.from_bytes(blk[-4:],'little');end=len(blk)-4-4*nr;p=0;key=b''
    while p<end:
        sh,p=uv(blk,p);ns,p=uv(blk,p);vl,p=uv(blk,p)
        key=key[:sh]+blk[p:p+ns];p+=ns;v=blk[p:p+vl];p+=vl;yield key,v
def table(b):
    ft=b[-48:];p=0
    _,p=uv(ft,p);_,p=uv(ft,p);io,p=uv(ft,p);isz,p=uv(ft,p)
    rd=lambda off,sz:(unsnappy(b[off:off+sz]) if b[off+sz]==1 else b[off:off+sz])
    for k,v in entries(rd(io,isz)):
        off,q=uv(v,0);sz,q=uv(v,q)
        for kk,vv in entries(rd(off,sz)):
            yield int.from_bytes(kk[-8:],'little')>>8,kk[:-8],vv
def logf(b):
    recs=[];cur=b'';p=0
    while p+7<=len(b):
        bl=32768-(p%32768)
        if bl<7:p+=bl;continue
        ln=int.from_bytes(b[p+4:p+6],'little');t=b[p+6];pay=b[p+7:p+7+ln];p+=7+ln
        if t==0 and ln==0:continue
        if t==1:recs.append(pay)
        elif t==2:cur=pay
        elif t==3:cur+=pay
        elif t==4:recs.append(cur+pay);cur=b''
    for r in recs:
        seq=int.from_bytes(r[:8],'little');n=int.from_bytes(r[8:12],'little');q=12
        for i in range(n):
            if q>=len(r):break
            typ=r[q];q+=1;kl,q=uv(r,q);k=r[q:q+kl];q+=kl
            if typ==1:
                vl,q=uv(r,q);v=r[q:q+vl];q+=vl;yield seq+i,k,v
            else: yield seq+i,k,None
best=None
for f in os.listdir(d):
    b=open(os.path.join(d,f),'rb').read()
    try:
        it=table(b) if f.endswith('.ldb') else logf(b) if f.endswith('.log') else []
        for seq,k,v in it:
            # any origin: the website, or index.html opened from disk (_file://)
            if k.endswith(b'rongtor-v1') and v:
                if best is None or seq>best[0]:best=(seq,v,f,k)
    except Exception as e: print('skip',f,e)
seq,v,f,k=best
s=v[1:].decode('utf-16-le') if v[0]==0 else v[1:].decode('latin1')
S=json.loads(s)
hooks={x['id']:{'t':x['t'],'h':x['h']} for x in S['songs'] if x.get('h')}
json.dump(hooks,open(out,'w',encoding='utf8'),ensure_ascii=False,indent=1)
print('from',f,'origin',k.split(b'\x00')[0].decode('latin1'),'seq',seq,'songs',len(S['songs']),'hooks',len(hooks))
for i,x in hooks.items(): print(i,x['t'],'|',x['h'].replace('\n',' / ')[:90])
