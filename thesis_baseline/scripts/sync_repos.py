"""
Tu dong dong bo (clone & checkout dung SHA Detected) toan bo repo Java trong benchmark_od_aw.csv
va kho IDoFT goc cho thanh vien trong nhom sau khi `git pull`.

Cach dung (chay tu thu muc goc thesis_baseline/):
    python scripts/sync_repos.py             # Chi clone + checkout dung SHA
    python scripts/sync_repos.py --compile   # Clone + checkout + tu dong mvn test-compile dung JDK
"""

import argparse
import csv
import os
import subprocess
import sys
from pathlib import Path
from typing import Dict, List

BASE_DIR = Path(__file__).resolve().parent.parent
BENCHMARK_CSV = BASE_DIR / "data" / "benchmark_od_aw.csv"
IDOFT_DIR = BASE_DIR / "data" / "raw" / "idoft"
REPOS_DIR = BASE_DIR / "repos"
ADOPTIUM_ROOT = Path(r"C:\Program Files\Eclipse Adoptium")
IDOFT_URL = "https://github.com/TestingResearchIllinois/idoft.git"


def run(cmd: List[str], cwd: Path, env: Dict[str, str] = None) -> int:
    print("  $", " ".join(cmd))
    proc = subprocess.run(cmd, cwd=str(cwd), env=env)
    return proc.returncode


def build_env_for_jdk(jdk_version: str) -> Dict[str, str]:
    env = os.environ.copy()
    ver = str(jdk_version).strip()
    if ADOPTIUM_ROOT.exists():
        matches = sorted(
            [p for p in ADOPTIUM_ROOT.iterdir() if p.is_dir() and p.name.startswith(f"jdk-{ver}.")],
            reverse=True,
        )
        if matches:
            jdk_home = matches[0]
            env["JAVA_HOME"] = str(jdk_home)
            old_path = env.get("PATH", "")
            parts = [p for p in old_path.split(os.pathsep) if p and not p.startswith(str(ADOPTIUM_ROOT))]
            env["PATH"] = f"{jdk_home / 'bin'}{os.pathsep}" + os.pathsep.join(parts)
    return env


def sync_idoft() -> None:
    if IDOFT_DIR.exists():
        print(f"[SKIP] Da co IDoFT tai: {IDOFT_DIR}")
        return
    IDOFT_DIR.parent.mkdir(parents=True, exist_ok=True)
    print(f"[SYNC] Dang clone IDoFT (--depth 1) vao {IDOFT_DIR} ...")
    code = run(["git", "clone", "--depth", "1", IDOFT_URL, str(IDOFT_DIR)], cwd=BASE_DIR)
    if code != 0:
        print("[ERROR] Clone IDoFT that bai.")


def sync_benchmark_repos(do_compile: bool) -> None:
    if not BENCHMARK_CSV.exists():
        print(f"[WARN] Chua co file {BENCHMARK_CSV}")
        return

    REPOS_DIR.mkdir(parents=True, exist_ok=True)

    # Gom theo cap (project_name, sha_detected) de khong clone trung 1 repo nhieu lan
    seen = {}
    with BENCHMARK_CSV.open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            name = row["project_name"].strip()
            if name and name not in seen:
                seen[name] = row

    mvn_exe = "mvn.cmd" if os.name == "nt" else "mvn"

    for name, row in seen.items():
        url = row["project_url"].strip()
        sha = row["sha_detected"].strip()
        jdk = row["jdk_version"].strip()
        mod = row.get("module_path", ".").strip() or "."
        repo_dir = REPOS_DIR / name

        print(f"\n=== [{name}] (JDK {jdk} | SHA {sha[:10]}) ===")
        if not repo_dir.exists():
            code = run(["git", "clone", url, str(repo_dir)], cwd=REPOS_DIR)
            if code != 0:
                print(f"[ERROR] Khong clone duoc {url}")
                continue
        else:
            print(f"[OK] Repo da ton tai tai {repo_dir}")

        code = run(["git", "checkout", sha], cwd=repo_dir)
        if code != 0:
            print(f"[ERROR] Khong checkout duoc SHA {sha} cho {name}")
            continue

        if do_compile:
            env = build_env_for_jdk(jdk)
            cmd = [
                mvn_exe,
                "test-compile",
                "-DskipTests",
                "-Dcheckstyle.skip=true",
                "-Denforcer.skip=true",
                "-Dmaven.javadoc.skip=true",
                "-Dspotbugs.skip=true",
                "-Drat.skip=true",
            ]
            if mod not in ("", "."):
                cmd.extend(["-pl", mod, "-am"])
            c_code = run(cmd, cwd=repo_dir, env=env)
            if c_code == 0:
                print(f"[OK] Bien dich thanh cong {name}!")
            else:
                print(f"[WARN] Bien dich {name} that bai (ma loi {c_code}).")


def main() -> None:
    parser = argparse.ArgumentParser(description="Dong bo IDoFT va toan bo repo Java trong benchmark_od_aw.csv")
    parser.add_argument("--compile", action="store_true", help="Tu dong chay mvn test-compile dung JDK sau khi checkout")
    parser.add_argument("--skip-idoft", action="store_true", help="Bo qua buoc clone IDoFT")
    args = parser.parse_args()

    if not args.skip_idoft:
        sync_idoft()
    sync_benchmark_repos(do_compile=args.compile)
    print("\n[DONE] Hoan tat dong bo repo!")


if __name__ == "__main__":
    main()
