import argparse, json, os
from .framework import FUNCTIONS, PORTFOLIO, SECTORS, MAX_HIGH
from .assess import run, validate, plan_md

def interactive():
    country = input("Country: ").strip()
    for k, (n, why) in SECTORS.items(): print(f"  {k}: {n} ({why})")
    sector = input("Sector key: ").strip()
    pr, bar = {}, {}
    print(f"Set priority per function (High/Medium/Low). Max {MAX_HIGH} High.")
    for f, (n, qs) in FUNCTIONS.items():
        while True:
            v = input(f"  {f} {n}: ").strip().capitalize()
            if v in ("High","Medium","Low") and not (v=="High" and list(pr.values()).count("High")>=MAX_HIGH): break
            print("   invalid or too many High")
        pr[f] = v
        if v == "High":
            bar[f] = [int(input(f"    Barrier 0-3, '{q}' NOT met: ") or 0) for q in qs]
    d = {"country": country, "sector": sector, "priorities": pr, "barriers": bar,
         "context": input("Optional local context: ")}
    e = validate(d)
    print("\n".join(e) if e else plan_md(d))

p = argparse.ArgumentParser(prog="nsi_tool"); sp = p.add_subparsers(dest="cmd", required=True)
a = sp.add_parser("assess"); a.add_argument("--input", required=True); a.add_argument("--out"); a.add_argument("--format", default="md", choices=["md","json"])
sp.add_parser("interactive"); sp.add_parser("framework")
s = sp.add_parser("serve"); s.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8765"))); s.add_argument("--host", default=os.environ.get("NSI_HOST", "127.0.0.1")); s.add_argument("--data")
args = p.parse_args()
if args.cmd == "assess": print(run(args.input, args.out, args.format))
elif args.cmd == "interactive": interactive()
elif args.cmd == "serve":
    from .server import serve
    serve(args.port, args.data, args.host)
else: print(json.dumps({"functions": {k: v[0] for k, v in FUNCTIONS.items()}, "portfolio": PORTFOLIO, "sectors": {k: v[0] for k, v in SECTORS.items()}}, indent=2))
