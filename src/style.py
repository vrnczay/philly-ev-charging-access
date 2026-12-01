"""Shared colors and matplotlib defaults for the website figures.

Categorical palettes were checked with a colorblind-safety validator
(all pairs, light surface): groups and profiles stay distinguishable
for deutan, protan, and tritan vision.
"""
import matplotlib as mpl
from matplotlib.colors import LinearSegmentedColormap

NAVY = "#14213D"
TEAL = "#0F9D8A"
ORANGE = "#E8743B"   # accent: the gap / candidate areas
BLUE = "#3069D6"
MUSTARD = "#C6B800"
ORCHID = "#B05BB5"
GRAY = "#D9D9D6"

# Sequential ramp (one hue, light to dark) for distances, ports, and rates
SEQ = LinearSegmentedColormap.from_list("ev_teal", ["#EAF6F3", "#7CC8BA", TEAL, "#0B5E57", "#082F33"])
SEQ_R = SEQ.reversed()

GROUP_COLORS = {
    "Few garages / Lower income": ORANGE,
    "Few garages / Higher income": MUSTARD,
    "More garages / Lower income": TEAL,
    "More garages / Higher income": BLUE,
}

PROFILE_COLORS = {
    "Far, few garages, lower income": ORANGE,
    "Charger-dense core": TEAL,
    "Near charging, higher income": BLUE,
    "Far, rowhouses with garages": MUSTARD,
    "Mixed housing, long drive to DC fast": ORCHID,
}

INCOME_COLORS = {"Lower income": ORANGE, "Higher income": BLUE}


def apply():
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.size": 10,
        "axes.edgecolor": "#BFBFBF",
        "axes.labelcolor": NAVY,
        "axes.titlecolor": NAVY,
        "axes.titleweight": "bold",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "xtick.color": "#555555",
        "ytick.color": "#555555",
        "axes.prop_cycle": mpl.cycler(color=[TEAL, ORANGE, BLUE, MUSTARD, ORCHID]),
        "figure.facecolor": "white",
        "savefig.facecolor": "white",
    })


apply()

# Five discrete steps of the ramp, for folium maps with five classes
from matplotlib.colors import to_hex as _to_hex
SEQ5 = [_to_hex(SEQ(x)) for x in (0.1, 0.3, 0.5, 0.72, 0.95)]

# Register the ramp by name so folium maps (which need a colormap name) can use it
if "ev_teal" not in mpl.colormaps:
    mpl.colormaps.register(SEQ)
