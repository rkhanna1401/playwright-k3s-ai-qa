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
        "browser engines. Tests reach OWASP Juice Shop through its ClusterIP Service. On a failure the "
        "framework reads pod logs through the Kubernetes API and asks the configured LLM to triage it. "
        "Results land on a volume that CI collects into the Allure report and job summary. The agent "
        "workflow uses the same cluster through MCP.",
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
        ["tests · qa_framework · qa_mcp", "Helm chart · Dockerfile · ADRs"],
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
            "4  run Indexed Job",
            "5  Allure · job summary",
            "6  delete cluster",
        ],
        "gh",
    )
    d.box(
        50,
        560,
        240,
        170,
        "Coding agent (MCP client)",
        [
            "agent.yml · issue/PR comment",
            "Playwright MCP (browser)",
            "qa-mcp (framework tools)",
            "→ opens a pull request",
        ],
        "mcp",
    )
    d.box(
        50,
        760,
        240,
        180,
        "Artifacts & job summary",
        ["Allure HTML report", "Playwright traces · videos", "screenshots", "AI triage per failure"],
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
        "Browser server (optional)",
        ["playwright run-server · HPA", "RUN_MODE=remote: connect(ws)"],
        "pw",
        dashed=True,
    )
    d.box(800, 305, 370, 90, "Kubernetes API", ["pod logs → triage evidence"], "k8s")
    d.arrow([(800, 225), (762, 225)])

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

    d.box(430, 760, 220, 110, "Secret", ["AI_API_KEY", "→ pod environment"], "k8s")
    d.box(
        675,
        760,
        230,
        110,
        "Helm release qa-stack",
        ["values: shards, browser,", "image tags, AI settings"],
        "k8s",
    )
    d.box(930, 760, 240, 110, "Results volume", ["artifacts/shard-<i>/", "junit · allure · traces"], "data")

    d.arrow([(540, 460), (540, 374)], ["HTTP: UI + API"])
    d.arrow([(820, 460), (820, 397)], ["read logs"])
    d.arrow([(540, 760), (540, 697)], ["env"])
    d.arrow([(1040, 695), (1040, 758)], ["write"])

    # External
    d.group(1240, 120, 330, 845, "External services", "ext")
    d.box(
        1260,
        165,
        290,
        150,
        "LLM provider API",
        ["small model tier", "  failure triage · locator hints", "large model tier", "  agent workflow"],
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
    d.arrow([(290, 645), (400, 645)], ["MCP tools"], lpos=(352, 627))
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
# 2. Framework internals
# =====================================================================================
def framework_internals() -> Diagram:
    d = Diagram(
        "02-framework-internals",
        "Framework internals",
        "Python packages, the pytest runtime underneath them, and their outside dependencies",
        "Tests use page objects and API clients from qa_framework; nothing in a test talks to Playwright "
        "directly except through web-first assertions. One Settings class (RUN_MODE, BROWSER, BASE_URL, "
        "AI_*) configures every layer. The browser package launches or connects browsers per run mode, "
        "and pytest-playwright gives each test a fresh context. When a test fails, the triage hook hands "
        "the evidence to the ai package, which talks to the LLM only through the LLMClient port; without "
        "a provider or key the no-op adapter is used and nothing else changes. qa_mcp exposes the "
        "same framework to agents.",
        1600,
        1010,
    )
    d.legend(60, kinds=["pw", "gh", "fw", "ai", "mcp", "data", "app", "k8s"])
    grid = [220 + i * 215 for i in range(5)]

    d.group(200, 120, 1100, 130, "tests/ — exactly one marker per test", "pw")
    for x, (t, line) in zip(
        grid,
        [
            ("e2e", "checkout · axe a11y"),
            ("api", "API + UI hybrid"),
            ("mobile", "devices · geo · offline"),
            ("security", "headers · XSS · authz"),
            ("performance", "web vitals · budgets"),
        ],
        strict=True,
    ):
        d.box(x, 155, 195, 75, t, [line], "pw")

    d.group(200, 290, 1100, 120, "pytest runtime", "gh")
    for x, (t, line, k) in zip(
        grid,
        [
            ("triage hook", "runtest_makereport", "ai"),
            ("conftest fixtures", "settings · api · user", "gh"),
            ("pytest-playwright", "browser · context · page", "pw"),
            ("sharding plugin", "SHARD_INDEX / TOTAL", "gh"),
            ("allure-pytest", "results · attachments", "data"),
        ],
        strict=True,
    ):
        d.box(x, 322, 195, 72, t, [line], k)

    d.group(200, 450, 1100, 135, "qa_framework/", "fw")
    for x, (t, line) in zip(
        grid,
        [
            ("config", "Settings · RUN_MODE"),
            ("browser", "launch · connect(ws)"),
            ("pages", "page objects · roles"),
            ("api", "Juice Shop client"),
            ("reporting", "Allure · job summary"),
        ],
        strict=True,
    ):
        d.box(x, 485, 195, 80, t, [line], "fw")

    d.group(415, 625, 885, 120, "Playwright", "pw")
    for x, (t, line) in zip(
        grid[1:],
        [
            ("Browser · Context", "isolated per test"),
            ("Page · Locator", "auto-wait · expect"),
            ("APIRequestContext", "HTTP + shared cookies"),
            ("Tracing · video", "DOM · network · console"),
        ],
        strict=True,
    ):
        d.box(x, 657, 195, 72, t, [line], "pw")
    for x in grid[1:]:
        d.arrow([(x + 97, 565), (x + 97, 655)])
    d.label(317, 690, ["config is read", "by every layer"], size=12.5, color=MUTED)

    d.group(200, 790, 1100, 195, "qa_framework/ai — ports & adapters", "ai")
    d.box(
        225,
        825,
        200,
        130,
        "EvidenceCollector",
        ["error + failing step", "console · failed requests", "ARIA snapshot", "app pod logs"],
        "ai",
    )
    d.box(
        450,
        825,
        205,
        130,
        "TriageService",
        ["classify the failure", "LocatorAdvisor:", "suggest role locator", "scrub · trim · cap"],
        "ai",
    )
    d.box(680, 825, 175, 130, "LLMClient", ["port (Protocol)", "one call,", "structured output"], "fw")
    d.box(880, 825, 195, 58, "ProviderAdapter", [], "ai")
    d.text(898, 873, "AI_PROVIDER · optional extra", size=12, color=INK)
    d.box(880, 897, 195, 58, "NoOpAdapter", [], "ext")
    d.text(898, 945, "no key / AI_TRIAGE=off", size=12, color=INK)
    d.box(
        1100,
        825,
        180,
        130,
        "TriageResult",
        ["category", "probable_root_cause", "evidence[] · action", "confidence"],
        "data",
    )
    d.arrow([(425, 890), (448, 890)])
    d.arrow([(655, 890), (678, 890)])
    d.arrow([(855, 855), (878, 855)])
    d.arrow([(855, 925), (878, 925)])
    d.arrow([(1075, 855), (1098, 855)])

    d.arrow([(220, 358), (120, 358), (120, 890), (198, 890)], ["on failure"], lpos=(120, 620))

    # outside
    d.box(
        1350,
        120,
        220,
        265,
        "qa_mcp",
        [
            "MCP server (stdio)",
            "run_tests",
            "list_failures",
            "get_trace_summary",
            "get_triage",
            "get_pod_logs",
        ],
        "mcp",
    )
    d.box(1350, 470, 220, 100, "artifacts/", ["allure-results", "test-results (traces)"], "data")
    d.box(1350, 640, 220, 95, "OWASP Juice Shop", ["UI + REST API"], "app")
    d.box(1350, 790, 220, 80, "Kubernetes API", ["pod logs"], "k8s")
    d.box(1350, 895, 220, 85, "LLM provider API", ["small model tier"], "ai")
    d.arrow([(1350, 350), (1302, 350)], ["runs"], lpos=(1326, 330))
    d.arrow([(1460, 470), (1460, 387)], ["reads"])
    d.arrow([(1275, 525), (1348, 525)])
    d.arrow([(1300, 690), (1348, 690)], ["HTTP"], lpos=(1324, 672))
    d.arrow([(1300, 830), (1348, 830)])
    d.arrow([(1300, 937), (1348, 937)])
    return d


# =====================================================================================
# 3. CI pipeline
# =====================================================================================
def ci_pipeline() -> Diagram:
    d = Diagram(
        "03-ci-pipeline",
        "CI pipeline",
        "ci.yml on every push and pull request, on a GitHub-hosted ubuntu-latest runner",
        "Six stages run in order on one runner. The image is scanned before it is deployed, the cluster "
        "exists only for this run, and tear-down always runs. Inside the Test stage each pod selects its "
        "own shard of tests, keeps traces and videos only for failures and triages at most five failures "
        "with the configured LLM. Stage 5 merges the shards into one Allure report, uploads the "
        "artifacts and writes the job summary; the job's exit code is the pull request's required check.",
        1600,
        900,
    )
    d.legend(60, kinds=["gh", "k8s", "pw", "ai", "data"])
    d.box(30, 185, 180, 150, "Trigger", ["push", "pull_request", "workflow_dispatch"], "gh")
    stages = [
        ("Quality", ["ruff check", "ruff format --check", "pytest --collect-only"], "gh"),
        ("Build & scan", ["docker build runner", "FROM playwright/python", "Trivy: fail on CRITICAL"], "gh"),
        ("Deploy", ["k3d cluster create", "k3d image import", "helm upgrade --install"], "k8s"),
        ("Test", ["Indexed Job · N shards", "kubectl wait", "--for=condition=complete"], "pw"),
        ("Report", ["merge shard results", "Allure HTML report", "job summary + triage"], "data"),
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
        ("On failure", ["collect evidence", "LLM triage", "max 5 per run"], "ai"),
        ("Results volume", ["junit.xml", "allure-results", "traces · videos"], "data"),
    ]
    ixs = [275 + i * 257 for i in range(5)]
    for i, (x, (t, lines, k)) in enumerate(zip(ixs, inner, strict=True)):
        d.box(x, 450, 232, 150, t, lines, k)
        if i:
            d.arrow([(x - 25, 525), (x - 2, 525)])
    d.arrow([(1027, 335), (1027, 395)], dashed=True)

    d.group(250, 690, 1312, 170, "Published by stage 5", "data")
    outs = [
        ("Allure report", ["uploaded artifact", "per-test attachments"]),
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
        ["AI_API_KEY", "GitHub secret", "→ K8s Secret", "→ pod env"],
        "k8s",
    )
    return d


# =====================================================================================
# 4. Test lifecycle and AI triage (sequence)
# =====================================================================================
def test_lifecycle() -> Diagram:
    d = Diagram(
        "04-test-lifecycle-and-ai-triage",
        "Test lifecycle and AI failure triage",
        "One test from fixture set-up to report, including what happens when it fails",
        "Fixtures create a fresh user and log in through the API, so the browser context starts already "
        "authenticated. Every action auto-waits and every assertion retries, so there are no explicit "
        "waits. If the test fails, the triage hook gathers evidence from the trace and the app's pod logs, "
        "removes cookies and tokens, and asks the LLM for a schema-validated TriageResult, which is "
        "attached to the report next to the trace and video. AI adds advice only: it never changes the "
        "test result.",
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
    d.lifeline(xs["ai"], top, bottom, "LLM provider", "ai")
    d.lifeline(xs["rep"], top, bottom, "Allure · artifacts", "data", w=180)

    d.msg(xs["py"], xs["fx"], 215, "request fixtures", n=1)
    d.msg(xs["fx"], xs["app"], 270, ["create user + log in via API", "(APIRequestContext)"], n=2)
    d.msg(xs["fx"], xs["pw"], 325, ["new_context(storage_state)", "start tracing"], n=3)
    d.msg(xs["py"], xs["pw"], 375, "test steps: get_by_role(...).click()", n=4)
    d.msg(xs["pw"], xs["app"], 420, "HTTP · auto-wait", n=5)
    d.msg(xs["py"], xs["pw"], 465, "expect(...).to_have_text() — retries", n=6)

    d.frame(55, 490, 1515, 450, "on failure")
    d.msg(xs["pw"], xs["py"], 552, "TimeoutError / AssertionError", dashed=True, n=7)
    d.msg(xs["py"], xs["tr"], 585, "pytest_runtest_makereport → failed", n=8)
    d.msg(xs["tr"], xs["pw"], 650, ["read trace: console errors,", "failed requests, ARIA snapshot"], n=9)
    d.note(xs["tr"], 668, ["+ app pod logs (Kubernetes API)", "scrub cookies · trim · cap 5/run"])
    d.msg(xs["tr"], xs["ai"], 775, ["structured-output call", "schema = TriageResult"], n=10)
    d.msg(xs["ai"], xs["tr"], 830, ["category · root cause", "evidence · action"], dashed=True, n=11)
    d.msg(xs["tr"], xs["rep"], 875, "attach triage + trace + video", n=12)
    d.msg(xs["py"], xs["rep"], 920, "test stays failed — AI never changes the result", n=13)

    d.msg(xs["fx"], xs["pw"], 1000, ["close context", "trace kept only on failure"], n=14)
    return d


# =====================================================================================
# 5. MCP agent workflow (sequence)
# =====================================================================================
def mcp_agent() -> Diagram:
    d = Diagram(
        "05-mcp-agent-workflow",
        "MCP agent workflow",
        "agent.yml: an AI agent writes a new test against the live app and proposes it as a pull request",
        "A repository member asks for a test in an issue or PR comment. The workflow brings up the same "
        "k3s cluster as CI and starts a coding-agent action with two MCP servers: Playwright MCP to "
        "explore Juice Shop through accessibility snapshots, and qa-mcp to run the new test inside the "
        "framework and read failures and triage. The agent iterates until the test passes or its turn "
        "limit is reached, then opens a pull request that a human reviews.",
        1600,
        950,
    )
    xs = {"dev": 115, "gh": 330, "run": 550, "ag": 775, "pwm": 1000, "qm": 1225, "app": 1470}
    top, bottom = 110, 915
    d.lifeline(xs["dev"], top, bottom, "Repository member", "gh", w=190)
    d.lifeline(xs["gh"], top, bottom, "GitHub", "gh", w=190)
    d.lifeline(xs["run"], top, bottom, "runner + k3s", "k8s", w=190)
    d.lifeline(xs["ag"], top, bottom, "Coding agent", "mcp", w=190)
    d.lifeline(xs["pwm"], top, bottom, "Playwright MCP", "pw", w=190)
    d.lifeline(xs["qm"], top, bottom, "qa-mcp", "mcp", w=190)
    d.lifeline(xs["app"], top, bottom, "Juice Shop", "app", w=180)

    d.msg(xs["dev"], xs["gh"], 220, ["comment: write a test for", "the password-reset flow"], n=1)
    d.msg(xs["gh"], xs["run"], 280, ["agent.yml starts", "(members only)"], n=2)
    d.note(xs["run"], 300, ["k3d cluster", "helm: Juice Shop"])
    d.msg(xs["run"], xs["ag"], 410, ["start agent with MCP", "servers + AGENTS.md"], n=3)

    d.frame(675, 428, 900, 372, "loop — until green or max turns")
    d.msg(xs["ag"], xs["pwm"], 505, ["browser_navigate", "browser_snapshot"], n=4)
    d.msg(xs["pwm"], xs["app"], 548, "drive a real browser", n=5)
    d.msg(xs["pwm"], xs["ag"], 590, "ARIA snapshot", dashed=True, n=6)
    d.note(xs["ag"], 606, ["write tests/e2e/", "test_password_reset.py"])
    d.msg(xs["ag"], xs["qm"], 712, 'run_tests(marker="e2e")', n=7)
    d.msg(xs["qm"], xs["app"], 748, "pytest → Playwright", n=8)
    d.msg(xs["qm"], xs["ag"], 788, ["results · get_triage", "on failure"], dashed=True, n=9)

    d.msg(xs["ag"], xs["gh"], 848, "open pull request", n=10)
    d.msg(xs["gh"], xs["dev"], 895, ["review and merge", "(human decision)"], n=11)
    return d


# =====================================================================================
# 6. Run modes
# =====================================================================================
def run_modes() -> Diagram:
    d = Diagram(
        "06-run-modes",
        "Run modes",
        "One setting, RUN_MODE, decides where the browsers run (ADR 0004, 0006)",
        "local is for writing and debugging tests: browsers run on the workstation and reach Juice Shop "
        "through a port-forward. remote is the Selenium Grid-like layout: tests stay outside the cluster "
        "and connect to a Playwright browser server over WebSocket, so client and server versions must "
        "match. cluster is the main CI path: the tests and their browsers run together in Indexed Job "
        "pods, and the number of shards sets the parallelism.",
        1600,
        770,
    )
    d.legend(60, kinds=["gh", "k8s", "pw", "app"])
    panels = [
        (
            40,
            "RUN_MODE=local",
            "Workstation",
            ["uv run pytest --headed", "Playwright launches", "Chromium · Firefox · WebKit"],
            "kubectl port-forward :3000",
            "Best for writing and debugging tests:",
            "headed browsers, trace viewer.",
        ),
        (
            560,
            "RUN_MODE=remote",
            "Workstation or CI",
            ["uv run pytest", "browser_type.connect(ws://…)", "no local browsers needed"],
            "WebSocket · Playwright protocol",
            "Grid-like: tests outside, browsers inside.",
            "Client and server versions must match.",
        ),
        (
            1080,
            "RUN_MODE=cluster",
            "CI runner",
            ["helm upgrade --install", "kubectl wait job/…", "collect artifacts"],
            "creates Indexed Job",
            "Main CI path: tests and browsers together;",
            "parallelism = number of shards.",
        ),
    ]
    for x, chip, top_title, top_lines, link, n1, n2 in panels:
        d.group(x, 130, 480, 600, chip, "pw" if "cluster" not in chip else "k8s")
        d.box(x + 30, 170, 420, 150, top_title, top_lines, "gh" if "CI" in top_title else "pw")
        d.group(x + 30, 420, 420, 210, "k3s cluster", "k8s", label_right=True)
        d.label(x + 240, 690, [n1, n2], size=13.5, color=INK)
        if "local" in chip:
            d.box(x + 60, 455, 360, 140, "OWASP Juice Shop", ["Service :3000 (ClusterIP)"], "app")
            d.arrow([(x + 240, 320), (x + 240, 453)], [link], lpos=(x + 240, 380))
        elif "remote" in chip:
            d.box(x + 50, 455, 190, 140, "Browser server", ["run-server", "Deployment + HPA"], "pw")
            d.box(x + 260, 455, 170, 140, "Juice Shop", ["Service :3000"], "app")
            d.arrow([(x + 145, 320), (x + 145, 453)], [link], lpos=(x + 210, 380))
            d.arrow([(x + 240, 525), (x + 258, 525)])
        else:
            d.box(
                x + 50,
                455,
                200,
                140,
                "Pods · shard 0…N-1",
                ["pytest + Playwright", "+ browsers in one pod"],
                "pw",
            )
            d.box(x + 270, 455, 160, 140, "Juice Shop", ["Service :3000"], "app")
            d.arrow([(x + 150, 320), (x + 150, 453)], [link], lpos=(x + 210, 380))
            d.arrow([(x + 250, 525), (x + 268, 525)])
    return d


DIAGRAMS = [system_architecture, framework_internals, ci_pipeline, test_lifecycle, mcp_agent, run_modes]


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
with AI failure triage and MCP</p><ol>{toc}</ol>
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
