import os
import matplotlib.pyplot as plt
import numpy as np

# Ensure docs/figures exists
figures_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "docs", "figures"))
os.makedirs(figures_dir, exist_ok=True)
print("Saving figures to:", figures_dir)

# Set consistent matplotlib styling
plt.rcParams['font.sans-serif'] = 'DejaVu Sans'
plt.rcParams['font.family'] = 'sans-serif'
plt.rcParams['figure.titlesize'] = 14
plt.rcParams['axes.titlesize'] = 12
plt.rcParams['axes.labelsize'] = 10
plt.rcParams['xtick.labelsize'] = 9
plt.rcParams['ytick.labelsize'] = 9

# ==========================================
# Graph 1: Resume extraction time (measured)
# ==========================================
fig, ax = plt.subplots(figsize=(6, 4), dpi=200)
categories = ['p50', 'p95', 'max']
values = [4.14, 9.11, 11.06]
bar_color = '#5932ea'

bars = ax.bar(categories, values, color=bar_color, width=0.7)
ax.set_ylabel('ms per resume')
ax.set_title('Resume extraction time (measured)', pad=10)
ax.set_ylim(0, 12)

for bar in bars:
    yval = bar.get_height()
    ax.text(bar.get_x() + bar.get_width()/2.0, yval + 0.2, f'{yval:.2f} ms', ha='center', va='bottom', fontsize=9, fontweight='bold', color='#333333')

plt.tight_layout()
g1_path = os.path.join(figures_dir, "01_resume_extraction_runtime.png")
fig.savefig(g1_path)
plt.close(fig)
print("Saved Graph 1:", g1_path)

# ==========================================================
# Graph 2: Ranking benchmark (synthetic, 80 labelled pairs)
# ==========================================================
fig, ax = plt.subplots(figsize=(8, 4.2), dpi=200)
methods = ['Keyword match', 'TF-IDF cosine', 'SkillLens']
metrics = ['P@3', 'R@3', 'MAP', 'NDCG@5']
data = [
    [0.667, 0.708, 0.750],  # P@3
    [0.854, 0.896, 0.938],  # R@3
    [0.901, 0.944, 0.948],  # MAP
    [0.968, 0.957, 0.966],  # NDCG@5
]

x = np.arange(len(methods))
width = 0.2
colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728']

for i in range(len(metrics)):
    ax.bar(x + (i - 1.5) * width, data[i], width, label=metrics[i], color=colors[i])

ax.set_xticks(x)
ax.set_xticklabels(methods)
ax.set_title('Ranking benchmark (synthetic, 80 labelled pairs)', pad=10)
ax.set_ylim(0, 1.05)
ax.legend(loc='upper left', frameon=True, framealpha=0.9)

plt.tight_layout()
g2_path = os.path.join(figures_dir, "02_ranking_benchmark.png")
fig.savefig(g2_path)
plt.close(fig)
print("Saved Graph 2:", g2_path)

# ==========================================================
# Graph 3: Lowest maintainability files (current)
# ==========================================================
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=200)
files = [
    'jobs.py',
    'recruiter.py',
    'demo_data.py',
    'models.py',
    'question_bank.py',
    'parser.py',
    'impact_report.py',
    'academy_engine.py',
    'resume_structure.py',
    'software_metrics.py',
    'candidates.py'
]
# Maintainability Index values (current)
mi_values = [25.5, 24.8, 24.6, 22.0, 20.9, 20.3, 17.8, 17.9, 12.5, 4.3, 2.1]

y_pos = np.arange(len(files))
ax.barh(y_pos, mi_values, color='#5932ea', height=0.75)
ax.set_yticks(y_pos)
ax.set_yticklabels(files)
ax.set_xlabel('Maintainability index (rank A >= 20)')
ax.set_title('Lowest maintainability files (current)', pad=10)
ax.axvline(x=20, color='gray', linestyle='--', linewidth=1.5, label='Rank A threshold (20)')
ax.set_xlim(0, 28)

for i, v in enumerate(mi_values):
    ax.text(v + 0.3, i, f'{v:.1f}', va='center', fontsize=8, color='#333333')

plt.tight_layout()
g3_path = os.path.join(figures_dir, "03_lowest_maintainability_files.png")
fig.savefig(g3_path)
plt.close(fig)
print("Saved Graph 3:", g3_path)

# ==========================================================
# Graph 4: Before vs After: functions per complexity rank
# ==========================================================
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4.2), dpi=200)
ranks = ['A', 'B', 'C', 'D', 'E', 'F']
rank_colors = ['#059669', '#0284c7', '#ea580c', '#e11d48', '#be123c', '#881337']

# Before: measured prototype baseline
before_counts = [153, 41, 34, 4, 5, 1]
# After: measured current codebase
after_counts = [313, 105, 0, 0, 0, 0]

ax1.bar(ranks, before_counts, color=rank_colors)
ax1.set_title('Before: functions per complexity rank')
ax1.set_xlabel('Rank (A = 1-5 ... F = 41+)')
ax1.set_ylim(0, 340)
for i, v in enumerate(before_counts):
    if v > 0:
        ax1.text(i, v + 4, str(v), ha='center', va='bottom', fontsize=9, fontweight='bold')

ax2.bar(ranks, after_counts, color=rank_colors)
ax2.set_title('After: functions per complexity rank (Refactored)')
ax2.set_xlabel('Rank (A = 1-5 ... F = 41+)')
ax2.set_ylim(0, 340)
for i, v in enumerate(after_counts):
    if v > 0:
        ax2.text(i, v + 4, str(v), ha='center', va='bottom', fontsize=9, fontweight='bold')

plt.tight_layout()
g4_path = os.path.join(figures_dir, "04_complexity_rank_distribution.png")
fig.savefig(g4_path)
fig.savefig(os.path.join(figures_dir, "complexity_distribution.png"))
plt.close(fig)
print("Saved Graph 4:", g4_path)

# ==========================================================
# Graph 5: Complexity of worst functions: before vs after
# ==========================================================
fig, ax = plt.subplots(figsize=(9, 5), dpi=200)

funcs = [
    'extract_contact',
    'calculate_codebase_metrics',
    '_score',
    'compare_with_radon',
    'upload_resume',
    'parse_experience',
    'seed_database',
    'search_candidates',
    'build_report',
    'summary'
]

before_cc = [21, 21, 24, 24, 32, 35, 35, 38, 38, 45]
after_cc = [3, 7, 7, 9, 6, 8, 1, 4, 7, 3]

y = np.arange(len(funcs))
h = 0.38

rects1 = ax.barh(y + h/2, before_cc, h, label='Before', color='#e11d48')
rects2 = ax.barh(y - h/2, after_cc, h, label='After', color='#059669')

ax.set_yticks(y)
ax.set_yticklabels(funcs, fontsize=9)
ax.set_xlabel('Cyclomatic complexity (dashed line = 10)')
ax.set_title('Complexity of the worst functions: before vs after refactoring', pad=10)
ax.axvline(x=10, color='gray', linestyle='--', linewidth=1.5, alpha=0.7)
ax.set_xlim(0, 48)
ax.legend(loc='lower right', frameon=True, framealpha=0.9)

# Value annotations
for i in range(len(funcs)):
    ax.text(before_cc[i] + 0.6, y[i] + h/2, str(before_cc[i]), va='center', fontsize=8, color='#be123c', fontweight='bold')
    ax.text(after_cc[i] + 0.6, y[i] - h/2, str(after_cc[i]), va='center', fontsize=8, color='#047857', fontweight='bold')

plt.tight_layout()
g5_path = os.path.join(figures_dir, "05_worst_functions_before_after.png")
fig.savefig(g5_path)
fig.savefig(os.path.join(figures_dir, "complexity_before_after.png"))
plt.close(fig)
print("Saved Graph 5:", g5_path)

# ==========================================================
# Graph 6: Key complexity metrics
# ==========================================================
fig, ax = plt.subplots(figsize=(8.5, 4.5), dpi=200)

metrics_labels = [
    'Average cyclomatic complexity',
    'Maximum cyclomatic complexity',
    'Funcs CC > 10',
    'Funcs CC > 20'
]

before_vals = [6.27, 45, 44, 10]
after_vals = [3.94, 9, 0, 0]

x = np.arange(len(metrics_labels))
w = 0.35

rects1 = ax.bar(x - w/2, before_vals, w, label='Before', color='#e11d48')
rects2 = ax.bar(x + w/2, after_vals, w, label='After', color='#059669')

ax.set_xticks(x)
ax.set_xticklabels(metrics_labels, fontsize=8.5)
ax.set_title('Key complexity metrics (Before vs After Refactor)', pad=10)
ax.set_ylim(0, 50)
ax.legend(loc='upper right', frameon=True, framealpha=0.9)

for r in rects1:
    h_ = r.get_height()
    ax.text(r.get_x() + r.get_width()/2.0, h_ + 0.8, f'{h_}', ha='center', va='bottom', fontsize=8.5, fontweight='bold', color='#be123c')

for r in rects2:
    h_ = r.get_height()
    ax.text(r.get_x() + r.get_width()/2.0, h_ + 0.8, f'{h_}', ha='center', va='bottom', fontsize=8.5, fontweight='bold', color='#047857')

plt.tight_layout()
g6_path = os.path.join(figures_dir, "06_key_complexity_metrics.png")
fig.savefig(g6_path)
fig.savefig(os.path.join(figures_dir, "metrics_before_after.png"))
plt.close(fig)
print("Saved Graph 6:", g6_path)

print("All 6 graphs successfully generated!")
