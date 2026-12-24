import hashlib,struct,zipfile,zlib
z=zipfile.ZipFile('unsigned.apk')
assert z.testzip()==None
d=z.read('classes.dex')
def read(f,o):return struct.unpack_from('<'+f,d,o)
def i(o):return read('I',o)[0]
assert i(32)==len(d) and i(8)==zlib.adler32(d[12:]) and d[12:32]==hashlib.sha1(d[32:]).digest()
def var(p):
 x=n=0
 while True:
  v=d[p];p+=1;x|=(v&127)<<n;n+=7
  if v<128:return x,p
def table(f,h):return [read(f,i(h+4)+k*struct.calcsize('<'+f)) for k in range(i(h))]
s=[]
for pos, in table('I',56):
 n,p=var(pos);s.append(d[p:d.index(b'\0',p)].decode());assert len(s[-1])==n
assert sorted(set(s))==s
t=table('I',64);assert t==sorted(t)
p=[(r,read(str(i(o))+'H',o+4) if o else ()) for _,r,o in table('III',72)]
assert sorted(p)==p
for a in [table('HHI',80),table('HHI',88)]:assert sorted(a,key=lambda x:(x[0],x[2],x[1]))==a
c=i(i(100)+24)
ns,c=var(c);ni,c=var(c);nd,c=var(c);nv,c=var(c)
assert ns==0 and nd==1
for k in range(ni):_,c=var(c);_,c=var(c)
for j in range(nd+nv):
 if j<2:m=0
 a,c=var(c);m+=a;f,c=var(c);o,c=var(c)
 name=s[table('HHI',88)[m][2]]
 w=read(str(i(o+12))+'H',o+16);q=0;valid=set();targets=set();cmd=[]
 while q<len(w):
  valid.add(q);op=w[q]&255
  if op in (41,50,51,52,53,54,55,56,57,58,59,60,61):targets.add(q+((w[q+1]+32768)%65536-32768))
  if op==26 and s[w[q+1]].startswith('/system/'):cmd.append(s[w[q+1]])
  q+=3 if op==20 or 110<=op<=114 else 2 if op in [26,31,32,34,35,41,*range(50,62),*range(68,110)] else 1
 assert q==len(w) and targets<=valid
 print(name,len(w),cmd)
d=z.read('AndroidManifest.xml');q=8;stack=[]
while q<len(d):
 typ,sz,length=read('HHI',q)
 if typ==1:
  ss=[]
  for k in range(i(q+8)):
   pos=q+i(q+20)+i(q+28+4*k);ss.append(d[pos+2:pos+2+2*read('H',pos)[0]].decode('utf-16le'))
 if typ==258:
  tag=ss[i(q+20)];stack.append(tag)
  attrs={}
  for k in range(read('H',q+28)[0]):
   _,key,_,kind,val=read('IIIII',q+36+20*k);attrs[ss[key]]=ss[val] if kind>>24==3 else val
  print(tag,attrs)
 if typ==259:assert stack.pop()==ss[i(q+20)]
 q+=length
assert q==len(d) and not stack
