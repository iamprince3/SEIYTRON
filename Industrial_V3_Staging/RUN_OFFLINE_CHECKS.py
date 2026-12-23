"""Run all staged Python and Node tests; save consolidated real evidence."""
from __future__ import annotations
import re,sys,subprocess,time,shutil,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
groups=[
 ("Core + gateway + report + cross-module + integration scripts", [sys.executable,"-m","unittest","discover","-s","tests","-v"],"python"),
 ("MES planning and maintenance",[sys.executable,"-m","unittest","discover","-s","addons/mes/tests","-v"],"python"),
 ("Analytics and model readiness",[sys.executable,"-m","unittest","discover","-s","addons/analytics/tests","-v"],"python"),
 ("Read-only operations UI",["node","--test","addons/ui/tests/dashboard.test.js"],"node"),
 ("Three.js optional visual layer",["node","--test","addons/twin3d/twin3d.test.mjs"],"node"),
]
transcripts=[];results=[];t0=time.monotonic()
for label,cmd,kind in groups:
 if kind=="node" and not shutil.which("node"):
  results.append({"group":label,"status":"NOT_RUN","reason":"Node unavailable","executed":0,"passed":0});continue
 t=time.monotonic()
 p=subprocess.run(cmd,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding="utf-8",errors="replace")
 output=p.stdout
 if kind=="python":
  matches=re.findall(r"Ran (\d+) tests?",output);n=int(matches[-1]) if matches else 0
  sk=re.search(r"skipped=(\d+)",output);skipped=int(sk.group(1)) if sk else 0
  passed=n-skipped if p.returncode==0 and n else 0
 else:
  matches=re.findall(r"(?m)^\s*[#ℹ]?\s*tests\s+(\d+)",output);n=int(matches[-1]) if matches else 0
  m=re.findall(r"(?m)^\s*[#ℹ]?\s*pass\s+(\d+)",output);passed=int(m[-1]) if m else 0
 result={"group":label,"status":"PASS" if p.returncode==0 and n and passed==n else "FAIL_OR_INCOMPLETE","executed":n,"passed":passed,"seconds":round(time.monotonic()-t,3),"exit_code":p.returncode}
 results.append(result);transcripts.append(f"\n### {label}\n{output}")
summary={"groups":results,"executed":sum(x['executed'] for x in results),"passed":sum(x['passed'] for x in results),"wall_seconds":round(time.monotonic()-t0,3),
         "qualification":"Offline tests, synthetic fixture plus earlier historical trace; no live Windows PLC/webGL tests."}
(ROOT/"COMBINED_TEST_RESULTS.txt").write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n"+"\n".join(transcripts),encoding="utf-8")
(ROOT/"COMBINED_TEST_SUMMARY.json").write_text(json.dumps(summary,indent=2),encoding="utf-8")
print(json.dumps(summary,indent=2))
sys.exit(0 if all(x["status"]=="PASS" for x in results) else 1)
