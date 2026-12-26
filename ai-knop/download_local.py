"""Offer only this signed update over an ephemeral loopback link to the device browser."""
from http.server import HTTPServer,BaseHTTPRequestHandler
from pathlib import Path
import re,subprocess,secrets,time
file=Path(__file__).resolve().with_name('AI-knop.apk')
subprocess.run(['apksigner','verify',str(file)],check=True)
data=file.read_bytes()
info=subprocess.check_output(['aapt','dump','badging',str(file)],stderr=subprocess.DEVNULL,text=True)
match=re.match(r"package: name='nl[.]lokaal[.]aiknop' versionCode='[0-9]+' versionName='([0-9.]+)'",info)
if not match: raise SystemExit('Onbekend installatiebestand.')
filename='AI-knop-'+match.group(1)+'.apk'
output=Path('/storage/emulated/0/Download')/filename
path='/'+secrets.token_urlsafe(24)+'/'+filename
def downloaded():
 try: return output.stat().st_size==len(data)
 except (PermissionError,FileNotFoundError):return False
class D(BaseHTTPRequestHandler):
 def log_message(self,*a): pass
 def do_HEAD(self):
  if self.path!=path:
   self.send_error(404);return False
  self.send_response(200)
  self.send_header('Content-Type','application/vnd.android.package-archive')
  self.send_header('Content-Length',str(len(data)))
  self.send_header('Content-Disposition','attachment; filename="'+filename+'"')
  self.send_header('Cache-Control','no-store')
  self.end_headers();return True
 def do_GET(self):
  if self.do_HEAD():
   self.wfile.write(data);print('APK verzonden',len(data))
   self.server.end=min(self.server.end,time.monotonic()+15)
if not downloaded():
 with HTTPServer(('127.0.0.1',0),D) as s:
  s.timeout=1; s.end=time.monotonic()+60
  r=subprocess.run(['am','start','-f','0x10000000','-a','android.intent.action.VIEW','-p','com.android.chrome','-d',f'http://127.0.0.1:{s.server_port}'+path],capture_output=True,text=True,timeout=10)
  if r.returncode!=0:raise SystemExit('Chrome kon niet worden geopend.')
  print('Kijk in Chrome bij Downloads. De lokale link sluit binnen één minuut.')
  while time.monotonic()<s.end and not downloaded():
   s.handle_request()
if downloaded():print('Klaar. Open in Downloads het bestand '+filename+'.')
else: print('Nog geen bestand gedetecteerd.')
