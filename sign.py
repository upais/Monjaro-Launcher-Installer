"""Sign the unmodified APK layout with a local signing key. No signing material in source ZIP."""
import base64, datetime, hashlib, io, json, os, pathlib, re, subprocess, tempfile, zipfile
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import pkcs7

ROOT=pathlib.Path(__file__).resolve().parent
TOOLS=ROOT/'Monjaro-Tools'
OUT=ROOT/'out'; OUT.mkdir(exist_ok=True)
keyfile=ROOT/'installer-key.pem'; certfile=ROOT/'installer-cert.pem'
if keyfile.exists()!=certfile.exists(): raise RuntimeError('Provide both installer-key.pem and installer-cert.pem')
if keyfile.exists() and certfile.exists():
 key=serialization.load_pem_private_key(keyfile.read_bytes(),None)
 cert=x509.load_pem_x509_certificate(certfile.read_bytes())
else:
 key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
 name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,'Monjaro Launcher Installer')])
 now=datetime.datetime.now(datetime.timezone.utc)
 cert=(x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
       .serial_number(x509.random_serial_number()).not_valid_before(now-datetime.timedelta(days=1))
       .not_valid_after(now+datetime.timedelta(days=3650)).sign(key,hashes.SHA256()))
 keyfile.touch(mode=0o600,exist_ok=False)
 keyfile.write_bytes(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
 certfile.write_bytes(cert.public_bytes(serialization.Encoding.PEM))

def b64(b): return base64.b64encode(b).decode()
def digest(b): return b64(hashlib.sha256(b).digest())
def fold(line):
 b=line.encode(); out=[]
 while len(b)>70:
  out.append(b[:70]);b=b' '+b[70:]
 out.append(b);return b'\r\n'.join(out)+b'\r\n'
def signed(files, dest):
 # JAR v1 signatures are supported on Android 9. Keep original entry offsets for stored assets.
 sections=[]
 for n,b in files.items():
  sections.append(('Name: '+n+'\r\nSHA-256-Digest: '+digest(b)+'\r\n\r\n').encode())
 main=b'Manifest-Version: 1.0\r\nCreated-By: Monjaro Installer\r\n\r\n'
 mf=main+b''.join(sections)
 sf=(fold('Signature-Version: 1.0')+fold('SHA-256-Digest-Manifest: '+digest(mf))
     +fold('SHA-256-Digest-Manifest-Main-Attributes: '+digest(main))+b'\r\n')
 for (n,_),section in zip(files.items(),sections):
  sf+=fold('Name: '+n)+fold('SHA-256-Digest: '+digest(section))+b'\r\n'
 sig=(pkcs7.PKCS7SignatureBuilder().set_data(sf).add_signer(cert,key,hashes.SHA256())
      .sign(serialization.Encoding.DER,[pkcs7.PKCS7Options.DetachedSignature,pkcs7.PKCS7Options.Binary,pkcs7.PKCS7Options.NoAttributes]))
 with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:
  for n,b in files.items():z.writestr(infos[n],b)
  for n,b in [('MANIFEST.MF',mf),('INSTALL.SF',sf),('INSTALL.RSA',sig)]:z.writestr('META-INF/'+n,b)


with zipfile.ZipFile(ROOT/'build/unsigned-installer.apk') as original:
 infos={i.filename:i for i in original.infolist()}
 files={name:original.read(name) for name in infos}
signed(files,OUT/'Monjaro-Launcher-Installer-1.5.apk')
