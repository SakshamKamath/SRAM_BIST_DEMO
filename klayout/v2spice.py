#!/usr/bin/env python3
"""Convert OpenROAD's flat LVS netlist (write_verilog -include_pwr_gnd) to a SPICE netlist for KLayout LVS.

- pin order of every cell comes from its CDL view
- EZ130 body pins: VNW -> the cell's VDD net, VPW -> the cell's VSS net
- bondpads (removed from the LVS Verilog) are added back: IO_BOND_<pad> sits on the pad's pad pin,
  or on the supply of a power pad
Usage: v2spice.py <lvs.v> <out.spi> <cdl> [<cdl> ...]
"""
import re
import sys

vfile, out, cdls = sys.argv[1], sys.argv[2], sys.argv[3:]

# ---- CDL pin orders ----
pins = {}
for f in cdls:
    lines, cur = [], None
    for l in open(f, errors="replace"):
        if l.startswith("+") and cur is not None:
            cur += " " + l[1:].strip()
            continue
        if cur is not None:
            lines.append(cur)
            cur = None
        if l.upper().startswith(".SUBCKT"):
            cur = l.strip()
    if cur is not None:
        lines.append(cur)
    for l in lines:
        t = l.split()
        pins[t[1]] = [p for p in t[2:] if "=" not in p and p != "/"]

# ---- Verilog ----
src = open(vfile).read()
hdr = re.search(r"module\s+(\w+)\s*\((.*?)\);", src, re.S)
top, ports = hdr.group(1), [p.strip() for p in hdr.group(2).split(",")]

names = {}
def net(n):
    n = n.strip()
    if n.startswith("\\"):
        n = n[1:].strip()
    if n not in names:
        s = re.sub(r"[^A-Za-z0-9_]", "_", n)
        while s in names.values():
            s += "_"
        names[n] = s
    return names[n]

for p in ports:
    names[p] = p

inst_re = re.compile(r"^\s*([A-Za-z_]\w*)\s+(\\\S+|[A-Za-z_]\w*)\s*\((.*?)\);", re.S | re.M)
conn_re = re.compile(r"\.(\w+)\(\s*(\{[^}]*\}|\\\S+\s*|[^)\s]*)\s*\)")
body = src[hdr.end():]
o = [f"* {top} from {vfile}", f".SUBCKT {top} " + " ".join(ports)]
padnet = {}
nc = 0
missing = set()
for m in inst_re.finditer(body):
    cell, name, cb = m.group(1), m.group(2).lstrip("\\").strip(), m.group(3)
    if cell in ("module", "input", "output", "inout", "wire"):
        continue
    if cell not in pins:
        missing.add(cell)
        continue
    c = {}
    for pn, val in conn_re.findall(cb):
        val = val.strip()
        if val.startswith("{"):
            bits = [b for b in val[1:-1].split(",") if b.strip()]
            w = len(bits)
            for i, b in enumerate(bits):
                c[f"{pn}<{w - 1 - i}>"] = net(b)
        elif val:
            c[pn] = net(val)
    if "VNW" in pins[cell]:
        c.setdefault("VNW", c.get("VDD"))
        c.setdefault("VPW", c.get("VSS"))
    nets = []
    for p in pins[cell]:
        if c.get(p) is None:
            nc += 1
            nets.append(f"nc_{nc}")
        else:
            nets.append(c[p])
    iname = re.sub(r"[^A-Za-z0-9_]", "_", name)
    o.append(f"X{iname} " + " ".join(nets) + f" {cell}")
    if cell.startswith("sg13cmos5l_IOPad"):
        sup = {"sg13cmos5l_IOPadVdd": "vdd", "sg13cmos5l_IOPadVss": "vss",
               "sg13cmos5l_IOPadIOVdd": "iovdd", "sg13cmos5l_IOPadIOVss": "iovss"}.get(cell, "pad")
        padnet[name] = c[sup]

for p, n in sorted(padnet.items()):
    o.append(f"XIO_BOND_{p} {n} bondpad5l_70x70")
o.append(".ENDS")
open(out, "w").write("\n".join(o) + "\n")
print(f"{len(o) - 3} instances, {len(padnet)} bondpads, {nc} unconnected pins, cells without CDL: {sorted(missing)}")
