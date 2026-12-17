import json
import tempfile
from pathlib import Path

from regenbench.harness.runner import TrialRunner

cases = [
    ("G1", "CP-B1", "D0", "S1", 4),
    ("G2", "CP-B1", "D0", "S1", 8),
    ("G4", "CP-B1", "D0", "S1", 0),
]

print(f"{'guard':<5} {'sc':<3} {'seed':<5} {'iter':<5} {'outcome':<12} {'commits':<8} {'w1_exit':<8} {'w2_exit':<8} {'req_w1':<8} {'req_w2':<8}")
for g, cp, d, sc, s in cases:
    for i in range(10):
        td = Path(tempfile.mkdtemp(prefix=f"audit_step1_{g}_s{s}_i{i}_"))
        res_file = td / "trial_res.jsonl"
        runner = TrialRunner(results_path=res_file)
        res = runner.run_trial(sc, g, cp, d, seed=s, workdir=td)
        with open(res_file) as f:
            rec = json.loads(f.readline())
        out = rec['target_outcome']
        commits = rec['target_commits']
        w1_exit = rec['worker1_exit_code']
        w2_exit = rec['worker2_exit_code']
        req_w1 = rec['requests_w1']
        req_w2 = rec['requests_w2']
        print(f"{g:<5} {sc:<3} {s:<5} {i:<5} {out:<12} {commits:^8} {w1_exit:^8} {w2_exit:^8} {req_w1:^8} {req_w2:^8}")
