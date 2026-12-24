"""Verify payload checksums and the v1 signature of our build using OpenSSL."""
import zipfile, hashlib, base64, subprocess, tempfile
from pathlib import Path
from email.parser import BytesParser
root=Path(__file__).resolve().parent
def check(data,digest):
 assert base64.b64encode(hashlib.sha256(data).digest()).decode()==digest
def fields(s):return BytesParser().parsebytes(s.replace(b'\r\n ',b''))
with zipfile.ZipFile(next((root/'out').glob('*.apk'))) as z:
 assert len(z.namelist())==len(set(z.namelist()))
 manifest=z.read('META-INF/MANIFEST.MF')
 sf=z.read('META-INF/INSTALL.SF')
 blocks=manifest.split(b'\r\n\r\n')[:-1]
 sections=sf.split(b'\r\n\r\n')[:-1]
 check(manifest,fields(sections[0])['SHA-256-Digest-Manifest'])
 check(blocks[0]+b'\r\n\r\n',fields(sections[0])['SHA-256-Digest-Manifest-Main-Attributes'])
 names=set()
 for m,s in zip(blocks[1:],sections[1:],strict=True):
  info=fields(m)
  assert info['Name']==fields(s)['Name']
  check(m+b'\r\n\r\n',fields(s)['SHA-256-Digest'])
  check(z.read(info['Name']),info['SHA-256-Digest'])
  names.add(info['Name'])
 assert names=={n for n in z.namelist() if not n.startswith('META-INF/')}
 with tempfile.TemporaryDirectory() as t:
  Path(t,'sf').write_bytes(sf)
  Path(t,'cert').write_bytes(z.read('META-INF/INSTALL.RSA'))
  subprocess.run(['openssl','cms','-verify','-binary','-inform','DER','-in','cert','-content','sf','-noverify'],cwd=t,check=True,stdout=subprocess.DEVNULL)
print('Verified v1 entries and detached signature. Self-signed certificate.')
