"""Architecture diagrams as code.

Draws each diagram as SVG, then uses Playwright (already a project dependency) to export
PNG files and one combined PDF:

    uv run python docs/architecture/build.py

Outputs (next to this file): svg/*.svg, png/*.png, architecture.pdf
"""

from __future__ import annotations

from dataclasses import dataclass, field
from html import escape
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).parent
FONT = "'Segoe UI', Inter, 'Helvetica Neue', Arial, sans-serif"
MONO = "'Cascadia Code', Consolas, 'SFMono-Regular', monospace"
INK = "#1F2937"
MUTED = "#6B7280"
LINE = "#4B5563"

# kind -> (fill, stroke/accent)
KINDS = {
    "gh": ("#F3F4F6", "#24292F"),
    "k8s": ("#EEF3FD", "#326CE5"),
    "pw": ("#ECF8EE", "#2E8B3A"),
    "fw": ("#ECFEFF", "#0E7490"),
    "ai": ("#FDF1EB", "#C2410C"),
    "mcp": ("#F4EFFE", "#6D28D9"),
    "data": ("#FFF8E6", "#B45309"),
    "app": ("#FEF2F2", "#B91C1C"),
    "ext": ("#FFFFFF", "#6B7280"),
}
LEGEND = [
    ("gh", "GitHub / CI"),
    ("k8s", "Kubernetes"),
    ("pw", "Playwright / tests"),
    ("fw", "Framework code"),
    ("ai", "AI / LLM provider"),
    ("mcp", "MCP / agent"),
    ("data", "Artifacts / data"),
    ("app", "App under test"),
]


def text_width(s: str, size: float) -> float:
    return len(s) * size * 0.56


@dataclass
class Diagram:
    slug: str
    title: str
    subtitle: str
    caption: str
    width: int
    height: int
    parts: list[str] = field(default_factory=list)
    colors: set[str] = field(default_factory=set)

    # ---------- primitives ----------
    def add(self, s: str) -> None:
        self.parts.append(s)

    def text(self, x, y, s, size=14, color=INK, weight=400, anchor="start", font=FONT) -> None:
        self.add(
            f'<text xml:space="preserve" x="{x}" y="{y}" font-family="{font}" font-size="{size}" '
            f'fill="{color}" font-weight="{weight}" text-anchor="{anchor}">{escape(s)}</text>'
        )

    def box(
        self, x, y, w, h, title, lines=(), kind="ext", dashed=False, center=False, title_size=16, title_dx=0
    ):
        fill, stroke = KINDS[kind]
        dash = ' stroke-dasharray="7 5"' if dashed else ""
        self.add(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="1.6"{dash}/>'
        )
        if not dashed:
            self.add(f'<rect x="{x}" y="{y + 8}" width="5" height="{h - 16}" rx="2.5" fill="{stroke}"/>')
        tx, anchor = (x + w / 2, "middle") if center else (x + 18, "start")
        self.text(tx + title_dx, y + 27, title, size=title_size, color=stroke, weight=650, anchor=anchor)
        for i, line in enumerate(lines):
            self.text(tx, y + 50 + i * 20, line, size=13.5, color=INK, anchor=anchor)

    def pill(self, x, y, w, h, label, kind="ext"):
        fill, stroke = KINDS[kind]
        self.add(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h / 2}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="1.4"/>'
        )
        self.text(x + w / 2, y + h / 2 + 5, label, size=13.5, color=stroke, weight=600, anchor="middle")

    def group(self, x, y, w, h, label, kind="ext", label_right=False, dashed=False):
        fill, stroke = KINDS[kind]
        dash = ' stroke-dasharray="8 6"' if dashed else ""
        self.add(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="{fill}" fill-opacity="0.55" '
            f'stroke="{stroke}" stroke-width="1.4"{dash}/>'
        )
        cw = text_width(label, 13) + 24
        cx = x + w - cw - 14 if label_right else x + 14
        self.add(f'<rect x="{cx}" y="{y - 13}" width="{cw}" height="26" rx="13" fill="{stroke}"/>')
        self.text(cx + cw / 2, y + 5, label, size=13, color="#FFFFFF", weight=600, anchor="middle")

    def note(self, cx, y, lines, w=None):
        w = w or max(text_width(s, 13) for s in lines) + 28
        h = 16 + 19 * len(lines)
        self.add(
            f'<rect x="{cx - w / 2}" y="{y}" width="{w}" height="{h}" rx="6" fill="#FFFBEB" '
            f'stroke="#D97706" stroke-width="1.2"/>'
        )
        for i, s in enumerate(lines):
            self.text(cx, y + 24 + i * 19, s, size=13, color="#92400E", anchor="middle")

    def badge(self, cx, cy, n, kind="gh"):
        _, stroke = KINDS[kind]
        self.add(f'<circle cx="{cx}" cy="{cy}" r="14" fill="{stroke}"/>')
        self.text(cx, cy + 5, str(n), size=14, color="#FFFFFF", weight=700, anchor="middle")

    def arrow(self, pts, label=None, lpos=None, dashed=False, color=LINE, size=13, both=False):
        self.colors.add(color)
        mid = color.lstrip("#")
        d = "M" + " L".join(f"{x},{y}" for x, y in pts)
        dash = ' stroke-dasharray="6 5"' if dashed else ""
        start = f' marker-start="url(#a-{mid})"' if both else ""
        self.add(
            f'<path d="{d}" fill="none" stroke="{color}" stroke-width="1.8"{dash}'
            f'{start} marker-end="url(#a-{mid})" stroke-linejoin="round"/>'
        )
        if label:
            lines = [label] if isinstance(label, str) else list(label)
            if lpos is None:
                segs = list(zip(pts, pts[1:], strict=False))
                (x1, y1), (x2, y2) = max(segs, key=lambda s: abs(s[1][0] - s[0][0]) + abs(s[1][1] - s[0][1]))
                lpos = ((x1 + x2) / 2, (y1 + y2) / 2)
            self.label(lpos[0], lpos[1], lines, size)

    def label(self, cx, cy, lines, size=13, color=INK):
        w = max(text_width(s, size) for s in lines) + 14
        h = len(lines) * (size + 5) + 6
        self.add(
            f'<rect x="{cx - w / 2}" y="{cy - h / 2}" width="{w}" height="{h}" rx="4" fill="#FFFFFF" '
            f'fill-opacity="0.95"/>'
        )
        for i, s in enumerate(lines):
            y = cy - h / 2 + 3 + (i + 1) * (size + 5) - 4
            self.text(cx, y, s, size=size, color=color, anchor="middle")

    def legend(self, y, kinds=None):
        items = [(k, n) for k, n in LEGEND if kinds is None or k in kinds]
        x = self.width - 40 - sum(26 + text_width(n, 12.5) + 14 for _, n in items) + 14
        for k, name in items:
            fill, stroke = KINDS[k]
            self.add(
                f'<rect x="{x}" y="{y - 11}" width="14" height="14" rx="3" fill="{fill}" '
                f'stroke="{stroke}" stroke-width="1.6"/>'
            )
            self.text(x + 20, y + 1, name, size=12.5, color=MUTED)
            x += 26 + text_width(name, 12.5) + 14

    # ---------- sequence-diagram helpers ----------
    def lifeline(self, x, top, bottom, title, kind, w=196):
        self.box(x - w / 2, top, w, 54, title, (), kind=kind, center=True, title_size=15)
        self.add(
            f'<line x1="{x}" y1="{top + 54}" x2="{x}" y2="{bottom}" stroke="#9CA3AF" '
            f'stroke-width="1.4" stroke-dasharray="5 5"/>'
        )

    def msg(self, x1, x2, y, lines, dashed=False, n=None, color=LINE):
        lines = [lines] if isinstance(lines, str) else list(lines)
        self.arrow([(x1, y), (x2 - (6 if x2 > x1 else -6), y)], dashed=dashed, color=color)
        cx = (x1 + x2) / 2
        h = len(lines) * 18 + 6
        self.label(cx, y - 6 - h / 2, lines, size=13)
        if n is not None:
            bx = min(x1, x2) + 16
            self.add(f'<circle cx="{bx}" cy="{y - 13}" r="10" fill="{color}"/>')
            self.text(bx, y - 9, str(n), size=11.5, color="#FFFFFF", weight=700, anchor="middle")

    def frame(self, x, y, w, h, tag):
        self.add(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="none" stroke="#9CA3AF" '
            f'stroke-width="1.4"/>'
        )
        tw = text_width(tag, 13) + 22
        self.add(f'<path d="M{x},{y} h{tw} v18 l-10,10 h-{tw - 10} z" fill="#E5E7EB" stroke="#9CA3AF"/>')
        self.text(x + 9, y + 19, tag, size=13, color=INK, weight=600)

    # ---------- output ----------
    def svg(self) -> str:
        markers = "".join(
            f'<marker id="a-{c.lstrip("#")}" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="8" '
            f'markerHeight="8" orient="auto-start-reverse">'
            f'<path d="M0,0.5 L10,5 L0,9.5 z" fill="{c}"/></marker>'
            for c in sorted(self.colors)
        )
        head = (
            f'<text x="40" y="54" font-family="{FONT}" font-size="28" font-weight="700" fill="{INK}">'
            f"{escape(self.title)}</text>"
            f'<text x="40" y="82" font-family="{FONT}" font-size="15" fill="{MUTED}">'
            f"{escape(self.subtitle)}</text>"
        )
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.width} {self.height}" '
            f'width="{self.width}" height="{self.height}"><defs>{markers}</defs>'
            f'<rect width="100%" height="100%" fill="#FFFFFF"/>{head}{"".join(self.parts)}</svg>'
        )


# =====================================================================================
# 1. System architecture
# =====================================================================================
def system_architecture() -> Diagram:
    d = Diagram(
        "01-system-architecture",
        "System architecture",
        "What runs where in a CI run, and which component talks to which",
        "GitHub Actions creates a throwaway k3s cluster with k3d, installs the qa-stack Helm release and "
        "runs the suite as an Indexed Job: every pod is one shard with pytest, Playwright and all three "
        "browser engines. Tests reach OWASP Juice Shop through its ClusterIP Service, which a NetworkPolicy "
        "keeps private to the namespace. On a failure the framework sends the error and the page's ARIA "
        "snapshot to the configured AI model for triage. Results land in a node folder that CI copies into "
        "the job summary and a workflow artifact. On a workstation the same cluster file is used, and "
        "Playwright MCP lets an AI assistant explore the app while writing tests.",
        1600,
        1030,
    )
    d.legend(60, kinds=["gh", "k8s", "pw", "ai", "mcp", "data", "app"])

    # GitHub column
    d.group(30, 120, 280, 845, "GitHub", "gh")
    d.box(
        50,
        160,
        240,
        100,
        "Repository",
        ["tests · qa_framework", "Helm chart · Dockerfile · ADRs"],
        "gh",
    )
    d.box(
        50,
        285,
        240,
        250,
        "GitHub Actions runner",
        [
            "ubuntu-latest · ci.yml",
            "1  lint · collect",
            "2  build image · Trivy",
            "3  k3d cluster · helm install",
            "4  helm test: Indexed Job",
            "5  job summary · AI triage",
            "6  delete cluster",
        ],
        "gh",
    )
    d.box(
        50,
        560,
        240,
        170,
        "Developer workstation",
        [
            "same k3d cluster file",
            "port-forward → localhost:3000",
            "Playwright MCP: an AI",
            "assistant explores the app",
        ],
        "mcp",
    )
    d.box(
        50,
        760,
        240,
        180,
        "Artifacts & job summary",
        ["job summary + AI triage", "JUnit per shard", "Playwright traces · videos", "screenshots"],
        "data",
    )
    d.arrow([(170, 260), (170, 285)])

    # Cluster
    d.group(400, 120, 800, 845, "k3s cluster (k3d) · namespace qa", "k8s")
    d.box(
        430,
        165,
        330,
        150,
        "OWASP Juice Shop",
        ["Deployment · bkimminich/juice-shop", "Angular UI · REST API · SQLite", "fresh state on every run"],
        "app",
    )
    d.pill(430, 332, 330, 40, "Service juice-shop · ClusterIP :3000", "app")
    d.box(
        800,
        165,
        370,
        120,
        "NetworkPolicy",
        ["only pods in namespace qa", "may connect to Juice Shop"],
        "k8s",
    )
    d.arrow([(800, 225), (762, 225)], ["guards"])

    d.group(430, 420, 740, 300, "Test runner · Indexed Job · N shards", "pw", label_right=True)
    for i, (x, name) in enumerate([(450, "0"), (690, "1"), (930, "N-1")]):
        d.box(
            x,
            460,
            220,
            235,
            f"Pod · shard {name}",
            [
                "image: playwright/python",
                "pytest + qa_framework",
                "Chromium · Firefox",
                "WebKit",
                f"SHARD_INDEX={name if i < 2 else 'N-1'}",
            ],
            "pw",
        )
    d.text(915, 582, "…", size=22, color=MUTED, anchor="middle")

    d.box(430, 760, 220, 110, "Secret (optional)", ["AI_PROVIDER · AI_API_KEY", "→ pod environment"], "k8s")
    d.box(
        675,
        760,
        230,
        110,
        "Helm release qa-stack",
        ["values: shards, browsers,", "image tag, aiSecret"],
        "k8s",
    )
    d.box(930, 760, 240, 110, "Results folder", ["node: <run>/shard-<i>/", "junit · traces · videos"], "data")

    d.arrow([(540, 460), (540, 374)], ["HTTP: UI + API"])
    d.arrow([(540, 760), (540, 697)], ["env"])
    d.arrow([(1040, 695), (1040, 758)], ["write"])

    # External
    d.group(1240, 120, 330, 845, "External services", "ext")
    d.box(
        1260,
        165,
        290,
        150,
        "AI model (optional)",
        ["any provider, one port", "small model tier", "failure triage only", "advice: never a verdict"],
        "ai",
    )
    d.box(
        1260,
        345,
        290,
        130,
        "Image registries",
        ["mcr.microsoft.com", "  playwright/python:v1.66.0", "Docker Hub: juice-shop, k3s"],
        "ext",
    )

    d.arrow([(310, 410), (400, 410)], ["k3d · helm", "kubectl"], lpos=(355, 385))
    d.arrow([(290, 645), (400, 645)], ["port-forward"], lpos=(352, 627))
    d.arrow([(1150, 520), (1222, 520), (1222, 240), (1258, 240)], ["triage", "on failure"], lpos=(1222, 600))
    d.arrow([(1405, 475), (1405, 900), (1202, 900)], ["pull images"], lpos=(1405, 690))
    d.arrow(
        [(1050, 870), (1050, 995), (170, 995), (170, 942)],
        ["collect artifacts"],
        lpos=(620, 995),
        dashed=True,
    )
    return d


# =====================================================================================
# 2. CI pipeline
# =====================================================================================
def ci_pipeline() -> Diagram:
    d = Diagram(
        "02-ci-pipeline",
        "CI pipeline",
        "ci.yml on every push and pull request, on a GitHub-hosted ubuntu-latest runner",
        "Six stages run in order on one runner. The image is scanned before it is deployed, the cluster "
        "exists only for this run, and tear-down always runs. Inside the Test stage each pod selects its "
        "own shard of tests, keeps traces and videos only for failures and, if a model is configured, "
        "triages at most five failures per shard. Stage 5 turns the shards' JUnit files into the job "
        "summary with the AI triage, and uploads the artifacts; the job's exit code is the required check.",
        1600,
        900,
    )
    d.legend(60, kinds=["gh", "k8s", "pw", "ai", "data"])
    d.box(30, 185, 180, 150, "Trigger", ["push", "pull_request", "workflow_dispatch"], "gh")
    stages = [
        ("Quality", ["ruff check", "ruff format --check", "pytest --collect-only"], "gh"),
        ("Build & scan", ["docker build runner", "FROM playwright/python", "Trivy: fail on CRITICAL"], "gh"),
        ("Deploy", ["k3d cluster create", "k3d image import", "AI Secret (optional)"], "k8s"),
        ("Test", ["helm test", "Indexed Job · N shards", "docker cp results"], "pw"),
        ("Report", ["JUnit → job summary", "AI triage per failure", "upload artifact"], "data"),
        ("Tear down", ["k3d cluster delete", "if: always()"], "k8s"),
    ]
    xs = [250 + i * 222 for i in range(6)]
    for i, (x, (t, lines, k)) in enumerate(zip(xs, stages, strict=True)):
        d.box(x, 185, 202, 150, t, lines, k, title_dx=28)
        d.badge(x + 30, 211, i + 1, k)
        if i:
            d.arrow([(x - 20, 260), (x - 2, 260)])
    d.arrow([(210, 260), (248, 260)])

    d.group(250, 410, 1312, 220, "Inside the Test stage — every pod", "pw")
    inner = [
        ("Pod · shard i", ["playwright/python image", "SHARD_INDEX = i", "SHARD_TOTAL = N"], "pw"),
        ("pytest selects", ["collect all tests", "keep crc32(nodeid) % N", "== SHARD_INDEX"], "gh"),
        (
            "Playwright runs",
            ["new context per test", "trace · video · screenshot", "kept only on failure"],
            "pw",
        ),
        ("On failure", ["error + ARIA snapshot", "AI triage", "max 5 per shard"], "ai"),
        ("Results folder", ["junit.xml + ai_triage", "traces · videos", "screenshots"], "data"),
    ]
    ixs = [275 + i * 257 for i in range(5)]
    for i, (x, (t, lines, k)) in enumerate(zip(ixs, inner, strict=True)):
        d.box(x, 450, 232, 150, t, lines, k)
        if i:
            d.arrow([(x - 25, 525), (x - 2, 525)])
    d.arrow([(1027, 335), (1027, 395)], dashed=True)

    d.group(250, 690, 1312, 170, "Published by stage 5", "data")
    outs = [
        ("Workflow artifact", ["junit · traces · videos", "kept 14 days"]),
        ("Playwright traces", ["open in trace viewer", "or trace.playwright.dev"]),
        ("Job summary", ["pass/fail by marker", "AI triage table"]),
        ("Required check", ["job exit code gates", "the pull request"]),
    ]
    oxs = [275 + i * 322 for i in range(4)]
    for x, (t, lines) in zip(oxs, outs, strict=True):
        d.box(x, 725, 298, 110, t, lines, "data")

    d.box(
        30,
        410,
        180,
        220,
        "Secrets",
        ["AI_PROVIDER variable", "AI_API_KEY secret", "→ K8s Secret", "→ pod env"],
        "k8s",
    )
    return d


# =====================================================================================
# 3. Test lifecycle and AI triage (sequence)
# =====================================================================================
def test_lifecycle() -> Diagram:
    d = Diagram(
        "03-test-lifecycle-and-ai-triage",
        "Test lifecycle and AI failure triage",
        "One test from fixture set-up to report, including what happens when it fails",
        "Fixtures create a fresh user and log in through the API, so the browser context starts already "
        "authenticated. Every action auto-waits and every assertion retries, so there are no explicit "
        "waits. If the test fails while the page is still open, the triage hook takes Playwright's ARIA "
        "snapshot, removes tokens, and asks the configured model for a schema-validated Triage, which goes "
        "into the pytest output and the JUnit file next to the trace and video. AI adds advice only: it "
        "never changes the test result.",
        1600,
        1060,
    )
    xs = {"py": 120, "fx": 345, "pw": 575, "app": 805, "tr": 1035, "ai": 1265, "rep": 1480}
    top, bottom = 110, 1030
    d.lifeline(xs["py"], top, bottom, "pytest", "gh")
    d.lifeline(xs["fx"], top, bottom, "fixtures", "fw")
    d.lifeline(xs["pw"], top, bottom, "Playwright", "pw")
    d.lifeline(xs["app"], top, bottom, "Juice Shop", "app")
    d.lifeline(xs["tr"], top, bottom, "triage hook · ai/", "ai")
    d.lifeline(xs["ai"], top, bottom, "AI model", "ai")
    d.lifeline(xs["rep"], top, bottom, "JUnit · artifacts", "data", w=180)

    d.msg(xs["py"], xs["fx"], 215, "request fixtures", n=1)
    d.msg(xs["fx"], xs["app"], 270, ["create user + log in via API", "(APIRequestContext)"], n=2)
    d.msg(xs["fx"], xs["pw"], 325, ["new_context(storage_state)", "start tracing"], n=3)
    d.msg(xs["py"], xs["pw"], 375, "test steps: get_by_role(...).click()", n=4)
    d.msg(xs["pw"], xs["app"], 420, "HTTP · auto-wait", n=5)
    d.msg(xs["py"], xs["pw"], 465, "expect(...).to_have_text() — retries", n=6)

    d.frame(55, 490, 1515, 450, "on failure")
    d.msg(xs["pw"], xs["py"], 552, "TimeoutError / AssertionError", dashed=True, n=7)
    d.msg(xs["py"], xs["tr"], 585, "pytest_runtest_makereport → failed", n=8)
    d.msg(xs["tr"], xs["pw"], 650, ["page still open:", "aria_snapshot() + URL"], n=9)
    d.note(xs["tr"], 668, ["+ error and failing line", "remove tokens · trim · cap 5"])
    d.msg(xs["tr"], xs["ai"], 775, ["one call · JSON schema", "LLMClient port → adapter"], n=10)
    d.msg(xs["ai"], xs["tr"], 830, ["category · summary", "evidence · action"], dashed=True, n=11)
    d.msg(xs["tr"], xs["rep"], 875, "pytest output + JUnit ai_triage", n=12)
    d.msg(xs["py"], xs["rep"], 920, "test stays failed — AI never changes the result", n=13)

    d.msg(xs["fx"], xs["pw"], 1000, ["close context", "trace kept only on failure"], n=14)
    return d


DIAGRAMS = [system_architecture, ci_pipeline, test_lifecycle]


def pdf_html(diagrams: list[Diagram]) -> str:
    toc = "".join(f"<li><b>{escape(d.title)}</b> — {escape(d.subtitle)}</li>" for d in diagrams)
    pages = "".join(
        f'<section class="page"><h2>{i}. {escape(d.title)}</h2><p class="sub">{escape(d.subtitle)}</p>'
        f'<div class="fig">{d.svg()}</div><p class="cap">{escape(d.caption)}</p></section>'
        for i, d in enumerate(diagrams, 1)
    )
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@page {{ size: A4 landscape; margin: 11mm 13mm; }}
body {{ font-family: {FONT}; color: {INK}; margin: 0; }}
.page {{ page-break-after: always; height: 186mm; display: flex; flex-direction: column; }}
.page:last-child {{ page-break-after: auto; }}
h1 {{ font-size: 30pt; margin: 40mm 0 4mm; }}
h2 {{ font-size: 17pt; margin: 0; }}
.sub {{ color: {MUTED}; margin: 1mm 0 2mm; font-size: 10.5pt; }}
.fig {{ flex: 1; min-height: 0; display: flex; justify-content: center; }}
.fig svg {{ width: 100%; height: 100%; }}
.fig svg > text:nth-of-type(-n+2) {{ display: none; }}
.cap {{ font-size: 10pt; line-height: 1.45; margin: 2mm 0 0; color: #374151; }}
ol {{ font-size: 12pt; line-height: 1.9; }}
</style></head><body>
<section class="page"><h1>Playwright on k3s</h1>
<p class="sub" style="font-size:14pt">Architecture of a Playwright + Python test framework on k3s
with AI failure triage</p><ol>{toc}</ol>
<p class="cap">Decisions behind each diagram are in docs/adr. The diagrams are generated by
docs/architecture/build.py.</p></section>
{pages}</body></html>"""


def main() -> None:
    diagrams = [make() for make in DIAGRAMS]
    for sub in ("svg", "png"):
        (HERE / sub).mkdir(exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for d in diagrams:
            svg = d.svg()
            (HERE / "svg" / f"{d.slug}.svg").write_text(svg, encoding="utf-8")
            page = browser.new_page(viewport={"width": d.width, "height": d.height}, device_scale_factor=2)
            page.set_content(f'<html><body style="margin:0">{svg}</body></html>')
            page.screenshot(path=HERE / "png" / f"{d.slug}.png")
            page.close()
            print(f"png/{d.slug}.png")
        page = browser.new_page()
        page.set_content(pdf_html(diagrams))
        page.pdf(path=HERE / "architecture.pdf", landscape=True, format="A4", print_background=True)
        print("architecture.pdf")
        browser.close()


if __name__ == "__main__":
    main()
