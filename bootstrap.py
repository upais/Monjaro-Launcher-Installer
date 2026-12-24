"""Create the Android 9 offline installer using the Monjaro Tools bridge."""
from pathlib import Path
import hashlib, json, struct, sys, subprocess, zipfile, os, shutil
ROOT=Path(__file__).resolve().parent
work=ROOT/'build'
work.mkdir(exist_ok=True)
src=(ROOT/'base/build.py').read_text()
src=src.replace("pkg='app.monjaro.tools'","pkg='app.monjaro.launcherinstaller'")
src=src.replace("versionCode=20200,versionName='2.2'","versionCode=150,versionName='1.5'")
src=src.replace("label='Monjaro Tools'","label='Monjaro Launcher Installer'")
for perm in ['RECEIVE_BOOT_COMPLETED','FOREGROUND_SERVICE']:
 src=src.replace(" start('uses-permission',name='android.permission."+perm+"');end('uses-permission')\n","")
a=src.index(" start('service',name=")
b=src.index(" data+=node(0x101",a)
src=src[:a]+" end('application','manifest')\n"+src[b:]
src=src.replace("static([14,0],typ('app/monjaro/tools/AutoAdb'),'attach','V',Act,Web)","")
src=src.replace("z.write('classes3.dex');","")
src=src.replace("put(14,13,Host);put(15,13,Port)","st(1,'localhost');put(1,13,Host);st(1,'5555');put(1,13,Port)")
src=src.replace("make(0,Web);put(0,14,W);","make(0,Web);put(0,14,W);num(0,Vw,'setKeepScreenOn',1,'Z');")
(work/'build.py').write_text(src)
for file in ['icon.png','classes2.dex','AdbLib.txt']:
 shutil.copyfile(ROOT/'base'/file,work/file)
def align(z,name,data):
 offset=z.fp.tell()+30+len(name)
 padding=(-(offset+4))%4096
 info=zipfile.ZipInfo(name)
 info.extra=struct.pack('<HH',0xcafe,padding)+bytes(padding)
 z.writestr(info,data,compress_type=zipfile.ZIP_STORED)
 return (offset+4+padding)//4096
data=json.loads((ROOT/'meta.json').read_text())
payload=ROOT/'payload'
def asset(key):
 name,sha=data[key]
 f=payload/name
 buf=f.read_bytes()
 assert hashlib.sha256(buf).hexdigest()==sha, name
 return buf
def fill(z):
 config=[]
 for key,(name,sha) in data.items():
  buf=asset(key)
  start=align(z,'assets/'+name,buf)
  config.append(f'  {key}) target={sha}; offset={start}; length={len(buf)} ;;')
 script=(ROOT/'engine.sh').read_text().replace('@BUILTIN_HASHES@','|'.join(sha for name,sha in data.values())).replace('#PAYLOADS', '\n'.join(config)).encode()
 script+=b'\n'*(-len(script)%4096)
 pos=align(z,'assets/engine.sh',script)
 return dict(offset=pos,count=len(script)//4096,sha=hashlib.sha256(script).hexdigest())
with zipfile.ZipFile(work/'unsigned-installer.apk','w',zipfile.ZIP_DEFLATED) as z:
 engine=fill(z)
 html=(ROOT/'ui.html').read_text().replace('/*ENGINE*/',json.dumps(engine)).replace('/*SUMS*/',json.dumps({k:v[1] for k,v in data.items()}))
 (work/'ui.html').write_text(html)
 subprocess.run([sys.executable,'build.py'],cwd=work,check=True,stdout=subprocess.DEVNULL)
 with zipfile.ZipFile(work/'unsigned.apk') as tmp:
  for name in tmp.namelist():z.writestr(name,tmp.read(name))
print('Built',work/'unsigned-installer.apk',engine)
