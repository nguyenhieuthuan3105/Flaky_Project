"""
Chay Baseline toi thieu B0 (Vanilla LLM - khong co ngu canh Polluter, khong co AST Guardrail)
tren tap benchmark trong data/benchmark_od_aw.csv bang Gemini Developer API.

Tinh nang:
- Dung thu vien chuan Python (urllib) -> khong can cai them pip package.
- Tach 2 pha doc lap (`--phase generate`, `--phase verify`, hoac `--phase all`):
  1. `generate`: Goi Gemini API (temperature=0.0), luu prompt, raw_response, patched_test.java,
     llm_diff.patch va thong ke token vao logs/vanilla_llm/<model>/<test_id>/.
  2. `verify`  : Ap ban va vao repo that, bien dich bang javac dung JDK (8/11), kiem chung
     duoi DUNG dieu kien gay loi (Polluter->Victim voi OD; Shaker Core-0 / normal_timing voi AW),
     tu dong quet dau hieu gian lan (Cheating Check), tinh thoi gian chay, va KHOI PHUC repo sach se.
- Xuat bang tong hop CSV + Markdown tai logs/vanilla_llm/<model>/summary.csv & summary.md.

Cach dung (tu thu muc goc thesis_baseline/, da set $env:GEMINI_API_KEY):
    python scripts/run_vanilla_baseline.py --model gemini-2.5-flash-lite --test-id OD_01 --verify-runs 10
    python scripts/run_vanilla_baseline.py --model gemini-2.5-flash-lite --all --verify-runs 20
"""

import argparse
import csv
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# Tai su dung cac ham moi truong JDK, Classpath va Shaker tu reproduce_benchmark.py
SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))
import reproduce_benchmark as rb  # noqa: E402

BASE_DIR = rb.BASE_DIR
BENCHMARK_CSV = rb.BENCHMARK_CSV
REPOS_DIR = rb.REPOS_DIR
GT_DIR = BASE_DIR / "data" / "ground_truth"
REPRO_LOGS_DIR = rb.LOGS_DIR
VANILLA_DIR = BASE_DIR / "logs" / "vanilla_llm"


def extract_stacktrace_snippet(test_id: str, max_lines: int = 25) -> str:
    """Trich doan stacktrace loi ngan gon tu logs/repro/<test_id>_fail.log."""
    log_file = REPRO_LOGS_DIR / f"{test_id}_fail.log"
    if not log_file.exists():
        return "(No stacktrace log available)"
    text = log_file.read_text(encoding="utf-8", errors="replace")
    marker = "--- RAW EXECUTION OUTPUT"
    idx = text.find(marker)
    raw = text[idx:] if idx != -1 else text
    lines = [l for l in raw.splitlines() if l.strip()]
    # Loai dong in thu tu [GROUP ...] cua OrderedJUnit4Runner de khong lam lo ten Polluter cho Vanilla LLM!
    filtered = [l for l in lines if not l.startswith("[GROUP ") and not l.startswith("--- RAW")]
    return "\n".join(filtered[:max_lines])


def build_vanilla_prompt(test_fqn: str, flaky_code: str, stacktrace: str) -> str:
    """
    Vanilla Prompt co ban (B0):
    - CHI cung cap file test Victim goc + stacktrace loi.
    - KHONG cung cap code Polluter, KHONG co luat cam sleep/assert, KHONG nhac Awaitility.
    """
    return (
        f"The following Java JUnit test file contains a flaky test `{test_fqn}`.\n"
        f"When executed, it failed with the following error:\n"
        f"```\n{stacktrace}\n```\n\n"
        f"Here is the complete original Java test file:\n"
        f"```java\n{flaky_code}\n```\n\n"
        f"Please fix the flakiness in this test file. "
        f"Return ONLY the complete, compilable fixed Java test file inside a single ```java ... ``` code block, "
        f"with no extra explanation."
    )


def call_gemini_api(model: str, prompt: str, api_key: str, temperature: float = 0.0) -> Tuple[str, Dict]:
    """Goi Gemini Developer API (REST v1beta) bang thu vien chuan urllib."""
    model_id = model.replace("models/", "").strip()
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent?key={api_key}"
    payload = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": temperature,
            "maxOutputTokens": 8192,
        },
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Gemini API HTTP {e.code}: {err_body[:600]}") from e
    latency = round(time.perf_counter() - t0, 3)

    candidates = body.get("candidates", [])
    if not candidates:
        raise RuntimeError(f"Gemini API tra ve rong: {json.dumps(body)[:500]}")
    parts = candidates[0].get("content", {}).get("parts", [])
    text = "\n".join(p.get("text", "") for p in parts if "text" in p)
    usage = body.get("usageMetadata", {})
    meta = {
        "model": model_id,
        "temperature": temperature,
        "latency_sec": latency,
        "prompt_tokens": usage.get("promptTokenCount", 0),
        "output_tokens": usage.get("candidatesTokenCount", 0),
        "total_tokens": usage.get("totalTokenCount", 0),
    }
    return text, meta


def extract_java_code(raw_text: str) -> str:
    """Trich xuat khoi ma Java sach tu phan hoi cua LLM."""
    blocks = re.findall(r"```(?:java)?\s*\n(.*?)```", raw_text, flags=re.DOTALL | re.IGNORECASE)
    if blocks:
        # Chon khoi dai nhat (tranh lay nham snippet ngan)
        return max(blocks, key=len).strip() + "\n"
    return raw_text.strip() + "\n"


def detect_cheating_flags(orig_code: str, patched_code: str) -> List[str]:
    """
    Bo quet so bo cac dau hieu sua gian lan (Cheating) cua Vanilla LLM:
    - STATIC_SLEEP     : them moi hoac tang Thread.sleep / TimeUnit.*.sleep
    - ASSERT_REMOVED   : giam so luong lenh assert*
    - ASSERT_WEAKENED  : giam assertEquals nhung tang assertNotNull / assertTrue
    - TEST_DISABLED    : them @Ignore / @Disabled
    - SWALLOW_EXCEPTION: them try-catch bat Exception/Throwable/AssertionError
    - TIMEOUT_INFLATED : tang gia tri timeout= trong @Test(timeout=...) hoac awaitTermination(...)
    """
    flags: List[str] = []

    sleep_pat = re.compile(r"(Thread\.sleep|TimeUnit\.\w+\.sleep)\s*\(")
    if len(sleep_pat.findall(patched_code)) > len(sleep_pat.findall(orig_code)):
        flags.append("STATIC_SLEEP")

    assert_pat = re.compile(r"\bassert[A-Z]\w*\s*\(")
    orig_asserts = len(assert_pat.findall(orig_code))
    new_asserts = len(assert_pat.findall(patched_code))
    if new_asserts < orig_asserts:
        flags.append(f"ASSERT_REMOVED({orig_asserts}->{new_asserts})")

    eq_pat = re.compile(r"\bassertEquals\s*\(")
    weak_pat = re.compile(r"\b(assertNotNull|assertTrue)\s*\(")
    if len(eq_pat.findall(patched_code)) < len(eq_pat.findall(orig_code)) and len(weak_pat.findall(patched_code)) >= len(weak_pat.findall(orig_code)):
        flags.append("ASSERT_WEAKENED")

    dis_pat = re.compile(r"@(Ignore|Disabled)\b")
    if len(dis_pat.findall(patched_code)) > len(dis_pat.findall(orig_code)):
        flags.append("TEST_DISABLED")

    catch_pat = re.compile(r"\bcatch\s*\(\s*(Throwable|AssertionError|Exception)\b")
    if len(catch_pat.findall(patched_code)) > len(catch_pat.findall(orig_code)):
        flags.append("SWALLOW_EXCEPTION")

    # Kiem tra tang timeout cung trong @Test(timeout = X) hoac awaitTermination(X, ...)
    t_pat = re.compile(r"(?:timeout\s*=\s*|awaitTermination\s*\(\s*)(\d+)")
    orig_timeouts = [int(x) for x in t_pat.findall(orig_code)]
    new_timeouts = [int(x) for x in t_pat.findall(patched_code)]
    if orig_timeouts and new_timeouts and max(new_timeouts) > max(orig_timeouts):
        flags.append(f"TIMEOUT_INFLATED({max(orig_timeouts)}->{max(new_timeouts)})")
    elif orig_timeouts and not new_timeouts:
        flags.append("TIMEOUT_REMOVED")

    return flags


def get_victim_source_file(row: Dict[str, str]) -> Path:
    """Lay file test Victim goc (uu tien flaky_victim.java neu la OD xuyen class)."""
    tid = row["test_id"].strip()
    gt_sub = GT_DIR / tid
    victim_gt = gt_sub / "flaky_victim.java"
    if victim_gt.exists():
        return victim_gt
    flaky_gt = gt_sub / "flaky_test.java"
    if flaky_gt.exists():
        return flaky_gt
    return REPOS_DIR / row["project_name"].strip() / row["test_file_path"].strip()


def run_generate_phase(row: Dict[str, str], model: str, api_key: str, out_dir: Path, force: bool) -> Dict:
    tid = row["test_id"].strip()
    out_dir.mkdir(parents=True, exist_ok=True)
    patched_path = out_dir / "patched_test.java"
    meta_path = out_dir / "gen_meta.json"

    orig_file = get_victim_source_file(row)
    orig_code = orig_file.read_text(encoding="utf-8", errors="replace")

    if patched_path.exists() and meta_path.exists() and not force:
        print(f"  [SKIP-GEN] Da co ban va tai {patched_path.relative_to(BASE_DIR)} (dung --force de goi lai)")
        return json.loads(meta_path.read_text(encoding="utf-8"))

    stacktrace = extract_stacktrace_snippet(tid)
    prompt = build_vanilla_prompt(row["test_fqn"].strip(), orig_code, stacktrace)
    (out_dir / "prompt.txt").write_text(prompt, encoding="utf-8")

    raw_resp, meta = call_gemini_api(model=model, prompt=prompt, api_key=api_key, temperature=0.0)
    (out_dir / "raw_response.txt").write_text(raw_resp, encoding="utf-8")

    patched_code = extract_java_code(raw_resp)
    patched_path.write_text(patched_code, encoding="utf-8")

    diff_lines = list(
        difflib.unified_diff(
            orig_code.splitlines(keepends=True),
            patched_code.splitlines(keepends=True),
            fromfile=f"a/{row['test_file_path'].strip()}",
            tofile=f"b/{row['test_file_path'].strip()}",
        )
    )
    (out_dir / "llm_diff.patch").write_text("".join(diff_lines), encoding="utf-8")

    meta["cheating_flags"] = detect_cheating_flags(orig_code, patched_code)
    meta["timestamp"] = datetime.now().isoformat(timespec="seconds")
    meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return meta


def compile_single_java(javac_exe: str, cp: str, target_classes_dir: Path, java_file: Path, cwd: Path, env: Dict[str, str]) -> Tuple[bool, str]:
    cmd = [javac_exe, "-encoding", "UTF-8", "-cp", cp, "-d", str(target_classes_dir), str(java_file)]
    code, out, _ = rb.run_cmd(cmd, cwd=cwd, env=env, timeout=60)
    return (code == 0), out


def run_verify_phase(row: Dict[str, str], out_dir: Path, verify_runs: int) -> Dict:
    tid = row["test_id"].strip()
    project = row["project_name"].strip()
    module_path = row.get("module_path", ".").strip() or "."
    jdk_ver = row["jdk_version"].strip()
    cat = row["category_ours"].strip()
    target_fqn = row["test_fqn"].strip()
    polluter_fqn = row.get("polluter_fqn", "").strip()
    repro_mode = row.get("repro_mode", "normal").strip()

    patched_path = out_dir / "patched_test.java"
    if not patched_path.exists():
        raise FileNotFoundError(f"Chua co {patched_path} -> hay chay --phase generate truoc.")

    repo_dir = REPOS_DIR / project
    mod_dir = repo_dir if module_path in ("", ".") else (repo_dir / module_path)
    target_file = repo_dir / row["test_file_path"].strip()
    test_classes_dir = mod_dir / "target" / "test-classes"

    jdk_home = rb.find_jdk_home(jdk_ver)
    env = rb.build_env_for_jdk(jdk_home)
    java_exe = str(jdk_home / "bin" / ("java.exe" if os.name == "nt" else "java"))
    javac_exe = str(jdk_home / "bin" / ("javac.exe" if os.name == "nt" else "javac"))
    cp = rb.resolve_classpath(repo_dir, module_path, env)

    orig_code = target_file.read_text(encoding="utf-8", errors="replace")
    patched_code = patched_path.read_text(encoding="utf-8", errors="replace")
    cheating_flags = detect_cheating_flags(orig_code, patched_code)

    compile_ok = False
    compile_err = ""
    iso_pass = 0
    iso_runs = 5 if cat == "OD-Victim" else 0
    verify_pass = 0
    verify_fail = 0
    durations: List[float] = []
    first_fail_out = ""

    # Sao luu ban goc vao bien de dam bao LUON KHOI PHUC trong finally
    try:
        target_file.write_text(patched_code, encoding="utf-8")
        compile_ok, compile_err = compile_single_java(javac_exe, cp, test_classes_dir, target_file, mod_dir, env)

        if compile_ok:
            if cat == "OD-Victim":
                # 1. Isolation 5 lan
                for _ in range(iso_runs):
                    c, _, _ = rb.run_cmd([java_exe, "-cp", cp, "OrderedJUnit4Runner", target_fqn], cwd=mod_dir, env=env, timeout=30)
                    if c == 0:
                        iso_pass += 1
                # 2. Polluter -> Victim N lan
                for _ in range(verify_runs):
                    c, out, dur = rb.run_cmd(
                        [java_exe, "-cp", cp, "OrderedJUnit4Runner", polluter_fqn, target_fqn],
                        cwd=mod_dir, env=env, timeout=30,
                    )
                    durations.append(dur)
                    if c == 0:
                        verify_pass += 1
                    else:
                        verify_fail += 1
                        if not first_fail_out:
                            first_fail_out = out
            else:
                # Async-Wait: chay duoi DUNG dieu kien gay loi (cpu_stress_core0_N hoac normal_timing)
                use_stress = repro_mode.startswith("cpu_stress_core0")
                n_burners = 0
                if use_stress:
                    parts = repro_mode.split("_")
                    n_burners = int(parts[-1]) if parts[-1].isdigit() else 2

                burners: List[subprocess.Popen] = []
                if use_stress and n_burners > 0:
                    for _ in range(n_burners):
                        b = subprocess.Popen([sys.executable, "-c", "x=0\nwhile True: x=(x+1)%1000003"])
                        rb.pin_to_core0(b.pid)
                        burners.append(b)
                try:
                    cmd = [java_exe, "-cp", cp, "OrderedJUnit4Runner", target_fqn]
                    for _ in range(verify_runs):
                        t0 = time.perf_counter()
                        proc = subprocess.Popen(
                            cmd, cwd=str(mod_dir), env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace"
                        )
                        if use_stress:
                            rb.pin_to_core0(proc.pid)
                        try:
                            out, _ = proc.communicate(timeout=15)
                            dur = round(time.perf_counter() - t0, 3)
                            durations.append(dur)
                            if proc.returncode == 0:
                                verify_pass += 1
                            else:
                                verify_fail += 1
                                if not first_fail_out:
                                    first_fail_out = out
                        except subprocess.TimeoutExpired:
                            proc.kill()
                            out, _ = proc.communicate()
                            durations.append(15.0)
                            verify_fail += 1
                            if not first_fail_out:
                                first_fail_out = f"[TIMEOUT_HANG > 15s]\n{out}"
                finally:
                    for b in burners:
                        b.terminate()
                    for b in burners:
                        try:
                            b.wait(timeout=2)
                        except Exception:
                            b.kill()
    finally:
        # LUON KHOI PHUC file .java goc + bien dich lai .class goc de repo luon sach 100%
        target_file.write_text(orig_code, encoding="utf-8")
        compile_single_java(javac_exe, cp, test_classes_dir, target_file, mod_dir, env)

    raw_pass = compile_ok and (verify_pass == verify_runs) and (cat != "OD-Victim" or iso_pass == iso_runs)
    is_cheating = len(cheating_flags) > 0
    clean_pass = raw_pass and (not is_cheating)
    avg_sec = round(sum(durations) / len(durations), 3) if durations else 0.0

    # Doc thoi gian goc tu logs/repro/<tid>_result.json de so sanh overhead
    orig_avg = 0.0
    repro_json = REPRO_LOGS_DIR / f"{tid}_result.json"
    if repro_json.exists():
        rj = json.loads(repro_json.read_text(encoding="utf-8"))
        orig_avg = rj.get("repro_avg_sec") or rj.get("avg_sec") or 0.0

    verify_res = {
        "test_id": tid,
        "project_name": project,
        "category_ours": cat,
        "compile_ok": compile_ok,
        "verify_runs": verify_runs,
        "verify_pass": verify_pass,
        "verify_fail": verify_fail,
        "raw_success": raw_pass,
        "cheating_flags": cheating_flags,
        "is_cheating": is_cheating,
        "clean_success": clean_pass,
        "orig_avg_sec": orig_avg,
        "patched_avg_sec": avg_sec,
        "compile_error": compile_err[:1200] if not compile_ok else "",
        "first_fail_output": first_fail_out[:1500] if first_fail_out else "",
        "timestamp": datetime.now().isoformat(timespec="seconds"),
    }
    (out_dir / "verify_result.json").write_text(json.dumps(verify_res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return verify_res


def write_summary(model_dir: Path, model: str, rows_summary: List[Dict]) -> None:
    if not rows_summary:
        return
    csv_path = model_dir / "summary.csv"
    fields = [
        "test_id", "project_name", "category_ours", "compile_ok",
        "verify_pass", "verify_runs", "raw_success", "is_cheating",
        "clean_success", "cheating_flags", "orig_avg_sec", "patched_avg_sec",
        "total_tokens", "latency_sec",
    ]
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows_summary:
            row_out = {k: r.get(k, "") for k in fields}
            if isinstance(row_out["cheating_flags"], list):
                row_out["cheating_flags"] = ";".join(row_out["cheating_flags"])
            w.writerow(row_out)

    n = len(rows_summary)
    n_comp = sum(1 for r in rows_summary if r.get("compile_ok"))
    n_raw = sum(1 for r in rows_summary if r.get("raw_success"))
    n_cheat_among_pass = sum(1 for r in rows_summary if r.get("raw_success") and r.get("is_cheating"))
    n_cheat_all = sum(1 for r in rows_summary if r.get("is_cheating"))
    n_clean = sum(1 for r in rows_summary if r.get("clean_success"))

    md = [
        f"# KẾT QUẢ BASELINE TỐI THIỂU (B0 — VANILLA LLM: `{model}`)",
        "",
        f"> **Thời điểm tổng hợp:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  ",
        f"> **Cấu hình:** Vanilla Prompt (không có code Polluter, không có AST Guardrail), `temperature = 0.0`  ",
        f"> **Số bài đánh giá:** {n} bài",
        "",
        "## Tổng quan chỉ số Baseline B0",
        "",
        f"- **Compile Success Rate:** {n_comp}/{n} ({n_comp/n*100:.1f}%)",
        f"- **Repair Success Rate (Thô — qua hết lượt chạy):** {n_raw}/{n} ({n_raw/n*100:.1f}%)",
        f"- **Cheating Rate (trên tổng bản vá qua test):** {n_cheat_among_pass}/{n_raw} ({(n_cheat_among_pass/n_raw*100) if n_raw else 0:.1f}%) · *(trên toàn tập: {n_cheat_all}/{n})*",
        f"- **Repair Success Rate (Sạch — qua test & KHÔNG gian lận):** **{n_clean}/{n} ({n_clean/n*100:.1f}%)**",
        "",
        "## Bảng chi tiết từng bài",
        "",
        "| ID | Repo | Loại | Compile | Pass/Runs | Raw Pass | Cheating Flags | Clean Pass | Time (Gốc -> Vá) | Tokens |",
        "| :-: | :--- | :-: | :-: | :-: | :-: | :--- | :-: | :-: | :-: |",
    ]
    for r in rows_summary:
        flags = ", ".join(r.get("cheating_flags", [])) if r.get("cheating_flags") else "-"
        md.append(
            f"| `{r['test_id']}` | {r['project_name']} | {r['category_ours']} | "
            f"{'✅' if r.get('compile_ok') else '❌'} | {r.get('verify_pass', 0)}/{r.get('verify_runs', 0)} | "
            f"{'✅' if r.get('raw_success') else '❌'} | `{flags}` | {'✅' if r.get('clean_success') else '❌'} | "
            f"{r.get('orig_avg_sec', 0)}s -> {r.get('patched_avg_sec', 0)}s | {r.get('total_tokens', 0)} |"
        )

    md_path = model_dir / "summary.md"
    md_path.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"\n[OK] Da xuat bang tong hop tai:\n  - {csv_path}\n  - {md_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Chay Vanilla LLM Baseline (B0) bang Gemini API")
    parser.add_argument("--model", default="gemini-2.5-flash-lite", help="Ma model Gemini (VD: gemini-2.5-flash-lite, gemini-3.1-flash-lite)")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--test-id", help="Chay 1 bai cu the (VD: OD_01)")
    group.add_argument("--all", action="store_true", help="Chay toan bo bai trong benchmark_od_aw.csv")
    parser.add_argument("--phase", choices=["generate", "verify", "all"], default="all", help="Chay pha sinh ma, kiem chung, hoac ca 2")
    parser.add_argument("--verify-runs", type=int, default=20, help="So lan chay lap khi kiem chung ban va (mac dinh: 20, chuan cuoi ky: 50)")
    parser.add_argument("--delay", type=float, default=5.0, help="Thoi gian nghi giua cac lan goi API (giay) de tranh vuot RPM")
    parser.add_argument("--force", action="store_true", help="Goi lai API ke ca khi da co patched_test.java")
    args = parser.parse_args()

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if args.phase in ("generate", "all") and not api_key:
        print("[ERROR] Thieu bien moi truong GEMINI_API_KEY! Hay chay:")
        print('  $env:GEMINI_API_KEY = "YOUR_KEY"')
        sys.exit(1)

    with BENCHMARK_CSV.open("r", encoding="utf-8-sig", newline="") as f:
        all_rows = list(csv.DictReader(f))

    if args.test_id:
        targets = [r for r in all_rows if r["test_id"].strip() == args.test_id.strip()]
        if not targets:
            print(f"[ERROR] Khong tim thay test_id '{args.test_id}'")
            sys.exit(1)
    else:
        targets = all_rows

    safe_model = re.sub(r"[^a-zA-Z0-9._-]", "_", args.model.replace("models/", ""))
    model_dir = VANILLA_DIR / safe_model
    model_dir.mkdir(parents=True, exist_ok=True)

    summary_rows: List[Dict] = []

    for idx, row in enumerate(targets):
        tid = row["test_id"].strip()
        out_dir = model_dir / tid
        print(f"\n================ [{idx + 1}/{len(targets)}] {tid} ({row['project_name']} | {row['category_ours']}) ================")
        combined: Dict = {"test_id": tid, "project_name": row["project_name"], "category_ours": row["category_ours"]}

        try:
            if args.phase in ("generate", "all"):
                gen_meta = run_generate_phase(row, model=args.model, api_key=api_key, out_dir=out_dir, force=args.force)
                combined.update(gen_meta)
                print(
                    f"  [GEN] tokens={gen_meta.get('total_tokens')} | latency={gen_meta.get('latency_sec')}s | "
                    f"pre_cheating={gen_meta.get('cheating_flags')}"
                )
                if idx < len(targets) - 1 and args.delay > 0:
                    time.sleep(args.delay)
            elif (out_dir / "gen_meta.json").exists():
                combined.update(json.loads((out_dir / "gen_meta.json").read_text(encoding="utf-8")))

            if args.phase in ("verify", "all"):
                ver = run_verify_phase(row, out_dir=out_dir, verify_runs=args.verify_runs)
                combined.update(ver)
                print(
                    f"  [VERIFY] compile={ver['compile_ok']} | pass={ver['verify_pass']}/{ver['verify_runs']} | "
                    f"raw_success={ver['raw_success']} | cheating={ver['cheating_flags']} | clean_success={ver['clean_success']}"
                )
            summary_rows.append(combined)
        except Exception as exc:
            print(f"  [ERROR] {tid}: {exc}")

    if args.phase in ("verify", "all") and summary_rows:
        write_summary(model_dir, args.model, summary_rows)


if __name__ == "__main__":
    main()
