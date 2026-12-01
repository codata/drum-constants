"""Static book data pre-processor for the DRUM Book of Fundamental Constants.

Computes exact Decimal relative uncertainties, release-over-release deltas,
bidirectional formula DAGs, build-time SVG evolution charts, SI redefinition
diffs, verbatim NIST ASCII forensics excerpts, and coverage/validation metrics
into ``book/src/_data/generated/*.json``.
"""

from __future__ import annotations

import json
import math
from decimal import Decimal, localcontext
from html import escape
from pathlib import Path
from typing import Any

import typer
import yaml

from utils.dataset import DATA_DIR, ROOT_DIR, load_dataset
from utils.models import ConstantModel, ConstantValueModel, DatasetModel
from utils.validate import ValidationReport, validate_dataset

app = typer.Typer(help="Generate JSON data bundles and SVG charts for the Eleventy static book.")

DEFAULT_BOOK_DIR = ROOT_DIR / "book"
DEFAULT_OUT_DIR = DEFAULT_BOOK_DIR / "src" / "_data" / "generated"
DEFAULT_GROUPS_PATH = DEFAULT_BOOK_DIR / "src" / "_data" / "groups.yaml"

ROLE_LABELS: dict[str, str] = {
    "defining": "Defining",
    "computed_exact": "Computed Exact",
    "adjusted": "Adjusted",
    "computed_derived": "Computed Derived",
}


def _fmt_sci(d: Decimal, sig: int = 4) -> str:
    """Format a positive or signed Decimal in clean scientific notation (e.g. '1.23e-8')."""
    if d == 0:
        return "0"
    with localcontext() as ctx:
        ctx.prec = max(sig + 10, 40)
        q = f"{d:.{sig - 1}e}"
    # Normalize e+00 / e-08 -> e-8
    mantissa, exp_part = q.split("e")
    exp_int = int(exp_part)
    if "." in mantissa:
        mantissa = mantissa.rstrip("0").rstrip(".")
    if exp_int == 0:
        return mantissa
    return f"{mantissa}e{exp_int}"


def _compute_relative_uncertainty(val: ConstantValueModel) -> str | None:
    """Return u_r = u / |x| formatted in scientific notation, or None if exact."""
    if val.is_exact or val.uncertainty is None:
        return None
    with localcontext() as ctx:
        ctx.prec = 100
        x = abs(Decimal(val.value))
        if x == 0:
            return None
        u = Decimal(val.uncertainty)
        return _fmt_sci(u / x, sig=3)


def _compute_delta_metrics(curr: ConstantValueModel, prev: ConstantValueModel | None) -> dict[str, Any]:
    """Compute exact Decimal deltas between consecutive CODATA releases."""
    if prev is None:
        return {
            "prev_version": None,
            "delta": None,
            "rel_delta": None,
            "sigma_shift": None,
            "uncertainty_improvement": None,
            "role_changed": False,
            "prev_role": None,
        }
    with localcontext() as ctx:
        ctx.prec = 100
        x_curr = Decimal(curr.value)
        x_prev = Decimal(prev.value)
        dx = x_curr - x_prev
        rel_dx = abs(dx) / abs(x_prev) if x_prev != 0 else None

        sigma_shift: str | None = None
        if prev.uncertainty is not None:
            u_prev = Decimal(prev.uncertainty)
            if u_prev > 0:
                sigma_shift = f"{(abs(dx) / u_prev):.2f}"

        u_impr: str | None = None
        if prev.uncertainty is not None and curr.uncertainty is not None:
            u_prev = Decimal(prev.uncertainty)
            u_curr = Decimal(curr.uncertainty)
            if u_curr > 0:
                factor = u_prev / u_curr
                u_impr = f"{factor:.2f}" if factor < 1000 else _fmt_sci(factor, sig=3)
        elif prev.uncertainty is not None and curr.is_exact:
            u_impr = "exact"

    return {
        "prev_version": prev.version,
        "delta": _fmt_sci(dx, sig=4) if dx != 0 else "0",
        "rel_delta": _fmt_sci(rel_dx, sig=3) if rel_dx is not None and rel_dx != 0 else ("0" if dx == 0 else None),
        "sigma_shift": sigma_shift,
        "uncertainty_improvement": u_impr,
        "role_changed": curr.adjustment_role != prev.adjustment_role,
        "prev_role": prev.adjustment_role,
    }


def _match_group(const: ConstantModel, group: dict[str, Any], deprecated_ids: set[str]) -> bool:
    if group.get("deprecated_only"):
        return const.id in deprecated_ids
    if const.id in (group.get("ids") or []):
        return True
    excl = tuple(group.get("exclude_suffixes") or [])
    if excl and const.id.endswith(excl):
        return False
    for prefix in group.get("prefixes") or []:
        if const.id.startswith(prefix):
            return True
    for suffix in group.get("suffixes") or []:
        if const.id.endswith(suffix):
            return True
    return False


def _build_evolution_svg(const: ConstantModel) -> str | None:
    """Generate a theme-aware inline SVG showing value +/- 1-sigma across CODATA releases."""
    chrono = sorted(const.values, key=lambda v: v.version)
    if len(chrono) < 2:
        return None

    with localcontext() as ctx:
        ctx.prec = 100
        vals = [Decimal(v.value) for v in chrono]
        uncs = [Decimal(v.uncertainty) if v.uncertainty else Decimal(0) for v in chrono]
        lows = [x - u for x, u in zip(vals, uncs)]
        highs = [x + u for x, u in zip(vals, uncs)]
        min_y = min(lows)
        max_y = max(highs)
        ref = vals[-1]
        span = max_y - min_y

        width, height = 560, 190
        pad_l, pad_r, pad_t, pad_b = 72, 24, 20, 32
        plot_w = width - pad_l - pad_r
        plot_h = height - pad_t - pad_b

        if span == 0:
            # Constant value unchanged & exact across all releases
            rel_offsets = [0.0 for _ in vals]
            rel_uncs = [0.0 for _ in uncs]
            y_min_f, y_max_f = -1.0, 1.0
        else:
            # Plot relative ppm/ppb or fractional offset from latest value for legibility
            scale_base = abs(ref) if ref != 0 else Decimal(1)
            rel_offsets = [float((v - ref) / scale_base) for v in vals]
            rel_uncs = [float(u / scale_base) for u in uncs]
            lows_f = [o - u for o, u in zip(rel_offsets, rel_uncs)]
            highs_f = [o + u for o, u in zip(rel_offsets, rel_uncs)]
            y_min_f = min(lows_f)
            y_max_f = max(highs_f)
            if y_max_f == y_min_f:
                y_min_f -= 1.0
                y_max_f += 1.0
            margin = (y_max_f - y_min_f) * 0.12
            y_min_f -= margin
            y_max_f += margin

    def map_x(idx: int) -> float:
        if len(chrono) == 1:
            return pad_l + plot_w / 2
        return pad_l + (idx / (len(chrono) - 1)) * plot_w

    def map_y(y_val: float) -> float:
        norm = (y_val - y_min_f) / (y_max_f - y_min_f)
        return pad_t + plot_h - norm * plot_h

    zero_y = map_y(0.0)
    parts: list[str] = [
        f'<svg viewBox="0 0 {width} {height}" class="w-full h-auto text-theme-text" role="img" '
        f'aria-label="Historical value evolution for {escape(const.name)}">',
        f'<line x1="{pad_l}" y1="{zero_y:.1f}" x2="{width - pad_r}" y2="{zero_y:.1f}" '
        f'stroke="currentColor" stroke-opacity="0.22" stroke-dasharray="4 3" />',
        f'<text x="{pad_l - 8}" y="{zero_y + 3:.1f}" text-anchor="end" font-size="10" '
        f'fill="currentColor" fill-opacity="0.65" font-family="monospace">latest</text>',
    ]

    pts: list[str] = []
    for i, val_obj in enumerate(chrono):
        cx = map_x(i)
        cy = map_y(rel_offsets[i])
        pts.append(f"{cx:.1f},{cy:.1f}")
        if rel_uncs[i] > 0:
            y_hi = map_y(rel_offsets[i] + rel_uncs[i])
            y_lo = map_y(rel_offsets[i] - rel_uncs[i])
            parts.append(
                f'<line x1="{cx:.1f}" y1="{y_hi:.1f}" x2="{cx:.1f}" y2="{y_lo:.1f}" '
                f'stroke="#38bdf8" stroke-width="2" stroke-opacity="0.75" />'
            )
            parts.append(
                f'<line x1="{cx - 4:.1f}" y1="{y_hi:.1f}" x2="{cx + 4:.1f}" y2="{y_hi:.1f}" '
                f'stroke="#38bdf8" stroke-width="1.5" stroke-opacity="0.75" />'
            )
            parts.append(
                f'<line x1="{cx - 4:.1f}" y1="{y_lo:.1f}" x2="{cx + 4:.1f}" y2="{y_lo:.1f}" '
                f'stroke="#38bdf8" stroke-width="1.5" stroke-opacity="0.75" />'
            )
        parts.append(
            f'<text x="{cx:.1f}" y="{height - 10}" text-anchor="middle" font-size="10" '
            f'fill="currentColor" fill-opacity="0.75" font-family="monospace">{escape(val_obj.version)}</text>'
        )

    parts.append(
        f'<polyline fill="none" stroke="#0ea5e9" stroke-width="2" points="{" ".join(pts)}" />'
    )
    for i, val_obj in enumerate(chrono):
        cx = map_x(i)
        cy = map_y(rel_offsets[i])
        fill = "#10b981" if val_obj.is_exact else "#0ea5e9"
        parts.append(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="4" fill="{fill}" stroke="var(--color-theme-bg)" stroke-width="1.5">'
            f"<title>{escape(val_obj.version)}: {escape(val_obj.value)}</title></circle>"
        )

    if span == 0:
        parts.append(
            f'<text x="{pad_l + plot_w / 2:.1f}" y="{pad_t + 14}" text-anchor="middle" font-size="10" '
            f'fill="currentColor" fill-opacity="0.7">Exact &amp; invariant across all {len(chrono)} releases</text>'
        )
    else:
        parts.append(
            f'<text x="{pad_l}" y="{pad_t - 4}" font-size="10" fill="currentColor" fill-opacity="0.6">'
            f"Relative offset from {escape(chrono[-1].version)} (±1σ bars)</text>"
        )
    parts.append("</svg>")
    return "".join(parts)


def _build_uncertainty_svg(const: ConstantModel) -> str | None:
    """Generate a log10(u_r) uncertainty-collapse SVG chart across CODATA releases."""
    chrono = sorted(const.values, key=lambda v: v.version)
    points: list[tuple[int, str, float | None]] = []
    with localcontext() as ctx:
        ctx.prec = 100
        for idx, v in enumerate(chrono):
            if v.is_exact or v.uncertainty is None:
                points.append((idx, v.version, None))
            else:
                x = abs(Decimal(v.value))
                u = Decimal(v.uncertainty)
                ur = float(u / x) if x > 0 else 0.0
                points.append((idx, v.version, math.log10(ur) if ur > 0 else None))

    finite_logs = [p[2] for p in points if p[2] is not None]
    if len(finite_logs) < 1 or len(chrono) < 2:
        return None

    min_log = math.floor(min(finite_logs)) - 0.5
    max_log = math.ceil(max(finite_logs)) + 0.5
    if max_log == min_log:
        min_log -= 1.0
        max_log += 1.0

    width, height = 560, 175
    pad_l, pad_r, pad_t, pad_b = 56, 24, 22, 32
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b

    def map_x(idx: int) -> float:
        return pad_l + (idx / (len(chrono) - 1)) * plot_w

    def map_y(log_v: float) -> float:
        norm = (log_v - min_log) / (max_log - min_log)
        return pad_t + plot_h - norm * plot_h

    parts: list[str] = [
        f'<svg viewBox="0 0 {width} {height}" class="w-full h-auto text-theme-text" role="img" '
        f'aria-label="Relative uncertainty log10(u_r) evolution for {escape(const.name)}">',
        f'<text x="{pad_l}" y="{pad_t - 6}" font-size="10" fill="currentColor" fill-opacity="0.65">'
        f"log10(u_r) — lower is more precise</text>",
    ]

    for tick in range(math.ceil(min_log), math.floor(max_log) + 1, 2):
        ty = map_y(float(tick))
        parts.append(
            f'<line x1="{pad_l}" y1="{ty:.1f}" x2="{width - pad_r}" y2="{ty:.1f}" '
            f'stroke="currentColor" stroke-opacity="0.12" />'
        )
        parts.append(
            f'<text x="{pad_l - 8}" y="{ty + 3:.1f}" text-anchor="end" font-size="10" '
            f'fill="currentColor" fill-opacity="0.65" font-family="monospace">1e{tick}</text>'
        )

    line_pts: list[str] = []
    for idx, ver, log_v in points:
        cx = map_x(idx)
        parts.append(
            f'<text x="{cx:.1f}" y="{height - 10}" text-anchor="middle" font-size="10" '
            f'fill="currentColor" fill-opacity="0.75" font-family="monospace">{escape(ver)}</text>'
        )
        if log_v is not None:
            cy = map_y(log_v)
            line_pts.append(f"{cx:.1f},{cy:.1f}")

    if len(line_pts) >= 2:
        parts.append(
            f'<polyline fill="none" stroke="#f59e0b" stroke-width="2" points="{" ".join(line_pts)}" />'
        )

    for idx, ver, log_v in points:
        cx = map_x(idx)
        if log_v is not None:
            cy = map_y(log_v)
            parts.append(
                f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="4" fill="#f59e0b" stroke="var(--color-theme-bg)" stroke-width="1.5">'
                f"<title>{escape(ver)}: u_r ≈ 10^{log_v:.2f}</title></circle>"
            )
        else:
            cy = pad_t + plot_h
            parts.append(
                f'<rect x="{cx - 4:.1f}" y="{cy - 8:.1f}" width="8" height="8" rx="2" fill="#10b981">'
                f"<title>{escape(ver)}: Exact (u_r = 0)</title></rect>"
            )

    parts.append("</svg>")
    return "".join(parts)


def _extract_nist_samples(nist_dir: Path) -> dict[str, Any]:
    """Extract verbatim lines from raw NIST ASCII files for Part II documentation."""
    samples: dict[str, Any] = {}

    def _matching_lines(path: Path, needles: list[str], header_lines: int = 12) -> dict[str, Any]:
        if not path.is_file():
            return {"header": [], "lines": []}
        text_lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        matched: list[str] = []
        for line in text_lines:
            low = line.lower()
            if any(n in low for n in needles):
                matched.append(line.rstrip())
        return {
            "header": [ln.rstrip() for ln in text_lines[:header_lines]],
            "lines": matched[:12],
        }

    samples["nist_1998"] = _matching_lines(
        nist_dir / "1998" / "allascii_1998.txt",
        ["planck constant ", "reduced planck", "fine-structure constant", "boltzmann constant "],
    )
    samples["nist_2010"] = _matching_lines(
        nist_dir / "2010" / "allascii_2010.txt",
        ["planck constant ", "speed of light in vacuum", "fine-structure constant"],
    )
    samples["nist_2022"] = _matching_lines(
        nist_dir / "2022" / "allascii_2022.txt",
        ["planck constant ", "reduced planck", "faraday constant ", "molar gas constant "],
    )

    corrcoef_2018 = nist_dir / "2018" / "corrcoef2018.txt"
    cc_lines: list[str] = []
    if corrcoef_2018.is_file():
        for line in corrcoef_2018.read_text(encoding="utf-8", errors="replace").splitlines():
            if " --- " in line and any(k in line for k in ("Ae ", "ae ", "h ", "al ", "me ")):
                cc_lines.append(line.rstrip())
    samples["corrcoef_2018_ids"] = cc_lines[:10]
    return samples


def generate_book_data(
    *,
    data_dir: Path = DATA_DIR,
    groups_path: Path = DEFAULT_GROUPS_PATH,
    nist_dir: Path = ROOT_DIR / "nist",
    out_dir: Path = DEFAULT_OUT_DIR,
    validation: ValidationReport | None = None,
) -> dict[str, Path]:
    """Build all pre-processed JSON files required by the Eleventy book."""
    dataset: DatasetModel = load_dataset(data_dir)
    if validation is None:
        validation = validate_dataset(dataset, nist_dir=nist_dir, skip_nist=False)

    groups_cfg: list[dict[str, Any]] = yaml.safe_load(groups_path.read_text(encoding="utf-8"))
    latest_ver = dataset.latest_version_id()
    deprecated_ids = set(dataset.deprecated_ids())
    unit_map = {u.id: u for u in dataset.units}
    qty_map = {q.id: q for q in dataset.quantities}
    const_map = {c.id: c for c in dataset.constants}

    # Build reverse formula dependency map (used_in)
    used_in_map: dict[str, list[str]] = {c.id: [] for c in dataset.constants}
    for c in dataset.constants:
        for dep in c.derived_from:
            if dep in used_in_map:
                used_in_map[dep].append(c.id)
    for dep_list in used_in_map.values():
        dep_list.sort()

    # Map every constant to matching thematic groups
    const_groups: dict[str, list[dict[str, str]]] = {c.id: [] for c in dataset.constants}
    for g in sorted(groups_cfg, key=lambda item: item["order"]):
        for c in dataset.constants:
            if _match_group(c, g, deprecated_ids):
                const_groups[c.id].append({"slug": g["slug"], "title": g["title"], "short_title": g["short_title"]})

    constants_out: list[dict[str, Any]] = []
    for const in sorted(dataset.constants, key=lambda c: c.id):
        chrono_vals = sorted(const.values, key=lambda v: v.version)
        enriched_vals: list[dict[str, Any]] = []
        prev_val: ConstantValueModel | None = None
        for v in chrono_vals:
            deltas = _compute_delta_metrics(v, prev_val)
            enriched_vals.append(
                {
                    "version": v.version,
                    "name": v.name,
                    "value": v.value,
                    "value_nist": v.value_nist,
                    "value_source": v.value_source,
                    "uncertainty": v.uncertainty,
                    "relative_uncertainty": _compute_relative_uncertainty(v),
                    "nist_exponent": v.nist_exponent,
                    "units": v.units,
                    "is_exact": v.is_exact,
                    "is_truncated": v.is_truncated,
                    "is_nist_truncated": v.is_nist_truncated,
                    "adjustment_role": v.adjustment_role,
                    "role_label": ROLE_LABELS.get(v.adjustment_role or "", "Historical"),
                    "is_computed": v.is_computed,
                    "significant_digits": v.significant_digits,
                    "fits_float32": v.fits_float32,
                    "fits_float64": v.fits_float64,
                    "recommended_numeric_type": v.recommended_numeric_type,
                    **deltas,
                }
            )
            prev_val = v

        # Reverse to newest-first for display
        enriched_vals_desc = list(reversed(enriched_vals))
        latest_entry = next((x for x in enriched_vals_desc if x["version"] == latest_ver), None)
        display_entry = latest_entry or (enriched_vals_desc[0] if enriched_vals_desc else None)
        is_dep = const.id in deprecated_ids
        unit_obj = unit_map.get(const.unit_id) if const.unit_id else None
        qty_obj = qty_map.get(const.quantity_id)

        constants_out.append(
            {
                "id": const.id,
                "name": const.name,
                "name_fr": const.name_fr,
                "name_bipm_en": const.name_bipm_en,
                "name_bipm_fr": const.name_bipm_fr,
                "quantity_id": const.quantity_id,
                "quantity_name": qty_obj.name if qty_obj else const.quantity_id,
                "unit_id": const.unit_id,
                "unit_nist": const.unit_nist,
                "unit_si_expression": unit_obj.si_expression if unit_obj else None,
                "unit_ucum": unit_obj.ids.get("UCUM") if unit_obj else None,
                "unit_si_uri": unit_obj.si_uri if unit_obj else None,
                "symbol_tex": const.symbol_tex,
                "formula": const.formula,
                "formula_tex": const.formula_tex,
                "derived_from": [
                    {"id": d, "name": const_map[d].name, "symbol_tex": const_map[d].symbol_tex}
                    for d in const.derived_from
                    if d in const_map
                ],
                "used_in": [
                    {"id": u, "name": const_map[u].name, "symbol_tex": const_map[u].symbol_tex}
                    for u in used_in_map.get(const.id, [])
                    if u in const_map
                ],
                "ids": dict(const.ids),
                "nist_url": const.nist_url,
                "qudt_url": const.qudt_url,
                "si_url": const.si_url,
                "w3id_uri": f"https://w3id.org/codata/constants/{const.id}",
                "api_url": f"https://api.codata.org/drum/constants/constants/{const.id}",
                "is_deprecated": is_dep,
                "groups": const_groups[const.id],
                "primary_group": const_groups[const.id][0] if const_groups[const.id] else None,
                "latest_version": latest_ver,
                "current": display_entry,
                "values": enriched_vals_desc,
                "version_count": len(enriched_vals_desc),
                "evolution_svg": _build_evolution_svg(const),
                "uncertainty_svg": _build_uncertainty_svg(const),
            }
        )

    const_out_map = {c["id"]: c for c in constants_out}

    # Groups output
    groups_out: list[dict[str, Any]] = []
    for g in sorted(groups_cfg, key=lambda item: item["order"]):
        members = [
            const_out_map[c.id]
            for c in sorted(dataset.constants, key=lambda x: x.id)
            if _match_group(c, g, deprecated_ids)
        ]
        exact_cnt = sum(1 for m in members if m["current"] and m["current"]["is_exact"])
        dec_cnt = sum(1 for m in members if m["current"] and m["current"]["recommended_numeric_type"] == "decimal")
        groups_out.append(
            {
                "slug": g["slug"],
                "order": g["order"],
                "title": g["title"],
                "short_title": g["short_title"],
                "badge": g.get("badge", g["short_title"]),
                "description": g["description"],
                "count": len(members),
                "exact_count": exact_cnt,
                "decimal_required_count": dec_cnt,
                "constants": [
                    {
                        "id": m["id"],
                        "name": m["name"],
                        "symbol_tex": m["symbol_tex"],
                        "unit_nist": m["unit_nist"],
                        "is_deprecated": m["is_deprecated"],
                        "current": m["current"],
                    }
                    for m in members
                ],
            }
        )

    # Releases output
    chrono_vers = sorted(dataset.versions, key=lambda v: v.id)
    releases_out: list[dict[str, Any]] = []
    prev_ver_id: str | None = None
    prev_present: set[str] | None = None
    for ver in chrono_vers:
        present: list[dict[str, Any]] = []
        role_counts: dict[str, int] = {"defining": 0, "computed_exact": 0, "adjusted": 0, "computed_derived": 0}
        exact_cnt = 0
        measured_cnt = 0
        upgraded_cnt = 0
        trunc_cnt = 0
        nist_trunc_cnt = 0
        role_changes: list[dict[str, Any]] = []
        unc_improvements: list[dict[str, Any]] = []

        for c_out in constants_out:
            v_entry = next((v for v in c_out["values"] if v["version"] == ver.id), None)
            if v_entry is None:
                continue
            present.append({"id": c_out["id"], "name": c_out["name"], "symbol_tex": c_out["symbol_tex"], "entry": v_entry})
            role = v_entry["adjustment_role"]
            if role in role_counts:
                role_counts[role] += 1
            if v_entry["is_exact"]:
                exact_cnt += 1
            else:
                measured_cnt += 1
            if v_entry["value_source"] == "computed":
                upgraded_cnt += 1
            if v_entry["is_truncated"]:
                trunc_cnt += 1
            if v_entry["is_nist_truncated"]:
                nist_trunc_cnt += 1
            if v_entry["role_changed"]:
                role_changes.append(
                    {
                        "id": c_out["id"],
                        "name": c_out["name"],
                        "symbol_tex": c_out["symbol_tex"],
                        "from_role": v_entry["prev_role"],
                        "to_role": role,
                    }
                )
            impr = v_entry.get("uncertainty_improvement")
            if impr and impr != "exact":
                try:
                    factor = float(impr)
                    if factor > 1.05:
                        unc_improvements.append(
                            {
                                "id": c_out["id"],
                                "name": c_out["name"],
                                "factor": impr,
                                "factor_num": factor,
                                "rel_delta": v_entry.get("rel_delta"),
                            }
                        )
                except ValueError:
                    pass

        present_ids = {p["id"] for p in present}
        added_ids = sorted(present_ids - prev_present) if prev_present is not None else []
        retired_ids = sorted(prev_present - present_ids) if prev_present is not None else []
        unc_improvements.sort(key=lambda x: x["factor_num"], reverse=True)

        releases_out.append(
            {
                "id": ver.id,
                "published": ver.published.isoformat(),
                "description": ver.description,
                "prev_version": prev_ver_id,
                "total_count": len(present),
                "exact_count": exact_cnt,
                "measured_count": measured_cnt,
                "computed_upgrades": upgraded_cnt,
                "truncated_drum": trunc_cnt,
                "truncated_nist": nist_trunc_cnt,
                "role_counts": role_counts,
                "added": [{"id": cid, "name": const_out_map[cid]["name"]} for cid in added_ids],
                "retired": [{"id": cid, "name": const_out_map[cid]["name"]} for cid in retired_ids],
                "role_changes": role_changes,
                "top_uncertainty_improvements": unc_improvements[:15],
            }
        )
        prev_ver_id = ver.id
        prev_present = present_ids

    releases_out_desc = list(reversed(releases_out))

    # SI Redefinition 2014 vs 2022 comparison
    gained_exact: list[dict[str, Any]] = []
    lost_exact: list[dict[str, Any]] = []
    newly_added_exact: list[dict[str, Any]] = []
    terminating_rationals: list[dict[str, Any]] = []
    defining_2022: list[dict[str, Any]] = []

    for c_out in constants_out:
        v2014 = next((v for v in c_out["values"] if v["version"] == "2014"), None)
        v2018 = next((v for v in c_out["values"] if v["version"] == "2018"), None)
        v2022 = next((v for v in c_out["values"] if v["version"] == "2022"), None)
        if v2022 and v2022["adjustment_role"] == "defining":
            defining_2022.append(
                {"id": c_out["id"], "name": c_out["name"], "symbol_tex": c_out["symbol_tex"], "v2022": v2022, "v2014": v2014}
            )
        if v2018 and v2018["is_exact"]:
            if v2014 is None:
                newly_added_exact.append({"id": c_out["id"], "name": c_out["name"], "symbol_tex": c_out["symbol_tex"], "v2018": v2018})
            elif not v2014["is_exact"]:
                gained_exact.append(
                    {"id": c_out["id"], "name": c_out["name"], "symbol_tex": c_out["symbol_tex"], "v2014": v2014, "v2018": v2018}
                )
        if v2014 and v2014["is_exact"] and v2018 and not v2018["is_exact"]:
            lost_exact.append(
                {
                    "id": c_out["id"],
                    "name": c_out["name"],
                    "symbol_tex": c_out["symbol_tex"],
                    "formula_tex": c_out["formula_tex"],
                    "v2014": v2014,
                    "v2022": v2022 or v2018,
                }
            )
        if v2022 and v2022["value_source"] == "computed" and not v2022["is_truncated"]:
            terminating_rationals.append(
                {
                    "id": c_out["id"],
                    "name": c_out["name"],
                    "formula": c_out["formula"],
                    "v2022": v2022,
                }
            )

    si_redef_out = {
        "defining_2022": defining_2022,
        "gained_exact": gained_exact,
        "newly_added_exact": newly_added_exact,
        "lost_exact": lost_exact,
        "terminating_rationals": terminating_rationals,
    }

    # Units output
    consts_by_unit: dict[str, list[dict[str, str]]] = {u.id: [] for u in dataset.units}
    for c in sorted(dataset.constants, key=lambda x: x.id):
        if c.unit_id and c.unit_id in consts_by_unit:
            consts_by_unit[c.unit_id].append({"id": c.id, "name": c.name})
    units_out = [
        {
            "id": u.id,
            "name": u.display_name or u.id,
            "parts": list(u.parts),
            "si_expression": u.si_expression,
            "qudt_id": u.ids.get("QUDT"),
            "qudt_uri": f"https://qudt.org/vocab/unit/{u.ids['QUDT']}" if u.ids.get("QUDT") else None,
            "si_id": u.ids.get("SI"),
            "si_uri": u.si_uri,
            "ucum_id": u.ids.get("UCUM"),
            "ucum_uri": u.ucum_uri,
            "wikidata_id": u.ids.get("WIKIDATA"),
            "wikidata_url": f"https://www.wikidata.org/wiki/{u.ids['WIKIDATA']}" if u.ids.get("WIKIDATA") else None,
            "wikipedia": u.wikipedia,
            "constants": consts_by_unit.get(u.id, []),
            "constant_count": len(consts_by_unit.get(u.id, [])),
        }
        for u in sorted(dataset.units, key=lambda item: item.id)
    ]

    # Experimental Concepts & Quantities output
    qty_ids_set = dataset.quantity_ids()
    consts_by_qty: dict[str, list[dict[str, str]]] = {}
    for c in sorted(dataset.constants, key=lambda x: x.id):
        consts_by_qty.setdefault(c.quantity_id, []).append({"id": c.id, "name": c.name})

    narrower_map: dict[str, list[str]] = {cp.id: [] for cp in dataset.concepts}
    used_in_parts_map: dict[str, list[str]] = {cp.id: [] for cp in dataset.concepts}
    part_usage_counts: dict[str, int] = {}
    for cp in dataset.concepts:
        for b in cp.broader:
            if b in narrower_map:
                narrower_map[b].append(cp.id)
        for p in cp.effective_parts:
            part_usage_counts[p] = part_usage_counts.get(p, 0) + 1
            if p in used_in_parts_map:
                used_in_parts_map[p].append(cp.id)

    concepts_out = []
    for cp in sorted(dataset.concepts, key=lambda item: item.id):
        is_qty = cp.id in qty_ids_set
        narrower = sorted(narrower_map.get(cp.id, []))
        used_in_parts = sorted(used_in_parts_map.get(cp.id, []))
        linked_consts = consts_by_qty.get(cp.id, [])
        is_orphan = (
            not is_qty
            and not cp.broader
            and not narrower
            and not cp.effective_parts
            and not used_in_parts
            and not linked_consts
        )
        concepts_out.append(
            {
                "id": cp.id,
                "name": cp.name,
                "name_fr": cp.name_fr,
                "definition": cp.definition,
                "notation_tex": cp.notation_tex,
                "is_quantity": is_qty,
                "is_ratio": cp.is_ratio,
                "is_relationship": cp.is_relationship,
                "is_orphan": is_orphan,
                "broader": list(cp.broader),
                "narrower": narrower,
                "parts": cp.effective_parts,
                "used_in_parts": used_in_parts,
                "wikidata_id": cp.ids.get("WIKIDATA"),
                "wikidata_url": cp.wikidata_url,
                "constants": linked_consts,
            }
        )

    # Stats & Quality summary
    active_consts = [c for c in constants_out if not c["is_deprecated"]]
    storage_counts = {"float32": 0, "float64": 0, "decimal": 0}
    for c in active_consts:
        if c["current"]:
            rt = c["current"]["recommended_numeric_type"]
            storage_counts[rt] = storage_counts.get(rt, 0) + 1

    qudt_mapped = sum(1 for c in dataset.constants if c.ids.get("QUDT"))
    si_const_mapped = sum(1 for c in dataset.constants if c.ids.get("SI"))
    ucum_const_mapped = sum(1 for c in dataset.constants if c.ids.get("UCUM"))
    fr_mapped = sum(1 for c in dataset.constants if c.name_fr)
    tex_mapped = sum(1 for c in dataset.constants if c.symbol_tex)
    formula_mapped = sum(1 for c in dataset.constants if c.formula)
    si_unit_mapped = sum(1 for u in dataset.units if u.ids.get("SI"))
    ucum_unit_mapped = sum(1 for u in dataset.units if u.ids.get("UCUM") and u.ids.get("UCUM") != "?")

    stats_out = {
        "schema_version": dataset.schema_version,
        "latest_version": latest_ver,
        "release_count": len(dataset.versions),
        "total_constants": len(dataset.constants),
        "active_constants": len(active_consts),
        "deprecated_constants": len(deprecated_ids),
        "total_values": sum(len(c.values) for c in dataset.constants),
        "total_quantities": len(dataset.quantities),
        "total_concepts": len(dataset.concepts),
        "total_units": len(dataset.units),
        "exact_2022": sum(1 for c in active_consts if c["current"] and c["current"]["is_exact"]),
        "measured_2022": sum(1 for c in active_consts if c["current"] and not c["current"]["is_exact"]),
        "computed_upgrades_total": validation.stats.get("computed_exact_upgraded", 0),
        "computed_upgrades_2022": validation.stats.get("computed_exact_upgraded_latest", 0),
        "terminating_rationals_2022": validation.stats.get("terminating_exact_recovered_latest", 0),
        "formulas_checked": validation.stats.get("formulas_checked", 0),
        "formulas_passed": validation.stats.get("formulas_passed", 0),
        "nist_checked_values": validation.stats.get("nist_checked_values", 0),
        "storage_2022": storage_counts,
        "top_concept_parts": [
            {"id": pid, "count": cnt}
            for pid, cnt in sorted(part_usage_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:18]
        ],
        "coverage": [
            {"label": "NIST Identifiers", "scope": "Constants", "mapped": len(dataset.constants), "total": len(dataset.constants)},
            {"label": "QUDT Constants", "scope": "Constants", "mapped": qudt_mapped, "total": len(dataset.constants)},
            {"label": "French Labels (@fr)", "scope": "Constants", "mapped": fr_mapped, "total": len(dataset.constants)},
            {"label": "LaTeX Symbols", "scope": "Constants", "mapped": tex_mapped, "total": len(dataset.constants)},
            {"label": "Computable Formulas", "scope": "Constants", "mapped": formula_mapped, "total": len(dataset.constants)},
            {"label": "SI Reference Point", "scope": "Constants", "mapped": si_const_mapped, "total": len(dataset.constants)},
            {"label": "UCUM Constant Codes", "scope": "Constants", "mapped": ucum_const_mapped, "total": len(dataset.constants)},
            {"label": "SI Digital Framework", "scope": "Units", "mapped": si_unit_mapped, "total": len(dataset.units)},
            {"label": "UCUM Unit Codes", "scope": "Units", "mapped": ucum_unit_mapped, "total": len(dataset.units)},
        ],
        "validation": {
            "passed": validation.passed,
            "error_count": validation.error_count,
            "warning_count": validation.warning_count,
            "diagnostics": [d.model_dump() for d in validation.diagnostics],
            "identity_checks": [ic.model_dump() for ic in validation.identity_checks],
        },
        "unmapped_qudt": [
            {"id": c.id, "name": c.name, "nist": c.ids.get("NIST")}
            for c in sorted(dataset.constants, key=lambda x: x.id)
            if not c.ids.get("QUDT")
        ],
        "units_without_ucum": [
            {"id": u.id, "name": u.display_name or "—", "parts": list(u.parts)}
            for u in sorted(dataset.units, key=lambda x: x.id)
            if not u.ids.get("UCUM") or u.ids.get("UCUM") == "?"
        ],
    }

    nist_samples_out = _extract_nist_samples(nist_dir)

    out_dir.mkdir(parents=True, exist_ok=True)
    payloads: dict[str, Any] = {
        "constants.json": constants_out,
        "groups.json": groups_out,
        "releases.json": releases_out_desc,
        "si_redefinition.json": si_redef_out,
        "units.json": units_out,
        "concepts.json": concepts_out,
        "stats.json": stats_out,
        "nist_samples.json": nist_samples_out,
    }
    written: dict[str, Path] = {}
    for filename, data in payloads.items():
        target = out_dir / filename
        target.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        written[filename] = target
    return written


@app.command()
def main(
    data_dir: Path = typer.Option(DATA_DIR, "--data-dir", help="Path to data/ YAML directory"),
    groups_path: Path = typer.Option(DEFAULT_GROUPS_PATH, "--groups", help="Path to book groups.yaml"),
    nist_dir: Path = typer.Option(ROOT_DIR / "nist", "--nist-dir", help="Path to nist/ directory"),
    out_dir: Path = typer.Option(DEFAULT_OUT_DIR, "--out-dir", help="Output directory for generated JSON"),
) -> None:
    """Generate enriched JSON data bundles and SVG charts for the DRUM Book."""
    written = generate_book_data(
        data_dir=data_dir,
        groups_path=groups_path,
        nist_dir=nist_dir,
        out_dir=out_dir,
    )
    for name, path in written.items():
        typer.echo(f"Wrote {name} -> {path}")


if __name__ == "__main__":
    app()
