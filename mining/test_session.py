import subprocess,signal,time,urllib.request,json
from pathlib import Path
R=Path(__file__).resolve().parents[1];log=R/'build/session-run.log'
with log.open('w') as f:
 p=subprocess.Popen(['python3',str(R/'mining/session.py'),str(R/'runtime/local/profile.json')],stdout=f,stderr=f,start_new_session=True)
 try:
  until=time.time()+15
  while time.time()<until:
   if p.poll() is not None:raise RuntimeError(log.read_text())
   if log.read_text().count('block ')>=3:break
   time.sleep(.1)
  else:raise TimeoutError('session did not mine 3 blocks')
 finally:
  if p.poll() is None:p.send_signal(signal.SIGINT)
  p.wait(timeout=10)
assert p.returncode==0,(p.returncode,log.read_text())
try:
 urllib.request.urlopen('http://127.0.0.1:18420/info',timeout=.5)
except OSError:pass
else:raise AssertionError('session left its node running')
print('foreground launcher mined 3 local blocks and stopped its node on SIGINT')
