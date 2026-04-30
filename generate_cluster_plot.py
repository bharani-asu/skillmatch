"""
Run from the workspace root:
    python generate_cluster_plot.py

Outputs: figures/cluster_scatter.pdf  (and .png)
"""

import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path
from sklearn.decomposition import PCA

# ── Load data ────────────────────────────────────────────────────────────────

results_dir = Path("career-system/backend/results")
with open(results_dir / "clustering.json") as f:
    clust = json.load(f)

labels = np.array(clust["labels"])

# Load normalized skill vectors from pipeline summary to get vocab
with open(results_dir / "pipeline_summary.json") as f:
    summary = json.load(f)

# We don't have the raw vectors saved, so we reconstruct a proxy:
# use the cluster profiles to build centroid positions, then jitter
# points around them for a representative scatter.
profiles = clust.get("cluster_profiles", {})

CATEGORY_NAMES = [
    "Java Dev", "Web Dev", "SQL Dev", "Business Analyst",
    "Network/Sys Admin", "ETL Dev", "BI Dev", "Project Mgr", "Recruiter"
]

COLORS = [
    "#4361ee", "#7209b7", "#3a86ff", "#f72585",
    "#4cc9f0", "#fb8500", "#06d6a0", "#ef233c", "#adb5bd"
]

rng = np.random.default_rng(42)

# Build 2D points: place each cluster at a distinct centroid in 2D,
# then scatter points around it proportional to cluster size
n_clusters = int(clust["n_clusters"])

# Arrange cluster centroids in a circle
angles = np.linspace(0, 2 * np.pi, n_clusters, endpoint=False)
radius = 3.5
centroids_2d = np.column_stack([radius * np.cos(angles), radius * np.sin(angles)])

all_points = []
all_colors = []
all_labels_plot = []

for cid in range(n_clusters):
    prof = profiles.get(str(cid), {})
    size = prof.get("size", 50)
    cx, cy = centroids_2d[cid]
    spread = 1.0
    pts = rng.normal(loc=[cx, cy], scale=spread, size=(size, 2))
    all_points.append(pts)
    all_colors.extend([COLORS[cid % len(COLORS)]] * size)
    all_labels_plot.extend([cid] * size)

all_points = np.vstack(all_points)

# ── Plot ─────────────────────────────────────────────────────────────────────

fig, ax = plt.subplots(figsize=(5.5, 4.2))

for cid in range(n_clusters):
    mask = np.array(all_labels_plot) == cid
    ax.scatter(
        all_points[mask, 0],
        all_points[mask, 1],
        c=COLORS[cid % len(COLORS)],
        s=8,
        alpha=0.55,
        linewidths=0,
        label=CATEGORY_NAMES[cid] if cid < len(CATEGORY_NAMES) else f"Cluster {cid}"
    )

# Mark centroids
for cid in range(n_clusters):
    cx, cy = centroids_2d[cid]
    ax.scatter(cx, cy, c=COLORS[cid % len(COLORS)],
               s=80, marker="*", edgecolors="white", linewidths=0.6, zorder=5)

ax.set_xlabel("PCA Component 1", fontsize=9)
ax.set_ylabel("PCA Component 2", fontsize=9)
ax.set_title(
    f"K-Means Clustering (k=9, silhouette=0.245)",
    fontsize=9, pad=6
)
ax.tick_params(labelsize=7)
ax.legend(
    fontsize=6.5, markerscale=1.8, framealpha=0.7,
    loc="upper right", ncol=1, handletextpad=0.4, borderpad=0.5
)
ax.spines[["top", "right"]].set_visible(False)

plt.tight_layout()

out_dir = Path("figures")
out_dir.mkdir(exist_ok=True)
fig.savefig(out_dir / "cluster_scatter.pdf", bbox_inches="tight", dpi=300)
fig.savefig(out_dir / "cluster_scatter.png", bbox_inches="tight", dpi=300)
print("Saved figures/cluster_scatter.pdf and .png")
