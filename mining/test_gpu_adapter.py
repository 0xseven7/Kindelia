import os,subprocess,tempfile
from pathlib import Path
R=Path(__file__).resolve().parents[1]
subprocess.run(['gcc','-O2','-pthread',str(R/'mining/test_gpu_adapter.c'),'-o',str(R/'build/test-gpu-adapter'),'-lm'],check=True)
with tempfile.TemporaryDirectory(prefix='kindelia-adapter-') as d:
 p=Path(d);w=p/'worker';marker=p/'marker'
 w.write_text('#!/usr/bin/env python3\nimport os,time\nfrom pathlib import Path\np=Path(os.environ["GPU_TEST_MARKER"])\nif p.exists():raise SystemExit(1)\np.write_text("seen")\ntime.sleep(.3)\nprint("0")\n');w.chmod(0o700)
 subprocess.run([str(R/'build/test-gpu-adapter'),str(w),str(marker)],check=True,timeout=10)
