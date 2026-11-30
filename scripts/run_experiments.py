import subprocess
import os
import csv
import re

# ─────────────────────────────────────────
# CONFIGURATION
# ─────────────────────────────────────────

GEM5_DIR        = os.path.expanduser("~/gem5")
GEM5_BIN        = "build/RISCV/gem5.opt"
SE_CONFIG       = "configs/deprecated/example/se.py"
CACHES_FILE     = "configs/common/Caches.py"
OUTPUT_CSV      = os.path.expanduser("~/gem5_results.csv")

# Each workload is a statically linked RISC-V binary at <WORKLOAD_DIR>/<name>/bin/<name>
WORKLOAD_DIR    = os.path.expanduser("~/workloads")
WORKLOADS = {name: os.path.join(WORKLOAD_DIR, name, "bin", name)
             for name in ["hm", "nhev", "histogram", "matmul", "phase", "rphase"]}
# All policies you want to test — just add new ones here
POLICIES = [
    "LRURP",
    "MODLRURP",
    "BIPRP",
    "ADAPTIVERP",
]

CACHE_SIZES = ["2kB"]

# Set to True if you also want to swap L2 policy (same as L1D)
SWAP_L2 = False

# ─────────────────────────────────────────
# CACHES.PY MANIPULATION
# ─────────────────────────────────────────

def read_caches_file():
    path = os.path.join(GEM5_DIR, CACHES_FILE)
    with open(path, "r") as f:
        return f.read()

def write_caches_file(content):
    path = os.path.join(GEM5_DIR, CACHES_FILE)
    with open(path, "w") as f:
        f.write(content)

def swap_policy(original_content, policy):
    """
    Replaces only the L1_DCache replacement_policy line.
    Optionally replaces L2Cache line too.
    Uses a marker-based approach to avoid double-replacing.
    """
    content = original_content

    # Replace L1_DCache policy — it appears right after 'class L1_DCache'
    content = re.sub(
        r"(class L1_DCache\(L1Cache\):.*?replacement_policy\s*=\s*)\w+\(\)",
        rf"\g<1>{policy}()",
        content,
        count=1,
        flags=re.DOTALL
    )

    if SWAP_L2:
        content = re.sub(
            r"(class L2Cache\(Cache\):.*?replacement_policy\s*=\s*)\w+\(\)",
            rf"\g<1>{policy}()",
            content,
            count=1,
            flags=re.DOTALL
        )

    return content

# ─────────────────────────────────────────
# STATS EXTRACTION
# ─────────────────────────────────────────

def parse_stats(stats_file):
    metrics = {
        "CPI": None,
        "IPC": None,
        "exec_time_ms": None,
        "miss_rate": None,
        "total_hits": None,
    }

    if not os.path.exists(stats_file):
        print(f"  [!] stats.txt not found at {stats_file}")
        return metrics

    with open(stats_file, "r") as f:
        for line in f:
            line = line.strip()

            if re.search(r"system\.cpu\.cpi\b", line):
                metrics["CPI"] = extract_value(line)

            elif re.search(r"system\.cpu\.ipc\b", line):
                metrics["IPC"] = extract_value(line)

            elif re.search(r"simTicks\b", line):
                ticks = extract_value(line)
                if ticks:
                    metrics["exec_time_ms"] = round(float(ticks) / 1e9, 6)

            elif re.search(r"system\.cpu\.dcache\.overallMissRate::total\b", line):
                metrics["miss_rate"] = extract_value(line)

            elif re.search(r"system\.cpu\.dcache\.overallHits::total\b", line):
                metrics["total_hits"] = extract_value(line)

    return metrics

def extract_value(line):
    parts = line.split()
    for part in parts[1:]:
        try:
            return float(part)
        except ValueError:
            continue
    return None

# ─────────────────────────────────────────
# MAIN LOOP
# ─────────────────────────────────────────

def run_all():
    # Save original Caches.py content — restore after every run
    original_content = read_caches_file()

    results = []
    total = len(POLICIES) * len(WORKLOADS) * len(CACHE_SIZES)
    count = 0

    try:
        for policy in POLICIES:
            for workload_name, workload_bin in WORKLOADS.items():
                for cache_size in CACHE_SIZES:
                    count += 1
                    print(f"\n[{count}/{total}] policy={policy} | workload={workload_name} | cache={cache_size}")

                    # Swap policy in Caches.py
                    modified = swap_policy(original_content, policy)
                    write_caches_file(modified)
                    print(f"  Caches.py updated → {policy}")

                    # Build gem5 command
                    cmd = [
                        os.path.join(GEM5_DIR, GEM5_BIN),
                        os.path.join(GEM5_DIR, SE_CONFIG),
                        "--cpu-type=MinorCPU",
                        "--caches",
                        f"--l1d_size={cache_size}",
                        f"--l1i_size={cache_size}",
                        f"--cmd={workload_bin}",
                    ]

                    # Run gem5
                    try:
                        result = subprocess.run(
                            cmd,
                            cwd=GEM5_DIR,
                            capture_output=True,
                            text=True,
                            timeout=300
                        )
                        if result.returncode != 0:
                            print(f"  [!] gem5 error:\n{result.stderr[-600:]}")
                    except subprocess.TimeoutExpired:
                        print(f"  [!] Timed out. Skipping.")
                        continue

                    # Parse results
                    stats_file = os.path.join(GEM5_DIR, "m5out", "stats.txt")
                    metrics = parse_stats(stats_file)

                    row = {
                        "Policy": policy,
                        "Workload": workload_name,
                        "Cache Size": cache_size,
                        **metrics
                    }
                    results.append(row)
                    print(f"  ✓ CPI={metrics['CPI']} | IPC={metrics['IPC']} | MissRate={metrics['miss_rate']} | Hits={metrics['total_hits']}")

    finally:
        # ALWAYS restore original Caches.py even if script crashes
        write_caches_file(original_content)
        print(f"\n  Caches.py restored to original.")

    write_csv(results)

def write_csv(results):
    if not results:
        print("\n[!] No results to write.")
        return

    fieldnames = ["Policy", "Workload", "Cache Size", "CPI", "IPC", "exec_time_ms", "miss_rate", "total_hits"]

    with open(OUTPUT_CSV, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    print(f"\n✅ Results saved to: {OUTPUT_CSV}")

# ─────────────────────────────────────────
if __name__ == "__main__":
    run_all()
