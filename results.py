"""Builds the results/ tree's index pages from each run's scores_<kind>.json and results/notes.yaml.

Layout:
    results/notes.yaml                   hand-written descriptions and takeaways
    results/README.md                    generated leaderboard and links
    results/scores.csv                   generated, every run's scores in one table
    results/<group>/<figure>.md          generated, one figure across a group's versions
    results/<version>/<kind>.md          per-run report, written by model_harness.save_report
    results/<version>/scores_<kind>.json per-run scores, written by write_scores
    results/<version>/images/<figure>_<kind>.png

build_index also rewrites the block between the markers in the project README.
"""

import json
import re
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent
RESULTS_DIR = ROOT / "results"
NOTES_FILE = RESULTS_DIR / "notes.yaml"
PROJECT_README = ROOT / "README.md"
README_START = "<!-- results:start -->"
README_END = "<!-- results:end -->"
KINDS = ("validation", "test", "prior")
SCORE_KEYS = ("brier", "crps_mm", "heavy_crps_mm")
MAX_KEYS = ("obs_max_mm", "fcst_max_mm", "fcst_max_lo_mm", "fcst_max_hi_mm", "fcst_largest_mm")


def version_dir(version: str) -> Path:
    return RESULTS_DIR / version


def group_of(version: str) -> str:
    """v0.1 -> v0. Versions in a group share a scoring set."""
    return version.split(".")[0]


def _version_key(version: str):
    return tuple(int(p) for p in re.findall(r"\d+", version))


def write_scores(
    version: str,
    kind: str,
    scores: dict,
    meta: dict,
) -> Path:
    """Save the domain and focal scores of one run. scores maps "model", "hrrr" and
    "climatology" to the output of model_harness._score_ensemble; meta is extra run info
    (windows, watershed, timestamp)."""
    out = {"version": version, "kind": kind, **meta, "scores": {}}
    for scale in ("domain", "focal"):
        out["scores"][scale] = {
            who: {
                k: (int(v) if k.startswith("n") else float(v))
                for k, v in df[df.scale == scale]
                .iloc[0][[*SCORE_KEYS, *MAX_KEYS, "n", "n_wet", "n_heavy"]]
                .items()
            }
            for who, df in scores.items()
        }
    path = version_dir(version) / f"scores_{kind}.json"
    path.write_text(json.dumps(out, indent=2) + "\n")
    return path


def _load_runs() -> list[dict]:
    return [
        json.loads(p.read_text()) for p in sorted(RESULTS_DIR.glob("*/scores_*.json"))
    ]


def _load_notes() -> dict:
    if not NOTES_FILE.exists():
        return {"groups": {}, "versions": {}}
    notes = yaml.safe_load(NOTES_FILE.read_text()) or {}
    return {
        "groups": notes.get("groups") or {},
        "versions": notes.get("versions") or {},
    }


def _fmt(v) -> str:
    return "" if v is None or pd.isna(v) else f"{v:.3g}"


def _table(header: list[str], rows: list[list[str]]) -> str:
    lines = [
        "| " + " | ".join(header) + " |",
        "| " + " | ".join("---" for _ in header) + " |",
    ]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(lines)


def _figures(version: str, kind: str) -> list[str]:
    suffix = f"_{kind}"
    return sorted(
        p.stem[: -len(suffix)]
        for p in (version_dir(version) / "images").glob(f"*{suffix}.png")
    )


def _max_cell(m: dict) -> str:
    """Median of the draws' largest hour, with its 5-95% range."""
    if m.get("fcst_max_mm") is None:
        return ""
    return f"{_fmt(m['fcst_max_mm'])} ({_fmt(m['fcst_max_lo_mm'])}-{_fmt(m['fcst_max_hi_mm'])})"


def _leaderboard(runs, notes, link_prefix: str, heavy: bool) -> str:
    """Validation scores per group with the HRRR baseline row. link_prefix is the path from
    the page being written to results/."""
    validation = {r["version"]: r for r in runs if r["kind"] == "validation"}
    # Versions with notes but no runs (shelved experiments) still get a row. Quick tests don't.
    versions = sorted(
        {r["version"] for r in runs if r["kind"] != "quick"} | set(notes["versions"]),
        key=_version_key,
    )
    # Newest first: latest group on top, latest version first within each group.
    groups = sorted({group_of(v) for v in versions}, key=_version_key, reverse=True)

    header = ["Version", "Description", "Brier", "CRPS (mm)"]
    if heavy:
        header.append("Heavy-rain CRPS (mm)")
    header += ["Obs max (mm)", "Model max (mm)", "Largest draw (mm)", "Takeaways", "Reports"]
    score_cols = len(header) - 4

    rows = []
    for g in groups:
        gnote = notes["groups"].get(g, {})
        members = [v for v in versions if group_of(v) == g]
        rows.append(
            [f"[**{g}**]({link_prefix}{g}/)" if version_dir(g).exists() else f"**{g}**", f"**{gnote.get('title', '')}**"]
            + [""] * score_cols
            + [gnote.get("takeaways", ""), ""]
        )
        # A baseline row heads each run of versions scored on the same forecasts (same count).
        # Usually that is the whole group; v1.7 onwards add lead times, so v1 has two.
        def scoring_set(v):
            run = validation.get(v)
            return run["scores"]["domain"]["hrrr"].get("n") if run else None

        ordered = list(reversed(members))
        last_key = None
        for v in ordered:
            key = scoring_set(v)
            if key is not None and key != last_key:
                last_key = key
                same = [u for u in ordered if scoring_set(u) == key]
                hrrr = validation[v]["scores"]["domain"]["hrrr"]
                cells = [_fmt(hrrr["brier"]), _fmt(hrrr["crps_mm"])]
                if heavy:
                    cells.append(_fmt(hrrr["heavy_crps_mm"]))
                cells += [
                    _fmt(hrrr.get("obs_max_mm")),
                    _fmt(hrrr.get("fcst_max_mm")),
                    _fmt(hrrr.get("fcst_largest_mm")),
                ]
                sets = {scoring_set(u) for u in members} - {None}
                where = (
                    f"the {g} scoring set"
                    if len(sets) == 1
                    else f"the scoring set of {same[-1]}"
                    + (f"-{same[0]}" if len(same) > 1 else "")
                    + f" ({key:,} forecasts)"
                )
                rows.append(
                    ["*HRRR baseline*", f"*Raw HRRR forecast on {where}*"]
                    + [f"*{c}*" for c in cells]
                    + ["", ""]
                )
            vnote = notes["versions"].get(v, {})
            run = validation.get(v)
            m = run["scores"]["domain"]["model"] if run else {}
            cells = [_fmt(m.get("brier")), _fmt(m.get("crps_mm"))]
            if heavy:
                cells.append(_fmt(m.get("heavy_crps_mm")))
            cells += [_fmt(m.get("obs_max_mm")), _max_cell(m), _fmt(m.get("fcst_largest_mm"))]
            reports = " · ".join(
                f"[{k}]({link_prefix}{v}/{k}.md)"
                for k in KINDS
                if (version_dir(v) / f"{k}.md").exists()
            )
            name = f"[{v}]({link_prefix}{v}/validation.md)" if (version_dir(v) / "validation.md").exists() else v
            rows.append(
                [name, vnote.get("description", "")]
                + cells
                + [vnote.get("takeaways", ""), reports]
            )
    return _table(header, rows)


def _write_comparison_pages(runs) -> list[Path]:
    """One page per (group, figure): every version's plot stacked, validation then prior."""
    versions = sorted({r["version"] for r in runs}, key=_version_key)
    pages = []
    for g in sorted({group_of(v) for v in versions}, key=_version_key):
        members = [v for v in versions if group_of(v) == g]
        figures = sorted({f for v in members for k in KINDS for f in _figures(v, k)})
        gdir = RESULTS_DIR / g
        gdir.mkdir(exist_ok=True)
        for fig in figures:
            title = fig.replace("_", " ").capitalize()
            sections = [
                f"# {g}: {title}",
                f"[← All results](../README.md) · "
                + " · ".join(
                    f"[{f.replace('_', ' ')}]({f}.md)" for f in figures if f != fig
                ),
            ]
            for kind in KINDS:
                have = [v for v in members if fig in _figures(v, kind)]
                if not have:
                    continue
                sections.append(f"## {kind.capitalize()}")
                for v in have:
                    sections += [
                        f"### [{v}](../{v}/{kind}.md)",
                        f"![{v} {title}](../{v}/images/{fig}_{kind}.png)",
                    ]
            path = gdir / f"{fig}.md"
            path.write_text("\n\n".join(sections) + "\n")
            pages.append(path)
    return pages


def _write_results_readme(runs, notes, pages):
    by_group = {}
    for p in pages:
        by_group.setdefault(p.parent.name, []).append(p)
    compare = [
        f"- **{g}**: "
        + " · ".join(f"[{p.stem.replace('_', ' ')}]({g}/{p.name})" for p in ps)
        for g, ps in sorted(by_group.items(), key=lambda kv: _version_key(kv[0]))
    ]
    text = "\n\n".join(
        [
            "# Results",
            "Generated by `python model_harness.py --index-only` (and after every run). "
            "Edit descriptions and takeaways in [notes.yaml](notes.yaml), not here.",
            "## Leaderboard",
            "Domain-level validation scores; lower is better. Only compare versions within a "
            "group: each group is scored on its own cells and lead times. Model max is the median "
            "(5-95% range) of each posterior draw's largest hour, to compare with the observed max; "
            "largest draw is the single biggest hour in any draw.",
            _leaderboard(runs, notes, link_prefix="", heavy=True),
            "## Compare figures across versions",
            "\n".join(compare),
            "## All scores",
            "Every run, scale and forecast: [scores.csv](scores.csv).",
        ]
    )
    (RESULTS_DIR / "README.md").write_text(text + "\n")


def _write_scores_csv(runs):
    rows = [
        {
            "version": r["version"],
            "kind": r["kind"],
            "generated": r.get("generated"),
            "scale": scale,
            "forecast": who,
            **vals,
        }
        for r in runs
        if r["kind"] != "quick"  # quick tests stay local
        for scale, by_who in r["scores"].items()
        for who, vals in by_who.items()
    ]
    pd.DataFrame(rows).to_csv(RESULTS_DIR / "scores.csv", index=False)


def _update_project_readme(runs, notes):
    text = PROJECT_README.read_text()
    if README_START not in text or README_END not in text:
        print(f"No {README_START} block in {PROJECT_README.name}; skipped it")
        return
    table = _leaderboard(runs, notes, link_prefix="results/", heavy=False)
    pattern = re.compile(re.escape(README_START) + ".*?" + re.escape(README_END), re.S)
    block = f"{README_START}\n{table}\n{README_END}"
    PROJECT_README.write_text(pattern.sub(lambda _: block, text))


def build_index():
    runs = _load_runs()
    notes = _load_notes()
    for v in {r["version"] for r in runs} - set(notes["versions"]):
        print(f"{v} has no entry in {NOTES_FILE.relative_to(ROOT)}")
    pages = _write_comparison_pages(runs)
    import report_v1

    for g in sorted({group_of(r["version"]) for r in runs}, key=_version_key):
        if report_v1.uses_v1_report(g + ".0"):
            report_v1.write_group_page(g)
    _write_results_readme(runs, notes, pages)
    _write_scores_csv(runs)
    _update_project_readme(runs, notes)
    print(
        f"Rebuilt {RESULTS_DIR.relative_to(ROOT)}/README.md and the project README table"
    )
