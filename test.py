"""Exercise the packaged engine in a disposable fixture with simulated Android commands."""
import hashlib, json, os, re, shutil, subprocess, tempfile, zipfile
from pathlib import Path
root=Path(__file__).resolve().parent
apk=next((root/'out').glob('*.apk'))
def digest(b):return hashlib.sha256(b).hexdigest()
with zipfile.ZipFile(apk) as z:
 assert z.testzip() is None
 html=z.read('assets/ui.html').decode()
 meta=json.loads(re.search('const engine=(.*?);',html)[1])
 script=z.read('assets/engine.sh')
 with apk.open('rb') as fp:
  fp.seek(4096*meta['offset'])
  assert digest(script)==meta['sha'] and fp.read(4096*meta['count'])==script
 for k,(name,sha) in json.loads((root/'meta.json').read_text()).items():
  assert digest(z.read('assets/'+name))==sha
 print('APK assets and engine layout OK',flush=True)
def simulate(data,encars=False):
 with tempfile.TemporaryDirectory() as t:
  base=Path(t)
  for sub in ['system/priv-app/oneOS_Launcher3','data/local','data/app/com.android.launcher3-Abcd==','sdcard','bin']:
   (base/sub).mkdir(parents=True)
  system=base/'system/priv-app/oneOS_Launcher3/oneOS_Launcher3.apk'
  upd=base/'data/app/com.android.launcher3-Abcd==/base.apk'
  public=base/'sdcard/Download/backup_launcher/Launcher3_backup.apk'
  store=base/'data/local/monjaro-launcher-installer'
  system.write_bytes(b'base test')
  if data:upd.write_bytes(b'update test')
  def boot(n): (base/'boot').write_text(str(n)+'\n')
  boot(1)
  (base/'mounts').write_text('/dev/root / ext4 ro,seclabel 0 0\n')
  src=script.decode()
  for a,b in [('/proc/mounts','/mounts'),('/proc/sys/kernel/random/boot_id','/boot'),('/sdcard','/sdcard'),('/data/','/data/'),('/system/priv-app','/system/priv-app')]:
   src=src.replace(a,t+b)
  mock="""
id(){ echo 0; }
getprop(){ case "$1" in ro.product.device) echo kx11_high;; ro.build.version.sdk) echo 28;; *) echo true;; esac; }
stat(){ case "$2" in %u) echo 0;; %u:%g:%a) echo 0:0:644;; *) /usr/bin/stat "$@";; esac; }
mount(){ if [ "$2" = remount,ro ] && [ -e busy ]; then return 1; fi; case "$2" in remount,ro) echo '/dev/root / ext4 ro,seclabel 0 0' >mounts;; remount,rw) echo '/dev/root / ext4 rw,seclabel 0 0' >mounts;; *) return 1;; esac; }
sync(){ if [ -e "fail-$syncstage" ]; then return 7; fi; return 0; }
restorecon(){ if [ -f failrestore ] && [ "$1" = "$system" ]; then return 1; fi; return 0; }
chown(){ :; }
ls(){ echo 'u:object_r:system_file:s0'; }
dumpsys(){ echo 'flags=[ SYSTEM UPDATED_SYSTEM_APP ]'; }
pm(){
 case "$1" in
 path) if [ -e "$UPDATE" ]; then echo "package:$UPDATE"; else echo "package:$system"; fi;;
 clear) [ "$*" = 'clear --user 0 com.android.launcher3' ] || return 1; touch cleared;;
 uninstall) if [ -e failpm ]; then return 1; fi; rm "$UPDATE";;
 install) grep -q ' ext4 ro,' mounts || return 99; if [ -f reject ]; then echo INSTALL_FAILED_UPDATE_INCOMPATIBLE; return 1; fi; cat > "$UPDATE";;
 *) return 1;; esac
}
"""
  (base/'engine').write_text(mock+src)
  def run(action,ok=True):
   r=subprocess.run(['/bin/sh','engine',action,str(apk)],cwd=t,env=dict(os.environ,UPDATE=str(upd)),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
   print(data,action,r.returncode,flush=True)
   assert (r.returncode==0)==ok,r.stdout
   assert ('DONE' in r.stdout)==ok,r.stdout
   if not ok: assert "REBOOT " not in r.stdout,r.stdout
   if (base/"busy").exists():return r.stdout
   assert ' ext4 ro,' in (base/'mounts').read_text()
   return r.stdout
  if encars:
   run('original')
   saved=public.read_bytes()
   base_hash=digest(system.read_bytes())
   upd.write_bytes(b'EN CARS')
   run('backup',False)
   boot(2)
   marker=store/'pending'
   real=marker.read_text()
   for wrong in [real.replace(base_hash,'0'*64), real.replace('verify','update')]:
    assert wrong!=real
    marker.write_text(wrong)
    run('backup',False)
    assert marker.exists() and public.read_bytes()==saved
   marker.write_text(real)
   assert 'BASE_OK' in run('check') and not marker.exists()
   assert public.read_bytes()==saved
   marker.write_text(real)
   output=run('backup')
   assert 'BASE_OK' in output and 'BACKUP ' in output and ' DATA ' in output and 'SYNC final rc=0' in output
   assert 'SWAP' not in output and 'UNINSTALL' not in output
   assert public.read_bytes()==upd.read_bytes()==b'EN CARS'
   assert (store/'main/system').read_bytes()==system.read_bytes()
   assert 'COPY DATA' in run('check')
   run('v2');boot(3)
   assert 'BUILTIN ' in run('backup')
   assert public.read_bytes()==b'EN CARS'
   assert digest((store/'main/system').read_bytes())==base_hash
   output=run('restore')
   assert output.index('RO Подтверждён')<output.index('UPDATE Установка')<output.index('RESTORED')<output.index('SYNC final rc=0')<output.index('HASH_OK')
   assert 'CONTINUE' not in output and 'REBOOT ' in output
   assert upd.read_bytes()==b'EN CARS'
   boot(4)
   assert 'PAIR_OK' in run('check') and not marker.exists()
   run('v2');boot(5)
   (base/'reject').touch()
   result=run('restore')
   assert 'PARTIAL' in result and 'RESTORED' not in result and 'CONTINUE' in result
   run('cancel_restore',False)
   boot(6)
   assert 'RESUME' in run('check') and 'RESUME' in run('v2')
   assert 'CANCELLED' in run('cancel_restore') and not marker.exists()
   assert digest(system.read_bytes())==base_hash and public.read_bytes()==b'EN CARS'
   run('v2');boot(7)
   assert 'PARTIAL' in run('restore');boot(8)
   (base/'reject').unlink()
   assert 'RESUME' in run('check')
   assert 'RESTORED' in run('restore')
   assert upd.read_bytes()==b'EN CARS' and digest(system.read_bytes())==base_hash
   print('PASS EN CARS backup and restore')
   return
  run('check')
  if data:
   run('backup')
   (base/'failpm').touch()
   run('v2',False)
   assert system.read_bytes()==b'base test' and upd.exists()
   (base/'failpm').unlink()
  if data:
   (base/'busy').touch()
   msg=run('v2',False)
   assert 'SYNC final rc=0' in msg and 'RO_ATTEMPT 3' in msg
   (base/'busy').unlink()
   (base/'mounts').write_text('/dev/root / ext4 ro,seclabel 0 0\n')
  else:
   (base/'fail-final').touch()
   assert 'SYNC final rc=7' in run('v2',False)
   (base/'fail-final').unlink()
  assert not upd.exists()
  assert public.read_bytes()==(b'update test' if data else b'base test')
  assert 'REBOOT Подождите 1 минуту, затем перезагрузите Android' in run('check')
  run('v1',False)
  boot(2)
  assert 'SYSTEM_OK' in run('check')
  assert 'BUILTIN ' in run('backup')
  (base/'failrestore').touch()
  before=digest(system.read_bytes())
  run('v1',False)
  assert digest(system.read_bytes())==before
  (base/'failrestore').unlink()
  output=run('v1')
  assert 'REBOOT Подождите 1 минуту, затем перезагрузите Android' in output
  assert output.index('SYNC post_swap rc=0')<output.index('SYNC pre_ro rc=0')<output.index('RO Подтверждён')<output.index('SYNC final rc=0')<output.index('HASH_OK')<output.index('REBOOT ')
  boot(3)
  assert 'BUILTIN ' in run('backup')
  run('original');boot(4)
  assert 'BUILTIN ' in run('backup')
  assert public.read_bytes()==(b'update test' if data else b'base test')
  original=public.read_bytes()
  public.write_bytes(b'bad')
  prev=digest(system.read_bytes())
  run('restore',False)
  assert digest(system.read_bytes())==prev
  public.write_bytes(original)
  output=run('restore');boot(5)
  assert system.read_bytes()==b'base test'
  if not data: assert 'UPDATE Установка' not in output and 'CONTINUE' not in output and not upd.exists()
  if data:
   assert 'RESTORED' in output and 'CONTINUE' not in output
   assert 'PAIR_OK' in run('check')
   assert upd.read_bytes()==b'update test'
  run('check')
  run('backup')
  assert public.read_bytes()==original
  run('clear')
  assert (base/'cleared').exists()
  (upd if data else system).write_bytes(b'changed')
  run('backup')
  assert public.read_bytes()==b'changed' and len(list(public.parent.iterdir()))==1
  assert not list(store.glob('previous*')) and not list(store.glob('rescue*'))
  legacy=base/'sdcard/backup/Launcher3_backup.apk'
  legacy.parent.mkdir(exist_ok=True)
  public.rename(legacy)
  run('check')
  assert public.read_bytes()==legacy.read_bytes()
  legacy.unlink()
  shutil.rmtree(public.parent)
  assert 'COPY_MISSING' in run('check')
  assert 'не найдена' in run('restore',False) and not public.exists()
  assert (store/'main/meta').exists()
  (upd if data else system).write_bytes(b'current')
  result=run('original')
  assert result.index('SYNC backup rc=0') < result.index('BACKUP ') < result.index('SWAP ')
  assert public.read_bytes()==b'current'
  boot(6)
  public.write_bytes(b'unverified')
  assert 'Не удалось проверить сохранённую копию' in run('v1',False)
  assert public.read_bytes()==b'unverified'
  public.unlink()
  result=run('v1')
  assert 'BACKUP ' not in result and 'CHECKPOINT ' in result and not public.exists()
  boot(7)
  assert 'BUILTIN ' in run('backup') and not public.exists()
  if data:
   shutil.copyfile(system,upd)
   assert 'BUILTIN ' in run('backup') and not public.exists()
   upd.write_bytes(b'EN CARS')
   assert 'BACKUP ' in run('v2')
   assert public.read_bytes()==b'EN CARS'
  else:
   assert 'BACKUP ' not in run('v2') and not public.exists()
  print('PASS',data,flush=True)
simulate(False,True)
simulate(False)
simulate(True)
