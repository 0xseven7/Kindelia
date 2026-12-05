import subprocess,hashlib,random,json,time
from pathlib import Path
R=Path(__file__).resolve().parents[1];exe=str(R/'build/kindelia-gpu.exe');r=random.Random(1959);total=0
for e in [-1024,-64,-12,-10,-9,-8,-1,0,1,10,21,64,128,255,256,1024]:
 core=r.randbytes(32);m=r.randrange(1024,2048);start=r.randrange(2**64-257)
 p=subprocess.run([exe,'--hashes',core.hex(),str(m),str(e),str(start),'257','0'],capture_output=True,text=True,check=True)
 for line in p.stdout.splitlines():
  n,h,ok=line.split();expected=hashlib.sha3_256(core+int(n).to_bytes(8,'little')).digest();assert expected.hex()==h
  valid=int.from_bytes(expected,'little')*(m<<e)<2**256 if e>=0 else int.from_bytes(expected,'little')*max(1,m>>(-e))<2**256
  assert int(ok)==valid,(e,line);total+=1
# Nonce 0 and UINT64_MAX, easy found and guaranteed impossible target.
for n in [0,2**64-1]:
 p=subprocess.run([exe,'--scan','00'*32,'1024','-10',str(n),'1','0'],capture_output=True,text=True,check=True);assert p.stdout.strip()==str(n)
p=subprocess.run([exe,'--scan','00'*32,'1024','256','0','4096','0'],capture_output=True,text=True,check=True);assert p.stdout.strip()=='none'
p=subprocess.run([exe,'--scan','00'*32,'1024','24','0',str(2**22),'0'],capture_output=True,text=True,check=True)
print(json.dumps({'vectors_verified':total,'benchmark':p.stderr.strip(),'nonce':p.stdout.strip()},indent=2))
(R/'build/verification.json').write_text(json.dumps({'vectors_verified':total,'benchmark':p.stderr.strip(),'nonce':p.stdout.strip()},indent=2))
