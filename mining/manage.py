"""Windows preparation entry point; uses existing CUDA/MSVC/WSL."""
import argparse,json,os,shutil,subprocess,sys,time
from pathlib import Path
R=Path(__file__).resolve().parents[1]
D=os.environ.get('KINDELIA_WSL_DISTRO','Ubuntu-20.04')
def wpath(p):
 p=Path(p).resolve();return '/mnt/'+p.drive[0].lower()+str(p)[2:].replace('\\','/')
def wsl(script,*args):
 subprocess.run(['wsl','-d',D,'--','python3',wpath(R/'mining'/script),*args],check=True)
def doctor():
 facts={'nvcc':shutil.which('nvcc'),'git':shutil.which('git'),'wsl':shutil.which('wsl'),'distro':D,'gpu_binary':(R/'build/kindelia-gpu.exe').exists(),'node_binary':(R/'build/kindelia-node').exists(),'public_profile_present':(R/'runtime/public/profile.json').exists()}
 q=subprocess.run(['nvidia-smi','--query-gpu=name,memory.total,driver_version,compute_cap','--format=csv,noheader'],capture_output=True,text=True,check=True);facts['gpu']=q.stdout.strip()
 subprocess.run(['wsl','-d',D,'--','gcc','--version'],stdout=subprocess.DEVNULL,check=True)
 print(json.dumps(facts,indent=2));(R/'build').mkdir(exist_ok=True);(R/'build/doctor.json').write_text(json.dumps(facts,indent=2))
 if not all(facts[k] for k in ['nvcc','git','wsl']):raise RuntimeError('missing build prerequisite')
 if '8.6' not in facts['gpu']:raise RuntimeError('default binary targets sm86; adapt architecture and retest for this GPU')
a=argparse.ArgumentParser();a.add_argument('command',choices=['prepare','doctor','build','verify','smoke','init-local','run']);a.add_argument('profile',nargs='?');a.add_argument('--confirm-network');v=a.parse_args()
if v.command=='prepare':
 for command in ['doctor','build','verify','smoke','init-local']:subprocess.run([sys.executable,str(__file__),command],check=True)
 wsl('test_profiles.py');wsl('test_gpu_adapter.py')
elif v.command=='doctor':doctor()
elif v.command=='build':
 subprocess.run(['powershell','-NoProfile','-ExecutionPolicy','Bypass','-File',str(R/'mining/build-gpu.ps1')],check=True);wsl('build-node.py')
elif v.command=='verify':subprocess.run([sys.executable,str(R/'mining/verify.py')],check=True)
elif v.command=='smoke':wsl('smoke.py');wsl('smoke.py','--backend','cpu')
elif v.command=='init-local':
 p=R/'runtime/local/profile.json';p.parent.mkdir(parents=True,exist_ok=True)
 if not p.exists():p.write_text(json.dumps({'kind':'local','start':int(time.time()),'level':21,'http_port':18420,'p2p_port':18421,'data':'runtime/local/chain','wallet':'runtime/local/wallet.key','peers':[]},indent=2))
 wsl('session.py',wpath(p),'--init')
else:
 if not v.profile:raise ValueError('run requires an explicit profile path; no public defaults')
 extra=['--confirm-network',v.confirm_network] if v.confirm_network else []
 try:wsl('session.py',wpath(v.profile),*extra)
 except KeyboardInterrupt:pass
