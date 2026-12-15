#!/usr/bin/env python3
"""Parallel randomised rip-up search that drives gridroute.py.
Run: lns.py base.kicad_pcb workdir --hours H [--jobs 10] [--maxsec 600]
"""
import argparse, collections, csv, os, random, re, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
PCBDIR = os.path.dirname(HERE)
KIPY = os.path.join(PCBDIR, "tmp_test", "kipylib")
GRIDROUTE = os.path.join(HERE, "gridroute.py")
DRC = os.path.join(HERE, "drc.py")
RUNNER = ("import sys, runpy; sys.path.append(sys.argv[1]); "
          "sys.argv = sys.argv[2:]; runpy.run_path(sys.argv[0], run_name='__main__')")
ES_CONTINUOUS = 0x80000000
ES_SYSTEM_REQUIRED = 0x00000001


def env_for_seed(seed, maxsec=600):
    return {"SEED": str(seed), "ISLAND": "1", "PLATEAU": "1", "RIPPOWER": "1",
            "GRID": "0.05" if seed % 2 else "0.1",
            "NECK": "1" if seed % 3 == 0 else "0",
            "MAXSEC": str(maxsec)}


def count_report(path):
    text = open(path, encoding="utf-8", errors="replace").read()
    return dict(collections.Counter(re.findall(r"^\[(\w+)\]", text, re.M)))


def _opens(counts):
    return counts.get("unconnected_items", 0)


def _legal(counts, base_counts):
    for t, n in counts.items():
        if t == "unconnected_items":
            continue
        if n > base_counts.get(t, 0):
            return False
    return True


def pick(base_counts, cur_counts, candidates, rng):
    """Return the best legal candidate dict, or None to keep cur."""
    legal = [c for c in candidates if _legal(c["counts"], base_counts)]
    if not legal:
        return None
    cur = _opens(cur_counts)
    best = min(_opens(c["counts"]) for c in legal)
    top = [c for c in legal if _opens(c["counts"]) == best]
    if best < cur:
        return top[0]
    if best == cur:
        return rng.choice(top)
    return None


def copy_rules(base_pcb, board):
    src = os.path.splitext(base_pcb)[0]
    dst = os.path.splitext(board)[0]
    for ext in (".kicad_pro", ".kicad_dru"):
        if os.path.exists(src + ext):
            shutil.copyfile(src + ext, dst + ext)


def run_drc(board, report):
    p = subprocess.run([sys.executable, DRC, board, report], capture_output=True, text=True)
    if p.returncode != 0 or not os.path.exists(report):
        return None, (p.stderr or p.stdout or "").strip()[-500:]
    return count_report(report), ""


def changed_types(base_counts, counts):
    keys = sorted(set(base_counts) | set(counts))
    return "; ".join(f"{k}:{base_counts.get(k, 0)}->{counts.get(k, 0)}"
                     for k in keys if base_counts.get(k, 0) != counts.get(k, 0))


def keep_awake(on):
    if sys.platform != "win32":
        return
    try:
        import ctypes
        flags = (ES_CONTINUOUS | ES_SYSTEM_REQUIRED) if on else ES_CONTINUOUS
        ctypes.windll.kernel32.SetThreadExecutionState(ctypes.c_uint(flags))
    except Exception:
        pass


def runner_cmd(in_pcb, drc_txt, out_pcb):
    return [sys.executable, "-c", RUNNER, KIPY, GRIDROUTE, in_pcb, drc_txt, out_pcb]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("base")
    ap.add_argument("workdir")
    ap.add_argument("--hours", type=float, required=True)
    ap.add_argument("--jobs", type=int, default=10)
    ap.add_argument("--maxsec", type=float, default=600)
    a = ap.parse_args(argv)
    base = os.path.abspath(a.base)
    workdir = os.path.abspath(a.workdir)
    os.makedirs(workdir, exist_ok=True)
    cur = os.path.join(workdir, "cur.kicad_pcb")
    stop = os.path.join(workdir, "STOP")
    csv_path = os.path.join(workdir, "lns.csv")

    keep_awake(True)
    try:
        if os.path.exists(cur):
            copy_rules(base, cur)
        else:
            shutil.copyfile(base, cur)
            copy_rules(base, cur)

        base_report = os.path.join(workdir, "base.drc.txt")
        if os.path.exists(base_report):
            base_counts = count_report(base_report)
        else:
            base_counts, err = run_drc(base, base_report)
            if base_counts is None:
                print("base DRC failed:", err, flush=True)
                return 1
        cur_report = os.path.join(workdir, "cur.drc.txt")
        cur_counts, err = run_drc(cur, cur_report)
        if cur_counts is None:
            print("cur DRC failed:", err, flush=True)
            return 1
        cur_opens = _opens(cur_counts)

        new_csv = not os.path.exists(csv_path) or os.path.getsize(csv_path) == 0
        fcsv = open(csv_path, "a", newline="", encoding="utf-8")
        w = csv.writer(fcsv, lineterminator="\n")
        if new_csv:
            w.writerow(["time", "round", "seed", "grid", "opens", "changed_types", "verdict"])
        fcsv.flush()

        end_time = time.time() + a.hours * 3600
        rnd = 1
        prev_files = []
        while True:
            if cur_opens == 0 or os.path.exists(stop) or time.time() >= end_time:
                break
            t_round = time.time()
            infos = []
            for k in range(a.jobs):
                seed = (rnd - 1) * a.jobs + k + 1
                env_add = env_for_seed(seed, a.maxsec)
                tag = f"seed_{seed}"
                out = os.path.join(workdir, tag + ".kicad_pcb")
                rep = os.path.join(workdir, tag + ".drc.txt")
                logp = os.path.join(workdir, tag + ".log")
                copy_rules(base, out)
                env = dict(os.environ)
                env.update(env_add)
                lf = open(logp, "w", encoding="utf-8", errors="replace")
                p = subprocess.Popen(runner_cmd(cur, os.path.join(workdir, tag + ".in.txt"), out),
                                     stdout=lf, stderr=subprocess.STDOUT, env=env, cwd=workdir)
                infos.append({"seed": seed, "grid": env_add["GRID"], "out": out, "report": rep,
                              "log": logp, "p": p, "lf": lf, "start": time.time(), "killed": False})
            deadline = a.maxsec + 600
            while any(i["p"].poll() is None for i in infos):
                now = time.time()
                for i in infos:
                    if i["p"].poll() is None and now - i["start"] > deadline:
                        i["p"].kill()
                        i["killed"] = True
                time.sleep(0.5)
            rows = []
            candidates = []
            for i in infos:
                i["lf"].close()
                rc = i["p"].wait()
                ok = rc == 0 and not i["killed"] and os.path.exists(i["out"])
                if not ok:
                    print(f"seed {i['seed']}: failed rc={rc} killed={i['killed']}", flush=True)
                    rows.append((i, None, None, "failed", ""))
                    continue
                counts, err = run_drc(i["out"], i["report"])
                if counts is None:
                    print(f"seed {i['seed']}: DRC failed: {err}", flush=True)
                    rows.append((i, None, None, "failed", ""))
                    continue
                c = {"seed": i["seed"], "grid": i["grid"], "out": i["out"],
                     "report": i["report"], "counts": counts}
                candidates.append(c)
                rows.append((i, c, counts, None, ""))

            rng = random.Random()
            chosen = pick(base_counts, cur_counts, candidates, rng)
            old_opens = cur_opens
            chosen_verdict = None
            if chosen is not None:
                if _opens(chosen["counts"]) < old_opens:
                    chosen_verdict = "strict"
                    best_pcb = os.path.join(workdir, f"best_{_opens(chosen['counts'])}.kicad_pcb")
                    shutil.copyfile(chosen["out"], best_pcb)
                    copy_rules(base, best_pcb)
                    shutil.copyfile(chosen["report"],
                                    os.path.join(workdir, f"best_{_opens(chosen['counts'])}.drc.txt"))
                    print(f"strict gain: {old_opens} -> {_opens(chosen['counts'])}", flush=True)
                else:
                    chosen_verdict = "plateau"
                shutil.copyfile(chosen["out"], cur)
                copy_rules(base, cur)
                cur_counts = chosen["counts"]
                cur_opens = _opens(cur_counts)

            now_s = time.strftime("%Y-%m-%dT%H:%M:%S")
            legal_n = 0
            for i, c, counts, verdict, changed in rows:
                if c is None:
                    w.writerow([now_s, rnd, i["seed"], i["grid"], "", "", verdict or "failed"])
                    continue
                ch = changed_types(base_counts, counts)
                if c is chosen:
                    v = chosen_verdict
                elif not _legal(counts, base_counts):
                    v = "illegal"
                else:
                    v = "legal"
                if _legal(counts, base_counts):
                    legal_n += 1
                w.writerow([now_s, rnd, i["seed"], i["grid"], _opens(counts), ch, v])
            fcsv.flush()

            legal_cands = [c for c in candidates if _legal(c["counts"], base_counts)]
            best_line = min((_opens(c["counts"]) for c in legal_cands), default=cur_opens)
            total = len(candidates)
            print(f"round {rnd}: best {best_line}, cur {cur_opens}, legal {legal_n}/{total}, "
                  f"{int(time.time() - t_round)} s", flush=True)

            for path in prev_files:
                for ext in ("", ".kicad_pro", ".kicad_dru", ".kicad_prl"):
                    try:
                        if os.path.exists(path + ext):
                            os.remove(path + ext)
                    except OSError:
                        pass
            prev_files = [i["out"] for i in infos]
            rnd += 1
        fcsv.close()
        return 0
    finally:
        keep_awake(False)


if __name__ == "__main__":
    sys.exit(main())
