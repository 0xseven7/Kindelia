"""WSL foreground lifecycle: explicit profile, local wallet, no daemon."""
import argparse,json,os,re,signal,subprocess,time,urllib.request
from pathlib import Path
R=Path(__file__).resolve().parents[1]
def validate(p,ack=None):
 for k in ['kind','start','level','http_port','p2p_port','data','wallet']:
  if k not in p:raise ValueError('missing '+k)
 if p['kind'] not in ['local','public']:raise ValueError('invalid network kind')
 if type(p['start']) is not int or p['start']<=0 or type(p['level']) is not int or not 0<=p['level']<=64:raise ValueError('invalid network id')
 for k in ['http_port','p2p_port']:
  if type(p[k]) is not int or not 1024<=p[k]<=65535:raise ValueError('invalid port')
 for k in ['data','wallet']:
  q=(R/p[k]).resolve()
  if (R/'runtime').resolve() not in q.parents:raise ValueError('runtime path escapes runtime directory')
 for peer in p.get('peers',[]):
  if not re.fullmatch(r'[a-zA-Z0-9.-]+:[0-9]{1,5}',peer) or not 1<=int(peer.rsplit(':',1)[1])<=65535:raise ValueError('invalid peer')
 if p['http_port']==p['p2p_port']:raise ValueError('choose distinct local API and P2P ports')
 if p['kind']=='public':
  if not p.get('peers') or not p.get('launch_verified') or not p.get('source','').startswith('https://github.com/kindelia/Kindelia/') or not p.get('client_commit'):raise ValueError('public mining blocked: verified official launch profile is incomplete')
  if ack!=str(p['start'])+':'+str(p['level']):raise ValueError('public mining requires --confirm-network START:LEVEL')
  head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
  if p['client_commit']!=head:raise ValueError('profile client commit differs from checked out code; revalidate first')
 return p

def run(p,init=False):
 validate(p,p.get('_ack'));net=str(p['start'])+':'+str(p['level'])
 data=R/p['data'];wallet=R/p['wallet'];data.parent.mkdir(parents=True,exist_ok=True);wallet.parent.mkdir(parents=True,exist_ok=True)
 if (data/'net').exists() and (data/'net').read_text().strip()!=net:raise ValueError('data directory belongs to another network')
 env=os.environ.copy();env.pop('KINDELIA_GPU_WORKER',None)
 args=[str(R/'build/kindelia-node'),'node','--dir',str(data),'--net',net,'--http',str(p['http_port']),'--port',str(p['p2p_port'])]
 for peer in p.get('peers',[]):args+=['--peer',peer]
 proc=None
 def stop():
  nonlocal proc
  if proc and proc.poll() is None:os.killpg(proc.pid,signal.SIGTERM);proc.wait(timeout=5)
 try:
  with (wallet.parent/'prepare.log').open('a') as log:
   proc=subprocess.Popen(args,stdout=log,stderr=log,env=env,start_new_session=True)
   for _ in range(100):
    if proc.poll() is not None:raise RuntimeError('node startup failed; see prepare.log (ports may be occupied)')
    try:
     with urllib.request.urlopen('http://127.0.0.1:'+str(p['http_port'])+'/info',timeout=.5) as r:info=json.load(r)
     if info['start']!=p['start'] or info['level']!=p['level']:raise RuntimeError('another node answers on this port')
     break
    except (OSError,TimeoutError):time.sleep(.1)
   else:raise TimeoutError('node did not become ready')
   address=subprocess.check_output([str(R/'build/kindelia-node'),'key',str(wallet),'--node','127.0.0.1:'+str(p['http_port'])],text=True).strip()
  stop()
  if init:print(json.dumps({'kind':p['kind'],'network':net,'address':address,'mining_started':False}));return
  worker=R/'build/kindelia-gpu.exe'
  if not worker.is_file():raise RuntimeError('build GPU worker first')
  env['KINDELIA_GPU_WORKER']=str(worker)
  print('Starting '+p['kind']+' network '+net+'; Ctrl+C stops mining.',flush=True)
  proc=subprocess.Popen(args+['--mine',address,'--threads','1'],env=env,start_new_session=True)
  proc.wait()
  if proc.returncode:raise RuntimeError('mining node exited with '+str(proc.returncode))
 finally:stop()
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('profile');a.add_argument('--init',action='store_true');a.add_argument('--confirm-network');v=a.parse_args()
 p=json.loads(Path(v.profile).read_text());p['_ack']=v.confirm_network
 try:run(p,v.init)
 except KeyboardInterrupt:print('Stopped.')
