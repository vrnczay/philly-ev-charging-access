"""Convert a projected OSMnx GraphML file to compact arrays (node x/y, edge u/v/length) for fast reuse."""
import sys
import numpy as np
from lxml import etree

src, dst = sys.argv[1], sys.argv[2]
keys = {}
ids, xs, ys, us, vs, ls = [], [], [], [], [], []
ns = "{http://graphml.graphdrawing.org/xmlns}"
for ev, el in etree.iterparse(src, events=("end",), tag=(ns + "key", ns + "node", ns + "edge")):
    tag = el.tag[len(ns):]
    if tag == "key":
        keys[(el.get("for"), el.get("attr.name"))] = el.get("id")
    elif tag == "node":
        d = {c.get("key"): c.text for c in el}
        ids.append(int(el.get("id"))); xs.append(float(d[keys[("node", "x")]])); ys.append(float(d[keys[("node", "y")]]))
    else:
        d = {c.get("key"): c.text for c in el}
        us.append(int(el.get("source"))); vs.append(int(el.get("target"))); ls.append(float(d[keys[("edge", "length")]]))
    el.clear()
    while el.getprevious() is not None:
        del el.getparent()[0]
np.savez_compressed(dst, ids=np.array(ids, dtype=np.int64), x=np.array(xs), y=np.array(ys),
                    u=np.array(us, dtype=np.int64), v=np.array(vs, dtype=np.int64), length=np.array(ls))
print(len(ids), "nodes", len(us), "edges")
