import subprocess,time,json,os,signal,urllib.request,argparse
a=argparse.ArgumentParser();a.add_argument("--backend",choices=["gpu","cpu"],default="gpu");backend=a.parse_args().backend
from pathlib import Path
R=Path(__file__).resolve().parents[1]; D=R/'build'/('smoke-'+str(int(time.time())));D.mkdir()
NET=str(int(time.time()))+':18'
env=os.environ.copy();env.pop('KINDELIA_GPU_WORKER',None)
if backend=='gpu':env['KINDELIA_GPU_WORKER']=str(R/'build/kindelia-gpu.exe')
def info():
 with urllib.request.urlopen('http://127.0.0.1:18420/info',timeout=1) as r:return json.load(r)
def start(mine=None):
 log=(D/('mining.log' if mine else 'startup.log')).open('w')
 args=[str(R/'build/kindelia-node'),'node','--dir',str(D/'chain'),'--net',NET,'--http','18420','--port','18421']
 if mine:args+=['--mine',mine,'--threads','1']
 p=subprocess.Popen(args,stdout=log,stderr=log,env=env,start_new_session=True)
 try:
  for _ in range(100):
   if p.poll() is not None:raise RuntimeError('node exited: '+str(D))
   try:return p,log,info()
   except Exception:time.sleep(.1)
  raise TimeoutError('startup')
 except:
  if p.poll() is None:os.killpg(p.pid,signal.SIGTERM)
  p.wait();log.close();raise
def stop(p,l):
 os.killpg(p.pid,signal.SIGTERM);p.wait(timeout=5);l.close()
p,l,initial=start()
try:
 addr=subprocess.check_output([str(R/'build/kindelia-node'),'key',str(D/'wallet.key'),'--node','127.0.0.1:18420'],text=True).strip()
finally:stop(p,l)
p,l,initial=start(addr)
try:
 deadline=time.time()+15
 while time.time()<deadline:
  time.sleep(.2)
  if (D/'mining.log').read_text().count('block ')>=3:break
 final=info()
finally:stop(p,l)
assert ('device=NVIDIA' in (D/'mining.log').read_text())==(backend=='gpu'),'wrong mining backend'
blocks=[x for x in (D/'mining.log').read_text().splitlines() if x.startswith('block ')]
assert len(blocks)>=3,(blocks,(D/'mining.log').read_text())
stocklog=(D/'stock-replay.log').open('w')
stock=subprocess.Popen([str(R/'build/kindelia-stock'),'node','--dir',str(D/'chain'),'--http','18420','--port','18421'],stdout=stocklog,stderr=stocklog,start_new_session=True)
try:
 for _ in range(100):
  try:
   replay=info();break
  except Exception:time.sleep(.1)
 else:raise TimeoutError('stock replay startup')
 assert replay['blocks']==final['blocks'] and replay['best']['hash']==final['best']['hash']
finally:stop(stock,stocklog)
report={'backend':backend,'stock_replay_verified':True,'accepted_blocks':len(blocks),'info':final,'log':str(D/'mining.log'),'mining_stopped':True}
(R/('build/smoke-'+backend+'.json')).write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
