"""
Script tu dong tai hien loi Flaky Test tu file data/benchmark_od_aw.csv.
- Tu dong phat hien thu muc goc (khong hardcode duong dan) -> chay duoc tren moi may.
- Tu dong chon dung phien ban JDK (8 / 11 / 17 / 21) trong Eclipse Adoptium.
- Tu dong xuat/doc Classpath cho OrderedJUnit4Runner.
- Ghi file log co PHAN TIEU DE CHUAN (TEST_ID, POLLUTER, VICTIM, ISOLATION_RESULT, REPRO_RESULT)
  va file JSON tom tat ket qua vao logs/repro/.

Cach dung (chay tu thu muc goc thesis_baseline/):
    python scripts/reproduce_benchmark.py --test-id OD_01
    python scripts/reproduce_benchmark.py --all
    python scripts/reproduce_benchmark.py --all --iso-runs 5 --repro-runs 5
"""

import argparse
import csv
import ctypes
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

BASE_DIR = Path(__file__).resolve().parent.parent
BENCHMARK_CSV = BASE_DIR / "data" / "benchmark_od_aw.csv"
REPOS_DIR = BASE_DIR / "repos"
SCRIPTS_DIR = BASE_DIR / "scripts"
LOGS_DIR = BASE_DIR / "logs" / "repro"
ADOPTIUM_ROOT = Path(r"C:\Program Files\Eclipse Adoptium")


def find_jdk_home(version: str) -> Path:
    """Tim thu muc Temurin JDK tuong ung voi phien ban (8, 11, 17, 21)."""
    ver = str(version).strip()
    if ADOPTIUM_ROOT.exists():
        matches = sorted(
            [p for p in ADOPTIUM_ROOT.iterdir() if p.is_dir() and p.name.startswith(f"jdk-{ver}.")],
            reverse=True,
        )
        if matches:
            return matches[0]
    env_home = os.environ.get("JAVA_HOME")
    if env_home and Path(env_home).exists():
        return Path(env_home)
    raise FileNotFoundError(
        f"Khong tim thay Temurin JDK {ver} trong {ADOPTIUM_ROOT} va khong co JAVA_HOME hop le."
    )


def build_env_for_jdk(jdk_home: Path) -> Dict[str, str]:
    """Tao bien moi truong voi JAVA_HOME va PATH tro ve dung phien ban JDK."""
    env = os.environ.copy()
    env["JAVA_HOME"] = str(jdk_home)
    old_path = env.get("PATH", "")
    parts = [p for p in old_path.split(os.pathsep) if p and not p.startswith(str(ADOPTIUM_ROOT))]
    env["PATH"] = f"{jdk_home / 'bin'}{os.pathsep}" + os.pathsep.join(parts)
    return env


def run_cmd(cmd: List[str], cwd: Path, env: Dict[str, str], timeout: int = 180) -> Tuple[int, str, float]:
    """Chay 1 lenh con va tra ve (exit_code, combined_output, elapsed_sec)."""
    t0 = time.perf_counter()
    proc = subprocess.run(
        cmd,
        cwd=str(cwd),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    elapsed = round(time.perf_counter() - t0, 3)
    return proc.returncode, proc.stdout, elapsed


def resolve_classpath(repo_dir: Path, module_path: str, env: Dict[str, str]) -> str:
    """
    Lay Classpath cho OrderedJUnit4Runner theo thu tu uu tien:
    1. File target/cp.txt (neu da sinh san boi maven-dependency-plugin).
    2. Thu chay `mvn -q dependency:build-classpath -Dmdep.outputFile=target/cp.txt`.
    3. Fallback offline: quet cac JAR pho bien trong ~/.m2/repository.
    """
    mod_dir = repo_dir if module_path in ("", ".") else (repo_dir / module_path)
    cp_file = mod_dir / "target" / "cp.txt"

    if not cp_file.exists():
        mvn_cmd = ["mvn.cmd" if os.name == "nt" else "mvn", "-q", "dependency:build-classpath", "-Dmdep.outputFile=target/cp.txt"]
        try:
            code, _, _ = run_cmd(mvn_cmd, cwd=mod_dir, env=env, timeout=120)
            if code != 0 and cp_file.exists():
                cp_file.unlink()
        except Exception:
            pass

    if cp_file.exists():
        deps_cp = cp_file.read_text(encoding="utf-8", errors="replace").strip()
    else:
        m2_repo = Path.home() / ".m2" / "repository"
        jar_pattern = re.compile(r"(junit|hamcrest|jmock|objenesis|cglib|asm|mockito|slf4j|log4j)", re.IGNORECASE)
        jars = [str(p) for p in m2_repo.rglob("*.jar") if jar_pattern.search(str(p))]
        deps_cp = os.pathsep.join(jars)

    entries = [
        str(mod_dir / "target" / "test-classes"),
        str(mod_dir / "target" / "classes"),
        str(SCRIPTS_DIR),
    ]
    if deps_cp:
        entries.append(deps_cp)
    return os.pathsep.join(entries)


def verify_checkout(repo_dir: Path, expected_sha: str, env: Dict[str, str]) -> str:
    """Kiem tra repo dang dung dung SHA Detected."""
    code, out, _ = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=env, timeout=30)
    current_sha = out.strip()
    if code == 0 and current_sha != expected_sha:
        print(f"  [WARN] Repo {repo_dir.name} dang o SHA {current_sha[:10]}, khac SHA Detected {expected_sha[:10]}")
    return current_sha


def run_od_victim(row: Dict[str, str], iso_runs: int, repro_runs: int) -> Dict:
    """Tai hien loi cho nhom OD-Victim: Isolation PASS + (Polluter -> Victim) FAIL."""
    test_id = row["test_id"].strip()
    project = row["project_name"].strip()
    sha = row["sha_detected"].strip()
    module_path = row.get("module_path", ".").strip() or "."
    jdk_ver = row["jdk_version"].strip()
    victim = row["test_fqn"].strip()
    polluter = row.get("polluter_fqn", "").strip()
    repro_mode = row.get("repro_mode", "order_polluter").strip()

    repo_dir = REPOS_DIR / project
    if not repo_dir.exists():
        raise FileNotFoundError(f"Chua tim thay repo da clone tai: {repo_dir}")

    jdk_home = find_jdk_home(jdk_ver)
    env = build_env_for_jdk(jdk_home)
    java_exe = str(jdk_home / "bin" / ("java.exe" if os.name == "nt" else "java"))
    current_sha = verify_checkout(repo_dir, sha, env)

    cp = resolve_classpath(repo_dir, module_path, env)

    # 1. Isolation Run (Victim chay 1 minh)
    iso_pass = 0
    iso_durations: List[float] = []
    iso_last_output = ""
    for _ in range(iso_runs):
        code, out, dur = run_cmd([java_exe, "-cp", cp, "OrderedJUnit4Runner", victim], cwd=repo_dir, env=env)
        iso_durations.append(dur)
        iso_last_output = out
        if code == 0:
            iso_pass += 1

    # 2. Reproduction Run (Polluter -> Victim trong cung 1 JVM)
    repro_fail = 0
    repro_durations: List[float] = []
    rep_fail_output = ""
    if not polluter:
        raise ValueError(f"{test_id}: Thieu cot polluter_fqn trong benchmark_od_aw.csv")

    for _ in range(repro_runs):
        code, out, dur = run_cmd(
            [java_exe, "-cp", cp, "OrderedJUnit4Runner", polluter, victim],
            cwd=repo_dir,
            env=env,
        )
        repro_durations.append(dur)
        if code != 0:
            repro_fail += 1
            if not rep_fail_output:
                rep_fail_output = out
        elif not rep_fail_output:
            rep_fail_output = out

    confirmed = (iso_pass == iso_runs) and (repro_fail > 0)
    status_tag = "CONFIRMED OD-VICTIM" if confirmed else "NOT CONFIRMED (CHECK LOG)"

    header = "\n".join([
        "=" * 80,
        f"TEST_ID          : {test_id}",
        f"PROJECT          : {project} (SHA: {current_sha} | JDK: {jdk_ver})",
        f"CATEGORY         : OD-Victim (mode: {repro_mode})",
        f"POLLUTER         : {polluter}",
        f"VICTIM           : {victim}",
        f"EXECUTION_ORDER  : [1] {polluter}  --->  [2] {victim}",
        f"ISOLATION_RESULT : PASS {iso_pass}/{iso_runs} ({iso_pass / iso_runs * 100:.1f}%) | avg={sum(iso_durations)/len(iso_durations):.3f}s",
        f"REPRO_RESULT     : FAIL {repro_fail}/{repro_runs} ({repro_fail / repro_runs * 100:.1f}%) | avg={sum(repro_durations)/len(repro_durations):.3f}s -> {status_tag}",
        f"PR_GROUND_TRUTH  : {row.get('pr_link', '')}",
        f"TIMESTAMP        : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "=" * 80,
        "",
        "--- RAW EXECUTION OUTPUT (REPRESENTATIVE POLLUTER -> VICTIM RUN) ---",
        rep_fail_output.strip(),
        "",
    ])

    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    log_path = LOGS_DIR / f"{test_id}_fail.log"
    log_path.write_text(header, encoding="utf-8")

    summary = {
        "test_id": test_id,
        "project_name": project,
        "sha_detected": current_sha,
        "jdk_version": jdk_ver,
        "category_ours": "OD-Victim",
        "polluter_fqn": polluter,
        "victim_fqn": victim,
        "repro_mode": repro_mode,
        "iso_runs": iso_runs,
        "iso_pass": iso_pass,
        "iso_avg_sec": round(sum(iso_durations) / len(iso_durations), 3),
        "repro_runs": repro_runs,
        "repro_fail": repro_fail,
        "repro_avg_sec": round(sum(repro_durations) / len(repro_durations), 3),
        "confirmed": confirmed,
        "log_file": str(log_path.relative_to(BASE_DIR)).replace("\\", "/"),
        "timestamp": datetime.now().isoformat(timespec="seconds"),
    }
    json_path = LOGS_DIR / f"{test_id}_result.json"
    json_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return summary


def pin_to_core0(pid: int) -> None:
    """Ghim tien trinh vao Core 0 tren Windows de mo phong CI runner gioi han CPU (kieu Shaker)."""
    if os.name != "nt":
        return
    try:
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(0x0200 | 0x0400, False, pid)
        if handle:
            kernel32.SetProcessAffinityMask(handle, 1)
            kernel32.CloseHandle(handle)
    except Exception:
        pass


def run_async_wait(row: Dict[str, str], repro_runs: int) -> Dict:
    """
    Tai hien loi cho nhom Async-Wait:
    - Chay bang OrderedJUnit4Runner (nhanh, offline, ho tro timeout chong treo deadlock).
    - Ho tro che do `normal` (chay doc lap thuong) va `cpu_stress_core0` / `cpu_stress_core0_<N>`
      (ep tai CPU tren Core 0 theo co che Shaker - ICSME 2020).
    """
    test_id = row["test_id"].strip()
    project = row["project_name"].strip()
    sha = row["sha_detected"].strip()
    module_path = row.get("module_path", ".").strip() or "."
    jdk_ver = row["jdk_version"].strip()
    target = row["test_fqn"].strip()
    repro_mode = row.get("repro_mode", "normal").strip()

    repo_dir = REPOS_DIR / project
    if not repo_dir.exists():
        raise FileNotFoundError(f"Chua tim thay repo da clone tai: {repo_dir}")

    jdk_home = find_jdk_home(jdk_ver)
    env = build_env_for_jdk(jdk_home)
    java_exe = str(jdk_home / "bin" / ("java.exe" if os.name == "nt" else "java"))
    current_sha = verify_checkout(repo_dir, sha, env)
    cp = resolve_classpath(repo_dir, module_path, env)
    work_dir = repo_dir if module_path in ("", ".") else (repo_dir / module_path)

    cmd = [java_exe, "-cp", cp, "OrderedJUnit4Runner", target]
    use_stress = repro_mode.startswith("cpu_stress_core0")
    n_burners = 0
    if use_stress:
        parts = repro_mode.split("_")
        n_burners = int(parts[-1]) if parts[-1].isdigit() else 6

    # 1. Chay nhanh 3 lan Idle (khong ep tai) de ghi nhan baseline moi truong ranh
    idle_runs = 3
    idle_pass = 0
    idle_fail = 0
    idle_fail_out = ""
    for _ in range(idle_runs):
        t0 = time.perf_counter()
        proc = subprocess.Popen(
            cmd, cwd=str(work_dir), env=env,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace"
        )
        try:
            out, _ = proc.communicate(timeout=10)
            if proc.returncode == 0:
                idle_pass += 1
            else:
                idle_fail += 1
                if not idle_fail_out:
                    idle_fail_out = out
        except subprocess.TimeoutExpired:
            proc.kill()
            out, _ = proc.communicate()
            idle_fail += 1
            if not idle_fail_out:
                idle_fail_out = f"[TIMEOUT_HANG > 10.0s - Async Wait Deadlock]\n{out}"

    # 2. Chay Repro N lan (co hoac khong co Shaker CPU stress)
    burners: List[subprocess.Popen] = []
    if use_stress and n_burners > 0:
        for _ in range(n_burners):
            b = subprocess.Popen([sys.executable, "-c", "x=0\nwhile True: x=(x+1)%1000003"])
            pin_to_core0(b.pid)
            burners.append(b)

    passed = 0
    failed = 0
    durations: List[float] = []
    rep_fail_output = ""
    per_run_timeout = 10

    try:
        for _ in range(repro_runs):
            t0 = time.perf_counter()
            proc = subprocess.Popen(
                cmd, cwd=str(work_dir), env=env,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace"
            )
            if use_stress:
                pin_to_core0(proc.pid)
            try:
                out, _ = proc.communicate(timeout=per_run_timeout)
                dur = round(time.perf_counter() - t0, 3)
                durations.append(dur)
                if proc.returncode == 0:
                    passed += 1
                else:
                    failed += 1
                    if not rep_fail_output:
                        rep_fail_output = out
            except subprocess.TimeoutExpired:
                proc.kill()
                out, _ = proc.communicate()
                dur = round(time.perf_counter() - t0, 3)
                durations.append(dur)
                failed += 1
                if not rep_fail_output:
                    rep_fail_output = f"[TIMEOUT_HANG > {per_run_timeout}s - Async Wait Deadlock]\n{out}"
    finally:
        for b in burners:
            b.terminate()
        for b in burners:
            try:
                b.wait(timeout=2)
            except Exception:
                b.kill()

    if not rep_fail_output and idle_fail_out:
        rep_fail_output = idle_fail_out

    # Xac nhan Async-Wait (NOD):
    # - Co ca PASS va FAIL (hoac Idle PASS & Shaker Stress FAIL -> do nhay thoi gian Shaker)
    # - Hoac repro_mode == normal_timing va loi in ra dung thong diep timeout / thread khong kip hoan tat
    total_pass = idle_pass + passed
    total_fail = idle_fail + failed
    is_timing_error = any(
        kw in (rep_fail_output or "").lower()
        for kw in ("completed in time", "timed out", "timeout", "zombie thread")
    )
    confirmed = ((total_pass > 0) and (total_fail > 0)) or (repro_mode == "normal_timing" and total_fail > 0 and is_timing_error)
    if confirmed:
        if use_stress and idle_pass > 0 and failed > 0:
            status_tag = "CONFIRMED ASYNC-WAIT (SHAKER TIMING-SENSITIVE)"
        elif repro_mode == "normal_timing" and total_pass == 0:
            status_tag = "CONFIRMED ASYNC-WAIT (HARDCODED TIMEOUT FAILURE)"
        else:
            status_tag = "CONFIRMED ASYNC-WAIT (NOD)"
    else:
        status_tag = "ALWAYS PASS (TRY CPU STRESS)" if total_fail == 0 else "DETERMINISTIC FAIL / HANG"

    header = "\n".join([
        "=" * 80,
        f"TEST_ID          : {test_id}",
        f"PROJECT          : {project} (SHA: {current_sha} | JDK: {jdk_ver})",
        f"CATEGORY         : Async-Wait (mode: {repro_mode})",
        f"POLLUTER         : N/A (Non-Order-Dependent)",
        f"VICTIM           : {target}",
        f"IDLE_RESULT      : PASS {idle_pass}/{idle_runs}, FAIL {idle_fail}/{idle_runs}",
        f"REPRO_RESULT     : PASS {passed}/{repro_runs}, FAIL {failed}/{repro_runs} | avg={sum(durations)/len(durations):.3f}s -> {status_tag}",
        f"PR_GROUND_TRUTH  : {row.get('pr_link', '')}",
        f"TIMESTAMP        : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "=" * 80,
        "",
        "--- RAW EXECUTION OUTPUT (REPRESENTATIVE FAIL RUN) ---",
        (rep_fail_output or "(No failure output captured)").strip(),
        "",
    ])

    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    log_path = LOGS_DIR / f"{test_id}_fail.log"
    log_path.write_text(header, encoding="utf-8")

    summary = {
        "test_id": test_id,
        "project_name": project,
        "sha_detected": current_sha,
        "jdk_version": jdk_ver,
        "category_ours": "Async-Wait",
        "polluter_fqn": "",
        "victim_fqn": target,
        "repro_mode": repro_mode,
        "idle_runs": idle_runs,
        "idle_pass": idle_pass,
        "repro_runs": repro_runs,
        "iso_pass": passed,
        "repro_fail": failed,
        "avg_sec": round(sum(durations) / len(durations), 3),
        "confirmed": confirmed,
        "log_file": str(log_path.relative_to(BASE_DIR)).replace("\\", "/"),
        "timestamp": datetime.now().isoformat(timespec="seconds"),
    }
    json_path = LOGS_DIR / f"{test_id}_result.json"
    json_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Tu dong tai hien loi Flaky Test tu benchmark_od_aw.csv")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--test-id", help="Ma bai test can chay (VD: OD_01)")
    group.add_argument("--all", action="store_true", help="Chay toan bo cac bai trong benchmark_od_aw.csv")
    parser.add_argument("--iso-runs", type=int, default=5, help="So lan chay Isolation cho OD-Victim (mac dinh: 5)")
    parser.add_argument("--repro-runs", type=int, default=5, help="So lan chay tai hien loi (mac dinh: 5 cho OD, nen dat 20-30 cho AW)")
    args = parser.parse_args()

    if not BENCHMARK_CSV.exists():
        print(f"[ERROR] Khong tim thay file benchmark: {BENCHMARK_CSV}")
        sys.exit(1)

    with BENCHMARK_CSV.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    if args.test_id:
        targets = [r for r in rows if r["test_id"].strip() == args.test_id.strip()]
        if not targets:
            print(f"[ERROR] Khong tim thay test_id '{args.test_id}' trong {BENCHMARK_CSV}")
            sys.exit(1)
    else:
        targets = rows

    results = []
    for row in targets:
        tid = row["test_id"].strip()
        cat = row["category_ours"].strip()
        print(f"\n>>> Dang chay tai hien [{tid}] ({cat}) - {row['project_name']} ...")
        try:
            if cat == "OD-Victim":
                res = run_od_victim(row, iso_runs=args.iso_runs, repro_runs=args.repro_runs)
            else:
                res = run_async_wait(row, repro_runs=args.repro_runs)
            results.append(res)
            print(
                f"    [DONE] {tid}: confirmed={res['confirmed']} | "
                f"iso_pass={res['iso_pass']} | repro_fail={res['repro_fail']} | log={res['log_file']}"
            )
        except Exception as exc:
            print(f"    [ERROR] {tid}: {exc}")

    print("\n" + "=" * 60)
    print(f"HOAN TAT: {sum(1 for r in results if r['confirmed'])}/{len(targets)} bai duoc xac nhan tai hien thanh cong.")
    print("=" * 60)


if __name__ == "__main__":
    main()
