"""Images de contrôle avant le rendu complet : python3 shots.py render_bolt38.py 0.6 3.3 12  -> shots/*.png"""
import os, sys
R = sys.argv[1]; ts = [float(x) for x in sys.argv[2:]]; sys.argv = ["r", "timing_voix.json"]
exec(compile(open(R).read().split("if __name__ ==")[0], R, "exec"))
os.makedirs("shots", exist_ok=True)
for t in ts: main("timing_voix.json", "shots", t, t + 0.02, 1)
