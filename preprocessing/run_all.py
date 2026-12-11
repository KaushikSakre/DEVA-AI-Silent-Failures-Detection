"""Run every dataset pipeline in order, logging wall time. Usage: PYTHONUTF8=1 python run_all.py"""
import subprocess, sys, time, os, json
S = ["prep_kramabench", "prep_dacode", "prep_dabstep", "prep_infiagent_dabench", "prep_autoval_flights", "prep_autoval_fbposts", "prep_uci_online_retail", "prep_autoval_drug_reviews", "prep_mast_data"]
here = os.path.dirname(os.path.abspath(__file__)); res = {}
for s in S:
    t = time.time(); r = subprocess.run([sys.executable, os.path.join(here, s + ".py")], cwd=here, env={**os.environ, "PYTHONUTF8": "1", "PYTHONPATH": here}, capture_output=True, text=True)
    res[s] = {"returncode": r.returncode, "seconds": round(time.time() - t, 1)}; print(s, res[s])
    if r.returncode: print(r.stderr[-1500:])
json.dump(res, open(os.path.join(here, "..", "experiments", "logs", "run_all_summary.json"), "w"), indent=1)
