# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

高校专业综合评分系统 v6.1 — a single-file web app for comparing **124** university majors across 6 dimensions with 8 weight presets. Zero dependencies: Python stdlib server + vanilla HTML/CSS/JS frontend.

### v6.1 What's New (2026-07-01)

| Feature | Description |
|---------|-------------|
| 🔥 Composite Popularity | 35% trend + 25% employment + 20% salary + 20% AI resilience. Emoji indicator in UI |
| 🎓 Degree Differentiation | Auto-generated bachelor/master differences for ALL 124 majors (was 14) |
| 📝 Student Advice Tab | Personalized advice per major: school choice, degree path, AI strategy, career planning |
| 🏙️ City Recommendations | 30+ industry cluster mappings, shown in career tab and advice tab |
| 🤖 Simplified AI Analysis | ~180 chars avg (down from ~400), 3 high-risk + 3 low-risk + 1 strategy line |
| 💰 Salary Premium Display | Bachelor vs master salary comparison banner in career tab |
| 📊 Full-dataset Normalization | Scoring now normalizes against all 124 majors, so 2-major comparisons show meaningful scores |

## Commands

```bash
# Start the server
cd "D:\claude code\.claude\major-scorer-v4"
python server.py                    # → http://localhost:8888

# Force restart (Windows)
taskkill //F //IM python.exe && python server.py

# Run data enrichment (regenerates majors_full_v6.json from majors_full.json)
python enrich_data.py

# Verify JSON integrity
python -c "import json; json.load(open('majors_full_v6.json','r',encoding='utf-8')); print('OK')"

# Check data stats
python -c "
import json
with open('majors_full_v6.json','r',encoding='utf-8') as f:
    data = json.load(f)
print(f'{len(data)} majors')
cats = {}
for m in data:
    c = m.get('category','?')
    cats[c] = cats.get(c,0)+1
for k,v in sorted(cats.items(), key=lambda x:-x[1]):
    print(f'  {k}: {v}')
"
```

## Architecture

**Data flow:** `majors_full_v6.json` → `server.py` (loads into memory at startup, serves via REST endpoints) → `templates/index.html` (single-page app). Fallback: if v6 is missing, server loads `majors_full.json`.

**No build step, no framework, no npm.** SVG charts (radar, single-trend, multi-trend) are hand-generated as template literals — no charting library.

**Server (server.py)** — `HTTPServer` + `BaseHTTPRequestHandler`:
- Loads JSON once at startup into `MAJORS` global
- JSON responses auto gzip-compressed when >512 bytes
- Static files served with ETag-based 304 responses
- Security headers on all responses: `X-Content-Type-Options`, `X-Frame-Options`, `X-XSS-Protection`, `Referrer-Policy`
- `/api/score` does weighted-sum scoring then Min-Max normalization to 0–100. **Normalization uses the full 124-major dataset** for min/max so comparisons with any subset yield meaningful scores. Input weights clamped to [0, 10].
- Composite `popularity` score computed per-major: 35% weighted recent trend (2023-25) + 25% employment + 20% salary + 20% AI resilience

**Frontend (templates/index.html)** — ~1780 lines, all inline:
- 5 top-level tabs, detail modal with **7 sub-tabs**: 概览 / 就业 / 教育 / 趋势 / AI / 建议 / 20年
- localStorage keys: `majors_v4_fav` (favorite IDs), `majors_v4_theme` (`"dark"`|`"light"`)
- Theme: `data-theme` attribute on `<html>` + CSS custom properties
- SVG colors via `getThemeColors()` with caching — never hardcode colors
- **Wizard**: 7 steps, Q1 is multi-select field interests. Boosts matching majors (+8 category match, +12 subcategory match) in the score results.
- **Popularity display**: 🔥(≥7.5) / ✨(≥5.5) / 💡(≥4) / ❄️(<4) emoji indicator with color-coded value
- **Degree premium banner**: Shows bachelor vs master starting salary comparison in career tab
- Key JS functions: `renderCareerContent(m,degree)`, `switchModalDegree(degree)`, `renderSchoolRecs(m)`, `getSimilar(mid)`, `buildTrendChart(m)`, `buildMultiTrendChart(majors)`

**Data enrichment (enrich_data.py)** — run whenever `majors_full.json` is modified:
- Generates `majors_full_v6.json` from `majors_full.json`
- Adds **8 computed fields**: `trend_analysis`, `history_note`, `ai_analysis`, `match_detail`, `recommend_schools`, `student_advice`, `recommend_cities`, plus auto-differentiated `directions`/`real_salary` for bachelor vs master
- Fixes `trend_history` for 11 majors with hand-crafted curves in `fix_trend_history()`
- `UNIVERSITY_RECS` dict is the **single source of truth** for school recommendations — edit it there, then re-run
- `CITY_RECS` mappings in `get_city_recommendations()` — 30+ industry cluster → city mappings
- Idempotent: safe to re-run any number of times
- New functions: `generate_student_advice()`, `differentiate_degree_data()`, `get_city_recommendations()`

## Data files

| File | Role |
|------|------|
| `majors_full_v6.json` | **Canonical data file** (~948 KB). Server loads this first. |
| `majors_full.json` | v5.2 base data (~509 KB). Fallback if v6 is missing. Input for `enrich_data.py`. |
| `enrich_data.py` | Generates `majors_full_v6.json`. Adds 8 fields + fixes trend_history + auto-differentiates degree data. Idempotent. |
| `majors_full_v5_backup.json` | Auto-created backup on first enrichment run. |
| `server.py` | HTTP server with REST API. Port 8888 (+8889-8892 fallback). |
| `templates/index.html` | Single-page frontend (~1780 lines). All CSS/JS inline. |
| `启动.bat` | Windows double-click launcher |

## Data structure

### v5.2 base fields (every major must have these)

```json
{
  "id": "cs", "name": "计算机科学与技术",
  "category": "工学", "subcategory": "计算机类",
  "scores": {"edu": 7, "emp": 9, "sal": 9, "env": 8, "comf": 5, "stab": 6},
  "intro": "...", "pros": [...], "cons": [...], "daily": "...",
  "destinations": ["互联网公司", "..."],
  "trend": "up|stable|down",
  "trend_note": "...", "ai_risk": 6, "school_sensitivity": 7,
  "study_difficulty": 7, "civil_service": 6, "gender_friendly": 8,
  "match_types": ["数学好", "爱编程"],
  "trend_history": {"2005": 3.5, ..., "2025": 5.8}
}
```

### ⚠️ Degree-specific fields (critical format)

`directions` and `real_salary` **must** use the nested degree format. **Bachelor and master data MUST differ** — if they are identical, `enrich_data.py` auto-generates differences (master: +30% high-end roles, +35-50% salary premium).

```json
{
  "directions": {
    "bachelor": [{"name": "软件开发", "pct": 30, "sal": 8, "stab": 6}, ...],
    "master":   [{"name": "AI研发", "pct": 35, "sal": 10, "stab": 7}, ...]
  },
  "real_salary": {
    "bachelor": {"start": "8-15K/月", "mid": "20-40K/月", "top": "50-80K/月", "note": "一线城市BAT"},
    "master":   {"start": "15-25K/月", "mid": "30-55K/月", "top": "70-120K/月", "note": "一线大厂SSP"}
  }
}
```

The frontend falls back gracefully if it encounters the old flat format, but all new majors must use the nested format. The degree toggle in the career tab switches between `bachelor` and `master` keys.

### v6.1 enriched fields (auto-generated by enrich_data.py)

```json
{
  "trend_analysis": "【平稳期】10年前景分析 (~150 chars)...",
  "history_note": "📅 20年产业变迁:\n2005-2012: ...",
  "ai_analysis": "🔴 AI替代风险: 7/10 (高)\n🤖 易被替代:\n  • ...\n🛡️ 人类优势:\n  • ...\n💡 建议: ...",
  "match_detail": "👤 性格特质：...\n🧠 MBTI参考类型：...\n💼 工作风格偏好：...\n🎯 核心职业价值观：...",
  "recommend_schools": {
    "bachelor": [{"name": "清华大学", "note": "..."}, ...],
    "master":   [{"name": "清华大学", "note": "..."}, ...]
  },
  "student_advice": "📝 给XX学生的建议：\n1. ...\n2. ...",
  "recommend_cities": ["北京(字节/百度)", "深圳(腾讯/华为)", ...]
}
```

- `trend_analysis` and `history_note` are split from the old `trend_note` (which mixed both).
- `ai_analysis` is simplified to ~180 chars: risk emoji + 3 high-risk tasks + 3 low-risk tasks + 1 strategy line.
- `recommend_schools` is matched by subcategory → fuzzy match → category fallback.
- `student_advice` generates 3-5 personalized tips based on scores, AI risk, trend, and category.
- `recommend_cities` maps subcategory → 30+ industry cluster cities with company names.
- University data in `UNIVERSITY_RECS` dict — covers all 11 categories.

## Scoring algorithm

```
raw_score = Σ(weight[dim] × scores[dim])   for dim in [edu, emp, sal, env, comf, stab]
final_score = (raw_score - min_all_raw) / (max_all_raw - min_all_raw) × 100
```

- **Normalization uses the full 124-major dataset** (not the filtered subset). This ensures comparisons with 2-4 majors still show meaningful relative scores.
- Weights from 8 presets or custom sliders, clamped to [0, 10].
- Wizard adds field-preference boosting (+8 category, +12 subcategory) after normalization.

### Popularity calculation

```
trend_recent = trend[2023]×0.2 + trend[2024]×0.3 + trend[2025]×0.5
popularity = trend_recent×0.35 + emp×0.25 + sal×0.20 + (10-ai_risk)×0.20
```

Ranges: 🔥≥7.5 (大热, ~22 majors) | ✨≥5.5 (热门, ~86) | 💡≥4 (温门, ~16) | ❄️<4 (冷门, ~0).

## Wizard field-of-interest mapping

The wizard's Q1 (multi-select field interests) boosts matching majors. Category/subcategory mappings are defined in `FIELD_CATEGORY_MAP` and `FIELD_SUB_MAP` in index.html. Field IDs: `cs_it`, `ee_chip`, `mech_auto`, `civil_arch`, `chem_material`, `med_bio`, `econ_mgmt`, `law_gov`, `humanities`, `science`, `art_design`, `agriculture`, `all`.

## Critical caveats

1. **Windows encoding:** `main()` in server.py must use ASCII-only print statements. Emoji/Unicode in print → `UnicodeEncodeError: 'gbk'`. The `sys.stdout` redirect to UTF-8 at the top handles non-main code paths.
2. **Chinese quotes in strings:** Do not use `"` (U+0022, ASCII double-quote) inside Python double-quoted strings that contain Chinese text. Use Chinese quotation marks `""` (U+201C/U+201D) instead.
3. **Browser cache:** After HTML edits, hard-refresh (Ctrl+Shift+R). ETag-based caching reduces but doesn't eliminate this need.
4. **Port conflicts:** Server tries 8888→8892. If all occupied, `taskkill //F //IM python.exe` first.
5. **JSON corruption:** If the server loads 0 majors, the JSON is likely malformed. Validate, restore from backup.
6. **New major IDs:** Must be unique lowercase English (e.g., `"cs"`, `"oralmed"`). Must include all v5.2 + v6.1 fields. Check for ID collisions before adding. Run `enrich_data.py` afterwards.
7. **trend_history accuracy:** Some majors have manually-fixed trend_history curves (see `fix_trend_history()` in `enrich_data.py`). When editing these majors, do not overwrite the fixed trend_history with auto-generated data.
8. **Degree-specific format:** `directions` and `real_salary` must use `{bachelor: [...], master: [...]}` nested format with **different** values for each degree. Run `enrich_data.py` to auto-generate differences.
9. **Comparison scoring:** The `/api/score` endpoint with `majors=id1,id2` parameter now returns meaningful scores (not always 100 vs 0) because normalization uses the full dataset's min/max.
10. **Data regeneration:** After any manual edit to `majors_full.json`, always re-run `enrich_data.py` to regenerate `student_advice`, `recommend_cities`, `ai_analysis`, and degree differentiation.
