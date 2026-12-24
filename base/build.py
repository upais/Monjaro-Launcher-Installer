import struct,hashlib,zlib,zipfile
def pack(f,*x):return struct.pack('<'+f,*x)
def I(*a):return pack('I'*len(a),*[x&0xffffffff for x in a])
def H(*a):return pack('H'*len(a),*[x&65535 for x in a])
def u(x):return bytes([x]) if x<128 else bytes([128|x&127])+u(x>>7)
def pad(d):return d+bytes(-len(d)%4)
pkg='app.monjaro.tools'
def icon_table():
 def pool(s):
  txt=pad(H(len(s))+s.encode('utf-16le')+H(0))
  return H(1,28)+I(32+len(txt),1,0,0,32,0,0)+txt
 gl=pool('res/drawable/icon.png');types=pool('drawable');keys=pool('ic_launcher')
 spec=H(0x202,16)+I(20,1,1,0)
 cfg=I(64)+bytes(10)+H(640)+bytes(48)
 entry=H(8,0)+I(0,0x03000008,0)
 rt=H(0x201,84)+I(88+len(entry),1,1,88)+cfg+I(0)+entry
 part=types+keys+spec+rt
 part=H(0x200,288)+I(288+len(part),127)+pkg.encode('utf-16le').ljust(256,b'\0')+I(288,1,288+len(types),1,0)+part
 return H(2,12)+I(12+len(gl)+len(part),1)+gl+part

def manifest():
 res={'icon':2,'theme':0,'label':1,'name':3,'exported':16,'windowSoftInputMode':0x22b,'minSdkVersion':0x20c,'versionCode':0x21b,'versionName':0x21c,'targetSdkVersion':0x270,'allowBackup':0x280}
 names=sorted(res,key=res.get)
 def ix(s):
  if s==None:return -1
  if s not in names:names.append(s)
  return names.index(s)
 def node(n,p):return H(n,16)+I(16+len(p),1,-1)+p
 prefix=ix('android');ns=ix('http://schemas.android.com/apk/res/android')
 data=node(0x100,I(prefix,ns))
 def start(tag,**kw):
  nonlocal data
  a=b''
  for k,v in sorted(kw.items(),key=lambda it:res.get(it[0],9999)):
   t,val=(3,ix(v)) if isinstance(v,str) else (18,-int(v)) if type(v)==bool else (16,v)
   a+=I(ns if k in res else -1,ix(k),val if t==3 else -1,8|((1 if k in ('icon','theme') else 17 if k=='windowSoftInputMode' else t)<<24),val)
  data+=node(0x102,I(-1,ix(tag))+H(20,20,len(kw),0,0,0)+a)
 def end(*tags):
  nonlocal data
  for t in tags:data+=node(0x103,I(-1,ix(t)))
 start('manifest',package=pkg,versionCode=20200,versionName='2.2')
 start('uses-sdk',minSdkVersion=26,targetSdkVersion=28);end('uses-sdk')
 start('uses-permission',name='android.permission.INTERNET');end('uses-permission')
 start('uses-permission',name='android.permission.WRITE_EXTERNAL_STORAGE');end('uses-permission')
 start('uses-permission',name='android.permission.RECEIVE_BOOT_COMPLETED');end('uses-permission')
 start('uses-permission',name='android.permission.FOREGROUND_SERVICE');end('uses-permission')
 start('application',theme=0x01030224,icon=0x7f010000,label='Monjaro Tools',allowBackup=False)
 start('activity',name=pkg+'.Main',exported=True,windowSoftInputMode=16)
 start('intent-filter')
 start('action',name='android.intent.action.MAIN');end('action')
 start('category',name='android.intent.category.LAUNCHER')
 end('category','intent-filter','activity')
 start('service',name=pkg+'.AutoAdbService',exported=False);end('service')
 start('receiver',name=pkg+'.BootReceiver',exported=False)
 start('intent-filter')
 for act in ['android.intent.action.BOOT_COMPLETED','android.intent.action.QUICKBOOT_POWERON','android.intent.action.MY_PACKAGE_REPLACED']:
  start('action',name=act);end('action')
 end('intent-filter','receiver','application','manifest')
 data+=node(0x101,I(prefix,ns))
 offsets=b'';raw=b''
 for name in names:
  offsets+=I(len(raw));raw+=H(len(name))+name.encode('utf-16le')+H(0)
 sz=28+len(offsets)
 pool=H(1,28)+I(sz+len(pad(raw)),len(names),0,0,sz,0)+offsets+pad(raw)
 data=pool+H(0x180,8)+I(8+4*len(res),*[0x01010000+v for v in sorted(res.values())])+data
 return H(3,8)+I(8+len(data))+data
def typ(n):return 'L'+n+';'
C=typ(pkg.replace('.','/')+'/Main')
Act,Vw,Group,Ctx,Click,Loop=map(typ,['android/app/Activity','android/view/View','android/view/ViewGroup','android/content/Context','android/view/View$OnClickListener','android/os/Looper'])
Text,Btn,Lin,Scr=[typ('android/widget/'+x) for x in ['TextView','Button','LinearLayout','ScrollView']]
Str,Char,Run,Thr,Exc,Runtime,Proc,SB=[typ('java/lang/'+x) for x in ['String','CharSequence','Runnable','Thread','Exception','Runtime','Process','StringBuilder']]
Buf,Reader,ISR,Stream=[typ('java/io/'+x) for x in ['BufferedReader','Reader','InputStreamReader','InputStream']]
strings=set();types=set();methods=set();protos=set();fields=set();defs={}
def T(x):types.add(x);strings.add(x);return x
def short(p):return ''.join(('L' if x[0]=='[' else x[0]) for x in (p[0],)+p[1])
def M(c,n,r,*a):
 p=(T(r),tuple(map(T,a)));protos.add(p);strings.update([short(p),n])
 m=(T(c),n,p);methods.add(m);return m
def F(n,t):
 f=(T(C),n,T(t));fields.add(f);strings.add(n);return f
T(Click);T(Run);T(Exc)
visible=set()
def begin(name,flag=1,*args,r='V',js=False):
 if js:visible.add(name)
 global code,labels,fix,tries
 code=[];labels={};fix=[];tries=[]
 defs[M(C,name,r,*args)]=(flag,code,labels,fix,tries)
def emit(*w):code.extend(w)
def label(name):labels[name]=len(code)
def jump(op,r,tag):fix.append((len(code),tag));emit(op|(r<<8),0)
def const(r,x):emit(0x14+r*256,x&65535,(x>>16)&65535)
def st(r,s):strings.add(s);emit(0x1a+r*256,('s',s))
def obj(r,t):emit(0x22+r*256,('t',T(t)))
def field(op,r,owner,f):emit(op+r*256+owner*4096,('f',f))
def get(r,o,f):field(0x54,r,o,f)
def put(r,o,f):field(0x5b,r,o,f)
def call(op,regs,c,n,r='V',*a):
 assert len(regs)==len(a)+(op!=0x71) and len(regs)<=5
 emit(op+(len(regs)<<12)+((regs[4] if len(regs)==5 else 0)<<8),('m',M(c,n,r,*a)),sum(v<<(4*i) for i,v in enumerate(regs[:4])))
def v(regs,*sig):call(0x6e,regs,*sig)
def static(regs,*sig):call(0x71,regs,*sig)
def init(regs,c,*args):call(0x70,regs,c,'<init>','V',*args)
def result(r,primitive=False):emit((10 if primitive else 12)+256*r)
def ret():emit(14)
def make(r,t,context=14):obj(r,t);init([r,context],t,Ctx)
def add(parent,child):v([parent,child],Group,'addView','V',Vw)
def text(r,s):st(5,s);v([r,5],Text,'setText','V',Char)
def num(r,owner,method,i,t='I'):const(5,i);v([r,5],owner,method,'V',t)
def style(r,size,color):
 num(r,Text,'setTextSize',struct.unpack('<I',pack('f',size))[0],'F');num(r,Text,'setTextColor',color)
def space(r,x,y):
 const(5,x);const(6,y);v([r,5,6,5,6],Vw,'setPadding','V','I','I','I','I')
annotation=T(typ('android/webkit/JavascriptInterface'))
B64,Adb,Crypto,Channel=[typ('com/cgutman/adblib/'+n) for n in ['AdbBase64','AdbConnection','AdbCrypto','AdbStream']]
Web,Settings,Window,Clip=[typ('android/'+n) for n in ('webkit/WebView','webkit/WebSettings','view/Window','content/ClipboardManager')]
Queue=typ('java/util/concurrent/LinkedBlockingQueue')
Object=typ('java/lang/Object');By='[B';OS=typ('java/io/OutputStream')
Socket=typ('java/net/Socket');Inet=typ('java/net/InetSocketAddress');SA=typ('java/net/SocketAddress')
File=typ('java/io/File');PB=typ('java/lang/ProcessBuilder')
GroupPid=F('localSession',Str);Control=F('control',Queue)
W=F('web',Web);Q=F('events',Queue);In=F('commands',Queue);Host=F('host',Str);Port=F('port',Str)
Sock=F('socket',Socket);Local=F('process',Proc);Ch=F('stream',Channel);Writer=F('writer',Thr);Work=F('worker',Thr)
def out(r):emit(17+256*r)
def cast(r,t):emit(31+256*r,('t',T(t)))
def go(tag):jump(41,0,tag)
def zero(r,tag):jump(56,r,tag)
def nz(r,tag):jump(57,r,tag)
def guard(start,end,catch):tries.append((start,end,catch))
def caught(r):emit(13+256*r)
def event(r=9):
 get(10,15,Q);v([10,r],Queue,'put','V',Object)
def send(s):st(9,s);event()
def join(a,b):v([a,b],Str,'concat',Str,Str);result(a)
def thread(o,t,f):
 st(12,t);obj(11,Thr);init([11,o,12],Thr,Run,Str);put(11,o,f);v([11],Thr,'start')
def isStopped():
 static([],Thr,'currentThread',Thr);result(13);v([13],Thr,'isInterrupted','Z');result(13,True);nz(13,'finish')
begin('<init>',0x10001);init([15],Act)
obj(0,Queue);init([0],Queue);put(0,15,Control)
for f in [Q,In]:
 const(1,192);obj(0,Queue);init([0,1],Queue,'I');put(0,15,f)
ret()
begin('onCreate',4,typ('android/os/Bundle'))
call(0x6f,[14,15],Act,'onCreate','V',typ('android/os/Bundle'))
const(1,1);v([14,1],Act,'requestWindowFeature','Z','I')
v([14],Act,'getWindow',Window);result(2)
for method in ['setStatusBarColor','setNavigationBarColor']:num(2,Window,method,0xff0b1117)
make(0,Web);put(0,14,W);num(0,Vw,'setBackgroundColor',0xff0b1117)
v([0],Web,'getSettings',Settings);result(2)
for method,val in [('setJavaScriptEnabled',1),('setDomStorageEnabled',1),('setBlockNetworkLoads',1),('setAllowContentAccess',0),('setAllowFileAccess',0),('setAllowUniversalAccessFromFileURLs',0),('setAllowFileAccessFromFileURLs',0)]:
 num(2,Settings,method,val,'Z')
st(3,'Tools');v([0,14,3],Web,'addJavascriptInterface','V',Object,Str)
static([14,0],typ('app/monjaro/tools/AutoAdb'),'attach','V',Act,Web)
v([14,0],Act,'setContentView','V',Vw)
st(3,'file:///android_asset/ui.html');v([0,3],Web,'loadUrl','V',Str);ret()
begin('encodeToString',1,By,r=Str);const(0,2);static([15,0],typ('android/util/Base64'),'encodeToString',Str,By,'I');result(1);out(1)
begin('poll',r=Str,js=True)
get(0,15,Q);get(2,15,Control)
# Finish events are published after the last data packet. Check presence before draining.
v([2],Queue,'peek',Object);result(3)
v([0],Queue,'poll',Object);result(1);nz(1,'return');zero(3,'return')
v([2],Queue,'poll',Object);result(1)
label('return');cast(1,Str);out(1)
begin('push',1,Str,r='Z',js=True)
get(2,14,Work);zero(2,'no');v([2],Thr,'isAlive','Z');result(1,True);zero(1,'no')
get(2,14,Writer);zero(2,'no');v([2],Thr,'isAlive','Z');result(1,True);zero(1,'no')
get(0,14,In);v([0,15],Queue,'offer','Z',Object);result(1,True);emit(0x010f)
label('no');const(1,0);emit(0x010f)
begin('connect',1,Str,Str,r=Str,js=True)
for f,t in [(Work,'checkWriter'),(Writer,'new')]:
 get(0,13,f);zero(0,t)
 v([0],Thr,'isAlive','Z');result(1,True);zero(1,t)
 st(1,'Подождите завершения предыдущего сеанса');out(1)
 label(t)
put(14,13,Host);put(15,13,Port)
const(1,192);obj(0,Queue);init([0,1],Queue,'I');put(0,13,In)
for f in [Q,Control]:
 get(0,13,f);v([0],Queue,'clear')
thread(13,'shell',Work);st(0,'');out(0)
begin('disconnect',js=True)
# Only signal the isolated group created by this activity's live local process.
label('tryGroup')
get(0,15,GroupPid);zero(0,'skip');get(1,15,Local);zero(1,'skip')
static([0],typ('java/lang/Integer'),'parseInt','I',Str);result(2,True)
const(3,1);jump(0x37,0x32,'skip')
v([1],Proc,'isAlive','Z');result(3,True);zero(3,'skip')
emit(0x247b);const(5,9);static([4,5],typ('android/system/Os'),'kill','V','I','I');go('skip')
label('cannotSignal');caught(0)
label('skip');const(0,0);put(0,15,GroupPid)
guard('tryGroup','cannotSignal','cannotSignal')
for j,(f,t,n) in enumerate([(Work,Thr,'interrupt'),(Writer,Thr,'interrupt'),(Local,Proc,'destroy'),(Sock,Socket,'close')]):
 name=str(j);get(0,15,f);zero(0,name+'e');label(name)
 v([0],t,n);go(name+'e');label(name+'c');caught(1);label(name+'e');guard(name,name+'c',name+'c')
ret()
begin('onDestroy',4);v([15],C,'disconnect');get(0,15,W);zero(0,'super');v([0],Web,'destroy');label('super');call(111,[15],Act,'onDestroy');ret()
for cp in [True,False]:
 begin('copy' if cp else 'paste',1,*([Str] if cp else []),r='Z' if cp else Str,js=True)
 label('try');st(0,'clipboard');v([14 if cp else 15,0],Ctx,'getSystemService',Object,Str);result(1);cast(1,Clip)
 if cp:v([1,15],Clip,'setText','V',Char);const(2,1);emit(0x020f)
 else:
  v([1],Clip,'getText',Char);result(2);zero(2,'empty')
  v([2],Object,'toString',Str);result(2);out(2)
 label('catch');caught(1);label('empty')
 if cp:const(2,0);emit(0x020f)
 else:st(0,'');out(0)
 guard('try','catch','catch')
# Explicit component used by Monjaro Tools. Available without a shell connection.
Intent=typ('android/content/Intent')
begin('openEngineering',r=Str,js=True)
label('try');obj(0,Intent);init([0],Intent)
st(1,'com.ecarx.engineeringmodel');st(2,'com.ecarx.engineeringmodel.EngineeringModelMainActivity')
v([0,1,2],Intent,'setClassName',Intent,Str,Str)
const(3,0x10000000);v([0,3],Intent,'addFlags',Intent,'I')
v([15,0],Act,'startActivity','V',Intent)
st(0,'');out(0)
label('catch');caught(1);v([1],Exc,'toString',Str);result(2);out(2)
guard('try','catch','catch')
begin('property',1,'Z',r=Str,js=True)
label('try');static([],Runtime,'getRuntime',Runtime);result(0)
zero(15,'read');st(1,'/system/bin/setprop persist.sys.usb.adb on');v([0,1],Runtime,'exec',Proc,Str);result(2)
v([2],Proc,'waitFor','I');result(3,True);zero(3,'read')
st(4,'!Ошибка setprop, код ');static([3],Str,'valueOf',Str,'I');result(5);join(4,5);out(4)
label('read');st(1,'/system/bin/getprop persist.sys.usb.adb');v([0,1],Runtime,'exec',Proc,Str);result(2)
v([2],Proc,'getInputStream',Stream);result(3);obj(4,ISR);init([4,3],ISR,Stream);obj(5,Buf);init([5,4],Buf,Reader)
v([5],Buf,'readLine',Str);result(6);v([5],Buf,'close');v([2],Proc,'waitFor','I');out(6)
label('catch');caught(1);st(2,'!');v([1],Exc,'toString',Str);result(3);join(2,3);out(2);guard('try','catch','catch')
Permission=F('storagePrompt',Str)
perm='android.permission.WRITE_EXTERNAL_STORAGE'
begin('storageState',r=Str,js=True)
st(0,perm);v([15,0],Ctx,'checkSelfPermission','I',Str);result(1,True);nz(1,'pending')
st(0,'granted');out(0)
label('pending');get(0,15,Permission);out(0)
begin('askStorage',js=True)
st(0,'waiting');put(0,15,Permission)
v([15,15],Act,'runOnUiThread','V',Run);ret()
begin('onRequestPermissionsResult',1,'I','[Ljava/lang/String;','[I')
call(0x6f,[12,13,14,15],Act,'onRequestPermissionsResult','V','I','[Ljava/lang/String;','[I')
const(0,321);jump(0x33,0x0d,'done')
st(1,'closed');put(1,12,Permission);label('done');ret()
begin('saveTranscript',1,Str,Str,r=Str,js=True)
FOS=typ('java/io/FileOutputStream')
label('try')
obj(1,File);init([1,15],File,Str)
v([1],File,'isAbsolute','Z');result(2,True);zero(2,'unavailable')
v([1],File,'isDirectory','Z');result(2,True);nz(2,'writeHere')
v([1],File,'mkdirs','Z');result(2,True);zero(2,'unavailable')
label('writeHere')
st(2,'Monjaro-');st(3,'.txt');static([2,3,1],File,'createTempFile',File,Str,Str,File);result(4)
st(5,'UTF-8');v([14,5],Str,'getBytes',By,Str);result(6)
obj(7,FOS);init([7,4],FOS,File)
label('write');v([7,6],OS,'write','V',By)
label('finish');v([7],OS,'close')
v([4],File,'getAbsolutePath',Str);result(8);out(8)
label('abort');caught(0);v([7],OS,'close');v([4],File,'delete','Z')
label('unavailable');st(0,'');out(0)
label('error');caught(0);st(0,'');out(0)
guard('try','write','error');guard('write','finish','abort');guard('finish','unavailable','error')
begin('interruptLocal',r=Str,js=True)
label('try')
get(0,15,GroupPid);zero(0,'fail');get(1,15,Local);zero(1,'fail')
v([1],Proc,'isAlive','Z');result(2,True);zero(2,'fail')
static([0],typ('java/lang/Integer'),'parseInt','I',Str);result(2,True)
const(3,1);jump(0x37,0x32,'fail')
emit(0x247b);const(5,2);static([4,5],typ('android/system/Os'),'kill','V','I','I')
st(6,'ok');out(6)
label('error');caught(0)
label('fail');st(6,'');out(6)
guard('try','error','error')
begin('run')
static([],Loop,'myLooper',Loop);result(0);static([],Loop,'getMainLooper',Loop);result(1);jump(0x33,0x10,'background')
label('ask')
const(1,1);emit(0x1123,('t',T('[Ljava/lang/String;')));const(2,0);st(3,perm);emit(0x034d,0x0201)
const(2,321);v([15,1,2],Act,'requestPermissions','V','[Ljava/lang/String;','I');ret()
label('askFailed');caught(1);st(2,'closed');put(2,15,Permission);ret()
guard('ask','askFailed','askFailed')
label('background')
static([],Thr,'currentThread',Thr);result(0);v([0],Thr,'getName',Str);result(1);st(2,'send')
v([2,1],Str,'equals','Z',Object);result(3,True);zero(3,'read')
label('write');get(0,15,In);get(1,15,Ch);get(2,15,Local)
label('more');v([0],Queue,'take',Object);result(3);cast(3,Str);st(4,'UTF-8');v([3,4],Str,'getBytes',By,Str);result(5)
zero(1,'localwrite');v([1,5],Channel,'write','V',By);go('more')
label('localwrite');v([2],Proc,'getOutputStream',OS);result(6);v([6,5],OS,'write','V',By);v([6],OS,'flush');go('more')
label('writeerr');caught(0);emit(0x0120,('t',T(typ('java/lang/InterruptedException'))));nz(1,'return');static([],Thr,'currentThread',Thr);result(1);get(2,15,Writer);jump(51,0x21,'return');get(3,15,Control);st(4,'!Запись в консоль прервана');v([3,4],Queue,'offer','Z',Object);v([15],C,'disconnect');label('return');ret()
guard('write','writeerr','writeerr')
label('read');const(0,0)
for f in [Ch,Sock,Local,Writer,GroupPid]:put(0,15,f)
get(0,15,Host);v([0],Str,'length','I');result(1,True);nz(1,'adb')
startLocal="if [ -x /system/bin/setsid ]; then exec /system/bin/setsid /system/bin/sh -c 'echo $$; exec /system/bin/sh'; else echo 0; exec /system/bin/sh; fi"
const(1,3);emit(0x1123,('t',T('[Ljava/lang/String;')))
for ix,arg in enumerate(['/system/bin/sh','-c',startLocal]):
 const(2,ix);st(3,arg);emit(0x034d,0x0201)
obj(4,PB);init([4,1],PB,'[Ljava/lang/String;');const(2,1);v([4,2],PB,'redirectErrorStream',PB,'Z');v([4],PB,'start',Proc);result(5);put(5,15,Local)
isStopped();v([5],Proc,'getInputStream',Stream);result(6);obj(7,ISR);st(1,'UTF-8');init([7,6,1],ISR,Stream,Str)
obj(8,Buf);init([8,7],Buf,Reader)
v([8],Buf,'readLine',Str);result(0);zero(0,'finish');put(0,15,GroupPid)
emit(0x8707)
v([5],Proc,'getOutputStream',OS);result(0);st(1,"trap ':' INT\n")
v([1],Str,'getBytes',By);result(2);v([0,2],OS,'write','V',By);v([0],OS,'flush')
const(2,2048);emit(0x2823,('t',T('[C')));thread(15,'send',Writer);send('+')
isStopped();label('localread');v([7,8],Reader,'read','I','[C');result(3,True);jump(58,3,'finish')
const(4,0);obj(5,Str);init([5,8,4,3],Str,'[C','I','I');st(9,'>');join(9,5);event();go('localread')
label('adb')
for r,name in [(2,'adb.key'),(3,'adb.pub')]:
 st(1,name);v([15,1],Ctx,'getFileStreamPath',File,Str);result(r)
v([2],File,'exists','Z');result(1,True);zero(1,'generate')
v([3],File,'exists','Z');result(1,True);zero(1,'generate')
static([15,2,3],Crypto,'loadAdbKeyPair',Crypto,B64,File,File);result(4);go('dial')
label('generate');static([15],Crypto,'generateAdbKeyPair',Crypto,B64);result(4);v([4,2,3],Crypto,'saveAdbKeyPair','V',File,File)
label('dial');isStopped();get(1,15,Port);static([1],typ('java/lang/Integer'),'parseInt','I',Str);result(1,True)
obj(2,Inet);init([2,0,1],Inet,Str,'I');obj(3,Socket);init([3],Socket);put(3,15,Sock);isStopped()
const(5,6000);v([3,2,5],Socket,'connect','V',SA,'I')
static([3,4],Adb,'create',Adb,Socket,Crypto);result(6);v([6],Adb,'connect');st(1,'shell:');v([6,1],Adb,'open',Channel,Str);result(7);put(7,15,Ch)
isStopped();thread(15,'send',Writer);send('+')
label('adbread');v([7],Channel,'read',By);result(3);zero(3,'finish');v([15,3],C,'encodeToString',Str,By);result(5);st(9,'@');join(9,5);event();go('adbread')
label('err');caught(0);st(1,'!');v([0],Exc,'toString',Str);result(2);join(1,2);get(3,15,Control);v([3,1],Queue,'offer','Z',Object)
label('finish');v([15],C,'disconnect');get(0,15,Control);st(1,'-');v([0,1],Queue,'offer','Z',Object);ret()
guard('read','err','err')
def index(a):return {v:i for i,v in enumerate(a)}
S=index(sorted(strings));Tidx=index(sorted(types))
P=index(sorted(protos));Fidx=index(sorted(fields,key=lambda f:(f[0],f[1],f[2])))
Mi=index(sorted(methods));lookup=dict(s=S,t=Tidx,f=Fidx,m=Mi)
hdr=b'';base=112;maps=[(0,1,0)]
for kind,group,width in [(1,S,4),(2,Tidx,4),(3,P,12),(4,Fidx,8),(5,Mi,8),(6,[C],32)]:
 maps.append((kind,len(group),base));hdr+=I(len(group),base);base+=len(group)*width
d=b''
def off():return base+len(d)
def section(kind,count):
 global d
 d=pad(d);maps.append((kind,count,off()))
section(0x2002,len(S));ids=b''
for s in S:
 ids+=I(off());d+=u(len(s))+s.encode()+b'\0'
ids+=I(*(S[t] for t in Tidx))
interfaces=tuple(sorted([B64,Run]))
tl=sorted({a for _,a in P if a}|{interfaces})
section(0x1001,len(tl));to={}
for a in tl:
 to[a]=off();d+=pad(I(len(a))+H(*(Tidx[x] for x in a)))
for p in P:ids+=I(S[short(p)],Tidx[p[0]],to.get(p[1],0))
for c,n,t in Fidx:ids+=H(Tidx[c],Tidx[t])+I(S[n])
for c,n,p in Mi:ids+=H(Tidx[c],P[p])+I(S[n])
section(0x2004,1);an=off();d+=bytes([1])+u(Tidx[annotation])+u(0)
section(0x1003,1);aset=off();d+=I(1,an)
section(0x2006,1);adir=off();d+=I(0,0,len(visible),0)
for m in sorted(defs):
 if m[1] in visible:d+=I(Mi[m],aset)
section(0x2001,len(defs));co={}
for m in sorted(defs):
 flag,w,lab,fix,tr=defs[m];d=pad(d);co[m]=off()
 for j,target in fix:w[j+1]=lab[target]-j
 words=[lookup[x[0]][x[1]] if isinstance(x,tuple) else x for x in w]
 d+=H(16,1+len(m[2][1]),5,len(tr))+I(0,len(w))+H(*words)
 if tr:
  d=pad(d);handlers=u(len(tr));entries=b''
 for a,e,h in tr:
  entries+=I(lab[a])+H(lab[e]-lab[a],len(handlers));handlers+=u(1)+u(Tidx[Exc])+u(lab[h])
 if tr:d+=entries+handlers
section(0x2000,1)
ids+=I(Tidx[C],1,Tidx[Act],to[interfaces],-1,adir,off(),0)
assert len(ids)==base-112
d+=u(0)+u(len(fields))+u(1)+u(len(defs)-1)
for i in range(len(fields)):d+=u(int(i>0))+u(0x42)
for direct in (True,False):
 last=0
 for m in sorted(defs):
  if (m[1]=='<init>')==direct:
   d+=u(Mi[m]-last)+u(defs[m][0])+u(co[m]);last=Mi[m]
section(0x1000,1);mo=off()
d+=I(len(maps))+b''.join(H(k,0)+I(n,o) for k,n,o in maps)
dex=I(off(),112,0x12345678,0,0,mo)+hdr+I(len(d),base)+ids+d
dex=hashlib.sha1(dex).digest()+dex
dex=b'dex\n035\0'+I(zlib.adler32(dex))+dex
with zipfile.ZipFile('unsigned.apk','w',zipfile.ZIP_DEFLATED) as z:
 z.write('icon.png','res/drawable/icon.png');z.writestr('resources.arsc',icon_table());z.write('classes2.dex');z.write('classes3.dex');z.write('AdbLib.txt','assets/AdbLib.txt');z.write('ui.html','assets/ui.html');z.writestr('classes.dex',dex);z.writestr('AndroidManifest.xml',manifest())
print(len(dex),maps)
