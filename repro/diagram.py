"""Draws figures/offer_diagram.svg: how offers, competing offers and hires interact."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({"font.family": "serif", "mathtext.fontset": "stix",
                     "font.serif": ["Libertinus Serif", "STIXGeneral"], "font.size": 9.5})
BLUE, GREY, INK = "#2C6E8F", "#6B6B6B", "#222222"

fig, ax = plt.subplots(figsize=(6.5, 2.75))
fig.subplots_adjust(0, 0, 1, 1)
ax.set(xlim=(0, 133), ylim=(0, 55))
ax.axis("off")

def box(x, y, w, text, fc="white", ec=INK, color=INK, h=8.5):
    ax.add_patch(plt.Rectangle((x, y - h / 2), w, h, fc=fc, ec=ec, lw=0.9))
    ax.text(x + w / 2, y, text, ha="center", va="center", color=color, linespacing=1.05)

def link(x0, y0, x1, y1, prob):
    ax.annotate("", (x1, y1), (x0, y0), arrowprops=dict(arrowstyle="-|>", lw=0.9, color=INK,
                shrinkA=0, shrinkB=0, mutation_scale=8))
    ax.text((x0 + x1) / 2, (y0 + y1) / 2, prob, ha="center", va="center", color=INK,
            bbox=dict(fc="white", ec="none", pad=1.2))

for x, t in [(38, "Decision-maker"), (69, "Rival"), (103, "Outcome"), (124.5, "Probability")]:
    ax.text(x, 52, t, ha="center", va="center", weight="bold")

box(0.5, 23, 17, "Candidate\narrives")
box(29, 32, 18, "Offer")
box(29, 6, 18, "No offer")
box(60, 43, 18, "No offer")
box(60, 25, 18, "Offer")
link(17.5, 23, 29, 32, "$P$")
link(17.5, 23, 29, 6, "$1-P$")
link(47, 32, 60, 43, "$1-P$")
link(47, 32, 60, 25, "$P$")

hired = dict(fc=BLUE, ec=BLUE, color="white")
missed = dict(fc="white", ec=GREY, color=INK)
box(92, 43, 22, "Hired", **hired)
box(92, 31, 22, "Hired", **hired)
box(92, 19, 22, "Goes to rival", **missed)
box(92, 6, 22, "Not hired", **missed)
link(78, 43, 92, 43, "$1$")
link(78, 25, 92, 31, r"$1/2$")
link(78, 25, 92, 19, r"$1/2$")
link(47, 6, 92, 6, "$1$")
for y, t in [(43, "$P(1-P)$"), (31, "$P^2/2$"), (19, "$P^2/2$"), (6, "$1-P$")]:
    ax.text(124.5, y, t, ha="center", va="center")

out = Path(__file__).resolve().parent / "figures"
out.mkdir(exist_ok=True)
out = Path(__file__).resolve().parent.parent / "report" / "figures"
out.mkdir(parents=True, exist_ok=True)
fig.savefig(out / "offer_diagram.svg")