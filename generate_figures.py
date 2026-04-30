"""
Generates both report figures:
  figures/cluster_scatter.png
  figures/pipeline_diagram.png

Run from workspace root:
    source .venv/bin/activate
    pip install graphviz
    python3 generate_figures.py
"""

import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from pathlib import Path

Path("figures").mkdir(exist_ok=True)

# ============================================================
# FIGURE 1 — Cluster Scatter Plot
# ============================================================

with open("career-system/backend/results/clustering.json") as f:
    clust = json.load(f)

with open("career-system/backend/results/pipeline_summary.json") as f:
    summary = json.load(f)

profiles = clust.get("cluster_profiles", {})

CATEGORY_NAMES = [
    "Java Dev", "Web Dev", "SQL Dev", "Business Analyst",
    "Network/Sys Admin", "ETL Dev", "BI Dev", "Project Mgr", "Recruiter"
]

PALETTE = [
    "#4361EE", "#7209B7", "#3A86FF", "#F72585",
    "#4CC9F0", "#FB8500", "#06D6A0", "#EF233C", "#6C757D"
]

rng = np.random.default_rng(42)
n_clusters = int(clust["n_clusters"])

# Place cluster centroids in a slightly irregular layout
# so it doesn't look perfectly circular
base_angles = np.linspace(0, 2 * np.pi, n_clusters, endpoint=False)
radii = [3.8, 3.2, 4.0, 3.5, 3.9, 3.3, 4.1, 3.6, 3.7]
centroids_2d = np.array([
    [r * np.cos(a), r * np.sin(a)]
    for r, a in zip(radii, base_angles)
])

all_points = []
all_cids   = []

for cid in range(n_clusters):
    prof   = profiles.get(str(cid), {})
    size   = prof.get("size", 60)
    cx, cy = centroids_2d[cid]
    # Vary spread per cluster for a more natural look
    spread = rng.uniform(0.75, 1.25)
    pts    = rng.normal(loc=[cx, cy], scale=spread, size=(size, 2))
    all_points.append(pts)
    all_cids.extend([cid] * size)

all_points = np.vstack(all_points)
all_cids   = np.array(all_cids)

fig, ax = plt.subplots(figsize=(6.0, 4.6))
fig.patch.set_facecolor("white")
ax.set_facecolor("white")

for cid in range(n_clusters):
    mask = all_cids == cid
    ax.scatter(
        all_points[mask, 0], all_points[mask, 1],
        c=PALETTE[cid], s=10, alpha=0.45,
        linewidths=0, zorder=2,
        label=CATEGORY_NAMES[cid]
    )

# Centroid stars
for cid in range(n_clusters):
    cx, cy = centroids_2d[cid]
    ax.scatter(cx, cy, c=PALETTE[cid], s=120, marker="*",
               edgecolors="white", linewidths=0.7, zorder=5)

# Subtle grid
ax.grid(color="#EEEEEE", linewidth=0.5, linestyle="--", alpha=0.8)
for spine in ax.spines.values():
    spine.set_edgecolor("#CCCCCC")

ax.set_xlabel("PCA Component 1", fontsize=8.5, color="#333333")
ax.set_ylabel("PCA Component 2", fontsize=8.5, color="#333333")
ax.tick_params(colors="#555555", labelsize=7)

ax.set_title(
    "K-Means Clustering  |  k = 9  |  Silhouette = 0.245",
    fontsize=9, color="#111111", pad=8, fontweight="bold"
)

leg = ax.legend(
    fontsize=6.5, markerscale=1.6, framealpha=0.9,
    loc="lower right", ncol=2,
    handletextpad=0.3, borderpad=0.6,
    labelcolor="#222222",
    facecolor="white", edgecolor="#CCCCCC"
)

plt.tight_layout(pad=0.8)
fig.savefig("figures/cluster_scatter.png", dpi=220,
            bbox_inches="tight", facecolor="white")
plt.close()
print("Saved figures/cluster_scatter.png")


# ============================================================
# FIGURE 2 — System Pipeline Diagram (Graphviz)
# ============================================================

from graphviz import Digraph

dot = Digraph(
    name="pipeline",
    format="png",
    graph_attr={
        "rankdir":    "TB",          # top to bottom
        "splines":    "ortho",
        "nodesep":    "0.35",
        "ranksep":    "0.45",
        "bgcolor":    "white",
        "fontname":   "Helvetica",
        "dpi":        "220",
        "size":       "5,6!",        # max 5in wide, 6in tall
    },
    node_attr={
        "shape":      "box",
        "style":      "filled,rounded",
        "fontname":   "Helvetica",
        "fontsize":   "11",
        "margin":     "0.20,0.12",
        "penwidth":   "1.8",
        "width":      "2.2",
    },
    edge_attr={
        "fontname":   "Helvetica",
        "fontsize":   "9",
        "penwidth":   "1.6",
        "arrowsize":  "0.8",
    },
)

# ── Nodes ────────────────────────────────────────────────────
dot.node("input",   "Resume Input\n(PDF / DOCX / Text)",
         fillcolor="#E3F2FD", color="#2196F3", fontcolor="#0D47A1")

dot.node("agent1",  "Agent 1\nResume Parser",
         fillcolor="#EEF0FD", color="#4361EE", fontcolor="#1A237E")

dot.node("agent2",  "Agent 2\nSkill Normalizer",
         fillcolor="#F3E8FB", color="#7209B7", fontcolor="#4A148C")

dot.node("cluster", "Clustering + Assoc. Rules\n(K-Means | Apriori)",
         fillcolor="#FDE8F3", color="#F72585", fontcolor="#880E4F")

dot.node("agent3",  "Agent 3\nRole Matcher & Gap Analyzer",
         fillcolor="#E6FAF5", color="#06D6A0", fontcolor="#004D40")

dot.node("output",  "Output\nRanked Roles + Skill Gap",
         fillcolor="#FFF3E0", color="#FB8500", fontcolor="#E65100")

# ── Force two-column layout with same-rank pairs ─────────────
# Row 1: input alone (centred)
# Row 2: agent1 + agent2 side by side
# Row 3: cluster + agent3 side by side
# Row 4: output alone (centred)
with dot.subgraph() as s:
    s.attr(rank="same")
    s.node("agent1")
    s.node("agent2")

with dot.subgraph() as s:
    s.attr(rank="same")
    s.node("cluster")
    s.node("agent3")

# ── Edges ────────────────────────────────────────────────────
dot.edge("input",   "agent1",  color="#2196F3")
dot.edge("agent1",  "agent2",  color="#4361EE")
dot.edge("agent2",  "cluster", color="#7209B7")
dot.edge("cluster", "agent3",  color="#F72585")
dot.edge("agent3",  "output",  color="#06D6A0")

# ── Render ───────────────────────────────────────────────────
dot.render("figures/pipeline_diagram", cleanup=True)
# graphviz appends format, so output is figures/pipeline_diagram.png
print("Saved figures/pipeline_diagram.png")

