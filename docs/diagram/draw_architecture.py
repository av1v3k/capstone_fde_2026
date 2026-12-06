"""Draws architecture.jpeg from a fixed description of the code.

Needs matplotlib (pip install matplotlib). Run from the repo folder: python docs/diagram/draw_architecture.py
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

C = {"offline": "#3B3FA8", "ml": "#1E7F5C", "gate": "#C25A12", "llm": "#7A35C4", "store": "#B5651D",
     "auto": "#1E7F5C", "person": "#B42323", "entry": "#1F6E9E", "obs": "#2F3B4C", "graph": "#2F3B4C"}
fig = plt.figure(figsize=(26, 17.2), dpi=100)
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 260); ax.set_ylim(0, 172); ax.axis("off")


def band(x, y, w, h, title, colour):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.5", fc="#F6F7FB", ec="#C9CDD8", lw=1.2))
    ax.text(x + 1.5, y + h - 1.3, title, fontsize=13, weight="bold", color="white", va="top",
            bbox=dict(boxstyle="round,pad=0.35", fc=colour, ec="none"))


def box(x, y, w, h, title, code, lines, colour, tag=None):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.8", fc="white", ec=colour, lw=1.6))
    ax.add_patch(FancyBboxPatch((x, y + h - 0.9), w, 0.9, boxstyle="square,pad=0", fc=colour, ec=colour))
    ax.text(x + 1, y + h - 2.4, title, fontsize=12.5, weight="bold", va="top", color="#111")
    if tag:
        ax.text(x + w - 1, y + h - 2.4, tag, fontsize=9, weight="bold", va="top", ha="right", color="white",
                bbox=dict(boxstyle="round,pad=0.25", fc=colour, ec="none"))
    ax.text(x + 1, y + h - 5.0, code, fontsize=9.5, family="monospace", va="top", color=colour)
    ax.text(x + 1, y + h - 7.2, "\n".join(lines), fontsize=9.6, va="top", color="#333", linespacing=1.45)


def arrow(a, b, colour="#444", label=None, style="-", rad=0.0, lx=0, ly=0):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=14, color=colour, lw=1.6, ls=style,
                                 connectionstyle=f"arc3,rad={rad}", shrinkA=0, shrinkB=0))
    if label:
        ax.text((a[0] + b[0]) / 2 + lx, (a[1] + b[1]) / 2 + ly, label, fontsize=9, ha="center", va="center", color=colour,
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=colour, lw=0.8))


def path(points, colour, style="-", label=None, at=0, dx=0, dy=1.6):
    """Straight-line route with an arrow head at the end, so lines go around boxes."""
    xs, ys = zip(*points)
    ax.plot(xs[:-1] + (xs[-1],), ys[:-1] + (ys[-1],), color=colour, lw=1.6, ls=style, solid_capstyle="round")
    ax.add_patch(FancyArrowPatch(points[-2], points[-1], arrowstyle="-|>", mutation_scale=14, color=colour, lw=0,
                                 shrinkA=0, shrinkB=0))
    if label:
        (x1, y1), (x2, y2) = points[at], points[at + 1]
        ax.text((x1 + x2) / 2 + dx, (y1 + y2) / 2 + dy, label, fontsize=9, ha="center", va="center", color=colour,
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=colour, lw=0.8))


ax.text(4, 168.5, "CloudServe Support Resolution — Architecture as built", fontsize=26, weight="bold", va="top", color="#14213D")
ax.text(4, 163.6, "From src/, evaluation/, prompts/, monitoring/ and .github/ on develop  ·  LangGraph runs the ticket steps, "
        "LangChain runs prompts, model calls and search  ·  clf-v1.1 · route-v1.1 · guardrails-v1.3",
        fontsize=12, va="top", color="#555")
for i, (k, n) in enumerate([("offline", "Offline build"), ("ml", "Embeddings / ML"), ("gate", "Checks / gates"),
                            ("llm", "Model calls"), ("auto", "Sent reply"), ("person", "To a person"), ("entry", "Entry points")]):
    ax.text(150 + i * 15.5, 167.5, "■ " + n, fontsize=10, color=C[k], va="top")

# 1. Offline
band(3, 129, 254, 30, "1. OFFLINE: INDEX AND TRAIN", C["offline"])
box(6, 131, 38, 22, "Help articles", "DATA_DIR/documentation.json", ["29 reviewed articles", "Whole article per entry (D-02)"], C["store"], "INPUT")
box(50, 131, 46, 22, "Search index (LangChain)", "src/retrieve.py · Retriever", ["Chroma, cosine, all-MiniLM-L6-v2", "BM25 word index, built in memory", "Saved in storage/chroma"], C["ml"], "HYBRID")
box(110, 131, 40, 22, "Development tickets", "DATA_DIR/development_tickets.json", ["500 labelled tickets", "Grouped by text for testing"], C["store"], "INPUT")
box(156, 131, 48, 22, "Classifier training", "scripts/train_classifier.py", ["MiniLM + logistic regression", "Isotonic calibration, 3 heads:", "intent · urgency · P(auto)", "Threshold chosen at 3:1 cost"], C["ml"])
box(210, 131, 44, 22, "Saved model", "storage/models/", ["classifier.joblib", "thresholds.json (P(auto) 0.65)", "docs/classifier_report.md"], C["store"], "ARTIFACT")
arrow((44, 142), (50, 142)); arrow((150, 142), (156, 142)); arrow((204, 142), (210, 142))

# 2. Entry
band(3, 40, 44, 86, "2. ENTRY POINTS", C["entry"])
box(5, 96, 40, 25, "FastAPI", "src/api.py (port 8000)", ["POST /tickets (labels removed)", "GET /queue · POST /queue/{id}/done", "POST /corrections · GET /corrections", "GET /health · /metrics/"], C["entry"], "HTTP")
box(5, 69, 40, 24, "Evaluation harness", "evaluation/harness.py", ["--input file --output folder", "--pace seconds, --metrics-port", "Labels used only for scoring", "Writes metrics.md and decisions.db"], C["entry"], "BATCH")
box(5, 42, 40, 24, "Settings", "src/config.py + .env", ["Model order: Groq, then OpenRouter", "Kill switch: storage/AUTO_RESPOND_OFF", "REVIEW_MODE=all: person approves", "Intent floor 0.80 · search cut 0.30"], C["obs"], "CONFIG")

# 3. LangGraph
band(50, 40, 160, 86, "3. LANGGRAPH TICKET GRAPH  (src/pipeline.py · StateGraph)", C["graph"])
W, H = 29, 22
row1 = [("1. read_ticket", "src/ingest.py", ["4 channels into one Ticket", "Bad input marked, never raised"], C["obs"], "FR-01"),
        ("2. classify", "src/classify.py", ["Intent, urgency, P(auto)", "Confidence + 3 alternatives"], C["ml"], "FR-02"),
        ("3. retrieve", "src/retrieve.py", ["Chroma + BM25, joined by rank", "Score below 0.30 dropped"], C["ml"], "FR-04"),
        ("4. check_input", "src/guardrails.py", ["Text that gives orders", "→ block before any model call"], C["gate"], "FR-07"),
        ("5. first_gate", "src/route.py · pre_route", ["Kill switch, must-not topic,", "money back, 0.80, P(auto) 0.65,", "at least 1 article"], C["gate"], "FR-05")]
for i, r in enumerate(row1):
    box(53 + i * 31, 99, W, H, *r)
for i in range(4):
    arrow((53 + i * 31 + W, 110), (53 + (i + 1) * 31, 110))
row2 = [("6. draft", "src/generate.py · PR-01", ["LangChain chain: prompt → model", "Up to 3 articles, citations", "Groq → OpenRouter, saved answers"], C["llm"], "FR-06"),
        ("7. check_reply", "guardrails.check_output", ["Private data, names, addresses", "Grounding, numbers, leaks,", "promises, follow-up, 0.80"], C["gate"], "FR-07"),
        ("8. send_check", "src/pipeline.py", ["Kill switch checked again", "REVIEW_MODE → a person"], C["gate"], None),
        ("9. reply", "generate.final_reply", ["Answer + sources +", "'drafted automatically'"], C["auto"], "SEND")]
xs = [53, 84, 115, 146]
for x, r in zip(xs, row2):
    box(x, 70, W, H, *r)
for a, b in zip(xs, xs[1:]):
    arrow((a + W, 81), (b, 81))
path([(180, 99), (180, 96.8), (67.5, 96.8), (67.5, 92)], C["gate"], label="may answer", at=1, dx=-30, dy=0)
box(177, 70, 30, 22, "hand_over", "src/escalate.py · PR-02", ["Summary, sources, draft,", "reasons, guardrail findings", "Template if model is down"], C["person"], "FR-08")
arrow((191, 99), (191, 92), C["person"], "to a person", lx=-8, ly=1.7)
ax.text(53, 66.3, "Steps 6, 7 and 8 also go to hand_over when the answer is unsure, blocked or not allowed",
        fontsize=9.5, ha="left", color=C["person"])
box(53, 43, 70, 19, "safety", "pipeline._safe → safety", ["Any step that fails keeps earlier results,", "goes to a person with reason 'internal error'.", "Nothing stops the run (A11)."], C["person"], "A11")
box(127, 43, 80, 19, "record", "logging_store.DecisionLog", ["One row per step and one final row per ticket:", "prediction, confidence, sources, threshold, action,", "reason, check results, prompt version, requirements"], C["store"], "FR-09")
arrow((160, 70), (160, 62), C["store"]); arrow((192, 70), (192, 62), C["store"]); arrow((123, 52), (127, 52), C["store"])

# 4. Outcomes
band(213, 40, 44, 86, "4. OUTCOMES", C["auto"])
box(216, 96, 38, 25, "Sent reply", "auto_respond", ["Passed both gates and all checks", "Cites only found articles", "Says it was drafted automatically"], C["auto"], "AUTO")
box(216, 67, 38, 25, "Waiting list", "person_queue · GET /queue", ["escalate or block", "Most urgent first", "Closed by a person with an outcome"], C["person"], "PERSON")
box(216, 42, 38, 21, "Corrections", "POST /corrections", ["Right topic, route or answer", "Read by a person before", "any retraining"], C["llm"], "FEEDBACK")
path([(170, 92), (170, 94.3), (212.5, 94.3), (212.5, 108), (216, 108)], C["auto"], label="answer sent", at=1, dx=14, dy=0); arrow((207, 81), (216, 79), C["person"])
arrow((235, 67), (235, 63), C["llm"])

# 5. Persistence and monitoring
band(3, 3, 254, 34, "5. STORAGE, MONITORING, EVALUATION AND AUTOMATION", C["obs"])
box(6, 5, 58, 25, "SQLite (decisions.db)", "storage/ or each run folder", ["decisions: every step, reconciled per run", "person_queue: tickets for people", "corrections: feedback from people", "Saved model answers: storage/llm_cache"], C["store"], "FR-09")
box(69, 5, 58, 25, "Prometheus and Grafana", "src/monitoring.py · monitoring/", ["Tickets by channel and outcome", "Reply time (median, 95%), check blocks,", "provider failures, confidence spread", "docker compose, localhost only"], C["obs"], "METRICS")
box(132, 5, 58, 25, "Evaluation reports", "evaluation/results/<run>/", ["metrics.md / .json, replies, queue", "Volume, business, technical, governance", "Fairness by plan, region, language,", "length and channel; calibration"], C["entry"], "FR-10")
box(195, 5, 59, 25, "GitHub Actions", ".github/workflows/", ["ci.yml: 107 tests + key check", "commitlint.yml: commit messages", "pr-title-descriptions.yml: PR text", "changelog.yml: changelog.md on develop"], C["obs"], "CI")
arrow((45, 108), (53, 108), C["entry"]); arrow((45, 81), (53, 104), C["entry"], rad=0.1)
arrow((90, 131), (138, 121), C["ml"], "search index", style="--", lx=6)
arrow((222, 131), (108, 121), C["ml"], "model + threshold", style="--", lx=28, ly=2.6)
path([(167, 43), (167, 33.2), (35, 33.2), (35, 30)], C["store"], "--", label="every decision", at=1, dx=40)
path([(235, 42), (235, 33.2), (167, 33.2)], C["llm"], "--")
fig.savefig("architecture.jpeg", dpi=100, pil_kwargs={"quality": 92})
