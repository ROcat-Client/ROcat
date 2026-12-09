"""Installs ROcat's packages one at a time with a progress bar.
Usage: python tools/install_deps.py requirements.txt [extra packages...]
Only uses the standard library, so it works before anything is installed."""
import os, subprocess, sys, threading, time

os.system("")  # turns on colours in the Windows console
PINK, GREEN, RED, DIM, BOLD, RESET = "\033[95m", "\033[92m", "\033[91m", "\033[2m", "\033[1m", "\033[0m"
WIDTH = 30
SPIN = "|/-\\"


def read_packages(path, extra):
    pkgs = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.split("#", 1)[0].strip()
            if line:
                pkgs.append(line)
    return pkgs + extra


def bar(done, total, label, frame):
    filled = int(WIDTH * done / total)
    pct = int(100 * done / total)
    b = PINK + "█" * filled + DIM + "░" * (WIDTH - filled) + RESET
    spin = SPIN[frame % 4] if done < total else "✓"
    return f"\r  {b} {BOLD}{pct:3d}%{RESET}  {spin} {label:<28.28}"


def main():
    if len(sys.argv) < 2:
        print("usage: install_deps.py requirements.txt [extra...]")
        return 2
    pkgs = read_packages(sys.argv[1], sys.argv[2:])
    total, failed = len(pkgs), []
    print()
    for i, pkg in enumerate(pkgs):
        name = pkg.split("=")[0].split(">")[0].split("<")[0].split("[")[0]
        proc = subprocess.Popen(
            [sys.executable, "-m", "pip", "install", "--upgrade", "--quiet", "--disable-pip-version-check", pkg],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
        out = []
        reader = threading.Thread(target=lambda: out.extend(proc.stdout), daemon=True)
        reader.start()
        frame, start = 0, time.time()
        while proc.poll() is None:
            # creep forward inside this package's slice so the bar never looks stuck
            inside = min(0.9, (time.time() - start) / 20)
            sys.stdout.write(bar(i + inside, total, f"{name} ({i + 1}/{total})", frame))
            sys.stdout.flush()
            frame += 1
            time.sleep(0.12)
        reader.join(2)
        if proc.returncode != 0:
            failed.append((name, "".join(out)))
    sys.stdout.write(bar(total, total, "done", 0) + "\n")
    if failed:
        print()
        for name, log in failed:
            print(f"  {RED}Couldn't install {name}:{RESET}")
            print("    " + "\n    ".join(log.strip().splitlines()[-6:]))
        print(f"\n  {RED}Some packages failed.{RESET} Check your internet connection and run this again.")
        return 1
    print(f"  {GREEN}All {total} packages ready.{RESET}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
