from pathlib import Path
import shutil,subprocess
R=Path(__file__).resolve().parents[1];B=R/'build';B.mkdir(exist_ok=True)
S=B/'stock';shutil.copytree(R/'clang',S,dirs_exist_ok=True)
for name in ['node.c','kindelia.c']:
 p=subprocess.run(['git','show','32248ddcaccfae9bf53951846a4633050ea6b550:clang/'+name],cwd=R,capture_output=True,check=True)
 (S/name).write_bytes(p.stdout)
for source,target in [(R/'clang/kindelia.c',B/'kindelia-node'),(S/'kindelia.c',B/'kindelia-stock')]:subprocess.run(['gcc','-O2','-pthread',str(source),'-o',str(target),'-lm'],check=True)
