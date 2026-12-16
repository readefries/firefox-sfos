import subprocess, sys, time
rows = {}
for i, c in enumerate("qwertyuiop"): rows[c] = (51 + 103 * i, 1690)
for i, c in enumerate("asdfghjkl"): rows[c] = (104 + 103 * i, 1830)
for i, c in enumerate("zxcvbnm"): rows[c] = (191 + 103 * i, 1980)
rows[" "] = (500, 2100)
rows["<"] = (950, 1980)
rows["^"] = (90, 1980)
def tap(x, y, d=0.45):
    subprocess.call(["python3", "/home/defaultuser/ffsfos-input/tap.py", str(x), str(y), "50"])
    time.sleep(d)
if sys.argv[1] == "xy":
    tap(int(sys.argv[2]), int(sys.argv[3]))
else:
    for c in sys.argv[1]:
        x, y = rows[c]
        tap(x, y)
