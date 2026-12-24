"""Member 4: draw docs/architecture.png (needs: pip install matplotlib)."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

fig, ax = plt.subplots(figsize=(13, 5.5))
ax.set_xlim(0, 13)
ax.set_ylim(0, 5.5)
ax.axis("off")


def box(x, y, title, detail, color):
    ax.add_patch(plt.Rectangle((x, y), 1.6, 1.1, facecolor=color, edgecolor="#14231F"))
    ax.text(x + .8, y + .75, title, ha="center", weight="bold", fontsize=10)
    ax.text(x + .8, y + .3, detail, ha="center", fontsize=8)


def arrow(a, b):
    ax.annotate("", xy=b, xytext=a, arrowprops={"arrowstyle": "->", "color": "#14231F"})


steps = [("Source files", "4 CSV files", "#E8EEF7"), ("Extract", "schema + profile\nMember 1", "#D9EFE9"),
         ("Validate", "business rules\nMember 2", "#FBEBCB"), ("Transform", "Pandas\nMember 2", "#FBEBCB"),
         ("Load", "upsert chunks\nMember 3", "#E9DFF3"), ("Reconcile", "counts + totals\nMember 4", "#F9DED8"),
         ("Report", "SQL + dashboard\nMember 4", "#F9DED8")]
for i, step in enumerate(steps):
    box(.15 + i * 1.85, 3.3, *step)
    if i:
        arrow((-.1 + i * 1.85, 3.85), (.15 + i * 1.85, 3.85))
box(3.85, 1.0, "Quarantine", "rejected_records\n+ CSV", "#F9DED8")
box(7.55, 1.0, "MySQL", "NovaMart_ETL_DB", "#E8EEF7")
box(9.4, 1.0, "Run log", "etl_run_log\n+ local JSONL", "#E9DFF3")
arrow((4.65, 3.3), (4.65, 2.1))
arrow((8.35, 3.3), (8.35, 2.1))
arrow((8.8, 3.3), (10.2, 2.1))
ax.text(6.5, 5.1, "NovaMart automated ETL pipeline", ha="center", fontsize=15, weight="bold")
ax.text(6.5, .35, "Every stage runs inside one run_id; errors are caught, logged and safe to rerun.",
        ha="center", fontsize=9)
fig.savefig(Path(__file__).resolve().parents[1] / "docs" / "architecture.png", dpi=150, bbox_inches="tight")
