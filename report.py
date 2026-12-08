"""
Module: report.py
Description: FastAPI router handling report generation strictly from dedicated 
             copied databases (central_{org_slug}_copied.db).
"""

from fastapi import APIRouter, Query
from fastapi.responses import HTMLResponse
import sqlite3
import os
import html
import pandas as pd

router = APIRouter(prefix="/api/reports", tags=["Reports"])

def get_strict_copied_db_path(org_slug: str) -> str:
    slug = org_slug.lower().strip()
    return f"central_{slug}_copied.db"


@router.get("/{org_slug}/tables")
def get_copied_tables_for_organization(org_slug: str):
    db_file = get_strict_copied_db_path(org_slug)
    
    if not os.path.exists(db_file):
        return {
            "success": True, 
            "tables": [], 
            "message": f"No copied database found for '{org_slug}'."
        }

    try:
        conn = sqlite3.connect(db_file)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';")
        tables = [row["name"] for row in cursor.fetchall()]
        conn.close()

        return {
            "success": True,
            "tables": tables,
            "message": f"Tables loaded successfully from {db_file}."
        }
    except Exception as e:
        return {"success": False, "error": str(e), "tables": []}


# ---------------------------------------------------------------------------
# Justice traffic accidents - matrix (pivot) report
# ---------------------------------------------------------------------------
TRAFFIC_TABLE_PREFIX = "justice_traffic_accidents"      # matches justice_traffic_accidents AND ..._saved
DEFAULT_TRAFFIC_TABLE = "justice_traffic_accidents_saved"
SHOW_GRAND_TOTAL = False     # accidents and victims are different units; set True to add them together
ACCIDENT_TYPES = ["DEATH", "SERIOUS_INJURY", "SLIGHT_INJURY", "PROPERTY_DAMAGE"]
VICTIM_TYPES = ["DEATH", "SERIOUS_INJURY", "SLIGHT_INJURY"]
MALE_VALUES = "('MALE','M','ወንድ')"
FEMALE_VALUES = "('FEMALE','F','ሴት')"

# normalised SQL expressions: 'Serious Injury ' -> 'SERIOUS_INJURY'
CAT = "UPPER(TRIM(metric_category))"
TYPE = "UPPER(REPLACE(REPLACE(TRIM(metric_type),' ','_'),'-','_'))"
SEX = "UPPER(TRIM(COALESCE(gender,'')))"
NUM = "CAST(REPLACE(REPLACE(TRIM(CAST(value AS TEXT)),',',''),' ','') AS REAL)"   # '1,200' -> 1200


def resolve_traffic_table(conn, table: str) -> str:
    """Only allow a real table whose name starts with justice_traffic_accidents (prevents SQL injection)."""
    if not table.startswith(TRAFFIC_TABLE_PREFIX):
        raise ValueError(f"Table '{table}' is not a traffic accidents table.")
    ok = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone()
    if not ok:
        raise ValueError(f"Table '{table}' not found.")
    return table


def _sum_case(category: str, mtype: str, sex_values: str = None) -> str:
    cond = f"{CAT}='{category}' AND {TYPE}='{mtype}'"
    if sex_values:
        cond += f" AND {SEX} IN {sex_values}"
    return f"SUM(CASE WHEN {cond} THEN {NUM} ELSE 0 END)"


def get_table_columns(conn, table: str):
    return [r[1] for r in conn.execute(f'PRAGMA table_info("{table}")').fetchall()]


def build_filter(conn, table: str, column: str = None, value: str = None):
    """Same behaviour as the other tables: a chosen column + typed value (LIKE), or all columns if no column."""
    if not value:
        return "", []
    cols = get_table_columns(conn, table)
    if column:
        if column not in cols:
            raise ValueError(f"Column '{column}' not found.")
        return f'CAST("{column}" AS TEXT) LIKE ?', [f"%{value}%"]
    return "(" + " OR ".join(f'CAST("{c}" AS TEXT) LIKE ?' for c in cols) + ")", [f"%{value}%"] * len(cols)


def build_traffic_sql(table: str, filter_sql: str = "") -> str:
    cols = []
    for t in ACCIDENT_TYPES:
        k = t.lower()
        cols.append(f"{_sum_case('ACCIDENT', t, MALE_VALUES)} AS acc_{k}_m")
        cols.append(f"{_sum_case('ACCIDENT', t, FEMALE_VALUES)} AS acc_{k}_f")
        cols.append(f"{_sum_case('ACCIDENT', t)} AS acc_{k}_all")
    for t in VICTIM_TYPES:
        k = t.lower()
        cols.append(f"{_sum_case('VICTIM', t, MALE_VALUES)} AS vic_{k}_m")
        cols.append(f"{_sum_case('VICTIM', t, FEMALE_VALUES)} AS vic_{k}_f")
        cols.append(f"{_sum_case('VICTIM', t)} AS vic_{k}_all")

    region_key = "LOWER(TRIM(COALESCE(NULLIF(TRIM(region_english),''), region_amharic)))"
    return (
        "SELECT CAST(year AS INTEGER) AS year,\n       MAX(region_amharic) AS region_amharic, MAX(region_english) AS region_english,\n       "
        + ",\n       ".join(cols)
        + f"\nFROM {table}"
        + (f"\nWHERE {filter_sql}" if filter_sql else "")
        + f"\nGROUP BY CAST(year AS INTEGER), {region_key}"
        + "\nORDER BY CAST(year AS INTEGER), LOWER(MAX(region_english))"
    )


def _no_data_html(column: str = None, value: str = None) -> str:
    if value:
        where = (f"column <strong>{html.escape(column.replace('_', ' ').upper())}</strong>" if column
                 else "<strong>any column</strong>")
        msg = f"No data found: no records in {where} match <strong>&ldquo;{html.escape(value)}&rdquo;</strong>."
    else:
        msg = "No data found: this table has no traffic accident records."
    return ('<div id="trafficNoData" style="padding:32px;text-align:center;color:#c2410c;'
            f'font-size:14px;font-weight:600;border:1px dashed #fdba74;background:#fff7ed;">{msg}</div>')


def _fmt(n):
    n = float(n or 0)
    return f"{int(n):,}" if n == int(n) else f"{n:,.2f}"


def build_check_html(conn, table: str, filter_sql: str, params: list) -> str:
    """Reconciles the matrix with the raw rows so every number can be verified."""
    where = f"WHERE {filter_sql}" if filter_sql else ""
    sex_case = (f"CASE WHEN {SEX} IN {MALE_VALUES} THEN 'MALE' WHEN {SEX} IN {FEMALE_VALUES} THEN 'FEMALE' "
                f"WHEN {SEX}='' THEN '(blank)' ELSE {SEX} END")
    detail = conn.execute(
        f"SELECT CAST(year AS INTEGER) AS y, {CAT} AS c, {TYPE} AS t, {sex_case} AS g, "
        f"COUNT(*) AS n, SUM({NUM}) AS s FROM {table} {where} GROUP BY 1,2,3,4 ORDER BY 1,2,3,4",
        params).fetchall()

    region_key = "LOWER(TRIM(COALESCE(NULLIF(TRIM(region_english),''), region_amharic)))"
    dups = conn.execute(
        f"SELECT COUNT(*) FROM (SELECT 1 FROM {table} {where} "
        f"GROUP BY CAST(year AS INTEGER), {region_key}, {CAT}, {TYPE}, {SEX} HAVING COUNT(*) > 1)", params).fetchone()[0]

    clean = "REPLACE(REPLACE(TRIM(CAST(value AS TEXT)),',',''),' ','')"
    bad_numbers = conn.execute(
        f"SELECT COUNT(*) FROM {table} {where} {'AND' if where else 'WHERE'} "
        f"value IS NOT NULL AND {clean} <> '' AND {clean} GLOB '*[^0-9.]*'", params).fetchone()[0]

    dup_rows = conn.execute(
        f"SELECT MAX(region_english) AS r, CAST(year AS INTEGER) AS y, {CAT} AS c, {TYPE} AS t, {SEX} AS g, COUNT(*) AS n "
        f"FROM {table} {where} GROUP BY CAST(year AS INTEGER), {region_key}, {CAT}, {TYPE}, {SEX} "
        f"HAVING COUNT(*) > 1 ORDER BY n DESC LIMIT 8", params).fetchall()

    def recognised(c, t):
        return (c == "ACCIDENT" and t in ACCIDENT_TYPES) or (c == "VICTIM" and t in VICTIM_TYPES)

    db_total = sum(r["s"] or 0 for r in detail)
    used_total = sum(r["s"] or 0 for r in detail if recognised(r["c"], r["t"]))
    skipped = [r for r in detail if not recognised(r["c"], r["t"])]
    by_cat = {}
    for r in detail:
        if recognised(r["c"], r["t"]):
            by_cat[r["c"]] = by_cat.get(r["c"], 0) + (r["s"] or 0)

    warns = []
    if skipped:
        names = ", ".join(sorted({f"{r['c']} / {r['t']}" for r in skipped}))
        warns.append(f"{_fmt(db_total - used_total)} in the data is NOT in the matrix because its category/type "
                     f"is not recognised: {html.escape(names)}. Add them to ACCIDENT_TYPES / VICTIM_TYPES in report.py.")
    no_sex = sum(r["s"] or 0 for r in detail
                 if r["c"] == "VICTIM" and recognised(r["c"], r["t"]) and r["g"] not in ("MALE", "FEMALE"))
    if no_sex:
        warns.append(f"{_fmt(no_sex)} victims have no (or an unknown) sex. They are counted in the victim TOTAL "
                     "but not in MALE or FEMALE, so Male + Female is lower than Total.")
    if dups:
        examples = "; ".join(f"{html.escape(str(r['r']))} {r['y']} {html.escape(r['c'])}/{html.escape(r['t'])}/"
                             f"{html.escape(r['g'] or 'blank')} x{r['n']}" for r in dup_rows)
        warns.append(f"{dups} combination(s) of year + region + category + type + sex are stored more than once "
                     f"(repeated saves?). All copies are added together, which doubles those numbers. Examples: {examples}")
    if bad_numbers:
        warns.append(f"{bad_numbers} value(s) are not numbers (text such as 'N/A') and count as 0.")

    warn_html = "".join(f'<p style="color:#b45309;font-size:12px;margin:4px 0;">&#9888; {w}</p>' for w in warns)
    ok_html = ('' if warns else '<p style="color:#047857;font-size:12px;margin:4px 0;">&#10003; '
               'Every row of the data .</p>')

    rows_html = "".join(
        f'<tr style="{"" if recognised(r["c"], r["t"]) else "background:#fff7ed;"}">'
        f'<td>{r["y"] or "-"}</td><td class="text-left">{html.escape(r["c"])}</td>'
        f'<td class="text-left">{html.escape(r["t"])}</td><td>{html.escape(r["g"])}</td>'
        f'<td>{r["n"]}</td><td>{_fmt(r["s"])}</td>'
        f'<td>{"in matrix" if recognised(r["c"], r["t"]) else "NOT in matrix"}</td></tr>' for r in detail)

    cat_line = " &nbsp;|&nbsp; ".join(f"<strong>{html.escape(c)}</strong>: {_fmt(v)}" for c, v in sorted(by_cat.items()))
    return (
        '<div style="margin-top:14px;font-size:12px;">'
        f'<p><strong>accident and victims</strong> - sum of values by category (shown separately, never mixed): {cat_line}</p>'
        + warn_html + ok_html +
        '<details style="margin-top:6px;"><summary style="cursor:pointer;color:#1d4ed8;">'
        'Show raw totals behind the matrix</summary>'
        '<table class="table-ess" style="margin-top:6px;max-width:760px;"><thead><tr><th>YEAR</th><th>METRIC CATEGORY</th>'
        '<th>METRIC TYPE</th><th>GENDER</th><th>ROWS</th><th>SUM OF VALUE</th><th>STATUS</th></tr></thead><tbody>'
        + rows_html + '</tbody></table></details></div>'
    )


def _cell(n, bold=False):
    n = int(n or 0)
    txt = str(n) if n > 0 else "-"
    return f"<td><strong>{txt}</strong></td>" if bold else f"<td>{txt}</td>"


def render_traffic_matrix(rows, accident_by_sex: bool) -> str:
    """
    One block per region (region and year are written once, not repeated):

        ACCIDENT           Death | Serious | Slight | Property damage | Total
        VICTIM - MALE      Death | Serious | Slight |       -         | Total
        VICTIM - FEMALE    ...
        VICTIM - TOTAL     (male + female, plus any victims with no sex recorded)
    """
    label = {"DEATH": "ሞት<br>DEATH", "SERIOUS_INJURY": "ከባድ የአካል ጉዳት<br>SERIOUS INJURY",
             "SLIGHT_INJURY": "ቀላል የአካል ጉዳት<br>SLIGHT INJURY", "PROPERTY_DAMAGE": "የንብረት ጉዳት<br>PROPERTY DAMAGE"}

    header = (
        '<table class="table-ess" id="trafficAbstractTable"><thead><tr>'
        '<th style="width:170px;">ክልል<br>REGION</th><th>ዓመት<br>YEAR</th><th style="width:190px;">ምድብ<br>CATEGORY</th>'
        + "".join(f"<th>{label[t]}</th>" for t in ACCIDENT_TYPES)
        + "<th>ድምር<br>TOTAL</th></tr></thead><tbody>"
    )

    def v(r, key):
        return int(r[key] or 0)

    def block(r):
        """[(row label, [value per ACCIDENT_TYPES column or None], bold?)]"""
        def acc(sfx):
            return [v(r, f"acc_{t.lower()}_{sfx}") for t in ACCIDENT_TYPES]

        def vic(sfx):
            return [v(r, f"vic_{t.lower()}_{sfx}") if t in VICTIM_TYPES else None for t in ACCIDENT_TYPES]

        out = [("አደጋ / ACCIDENT", acc("all"), True)]
        if accident_by_sex:
            out += [("አደጋ ወንድ / ACCIDENT - MALE", acc("m"), False),
                    ("አደጋ ሴት / ACCIDENT - FEMALE", acc("f"), False)]
        out += [("ተጎጂ ወንድ / VICTIM - MALE", vic("m"), False),
                ("ተጎጂ ሴት / VICTIM - FEMALE", vic("f"), False),
                ("ተጎጂ ድምር / VICTIM - TOTAL", vic("all"), True)]
        return out

    def block_html(region_html, year_html, blk, shade=False):
        n, out = len(blk), []
        bg = "background-color:#f1f5f9;" if shade else ""
        for i, (lab, vals, bold) in enumerate(blk):
            top = "border-top:2px solid #1e293b;" if i == 0 else ""
            tds = ""
            if i == 0:
                tds += (f'<td rowspan="{n}" class="text-left font-bold" style="vertical-align:middle;{bg}">{region_html}</td>'
                        f'<td rowspan="{n}" style="vertical-align:middle;{bg}">{year_html}</td>')
            tds += f'<td class="text-left" style="{"font-weight:700;" if bold else ""}{bg}">{lab}</td>'
            for x in vals:
                if x is None:
                    tds += f'<td style="{bg}">-</td>'
                else:
                    tds += f'<td style="{"font-weight:700;" if bold else ""}{bg}">{x if x else "-"}</td>'
            tot = sum(x for x in vals if x is not None)
            tds += f'<td style="font-weight:700;{bg}">{tot if tot else "-"}</td>'
            out.append(f'<tr style="{top}">{tds}</tr>')
        return "".join(out)

    body, totals = [], None
    for r in rows:
        blk = block(r)
        totals = [(l, vals[:], b) for l, vals, b in blk] if totals is None else [
            (l, [None if (x is None) else x + y for x, y in zip(tv, vals)], b)
            for (l, tv, b), (_, vals, _b) in zip(totals, blk)]
        name = f"{html.escape(r['region_amharic'] or '')} / {html.escape(r['region_english'] or '')}"
        body.append(block_html(name, int(r["year"] or 0) or "-", blk))

    total_html = block_html("ድምር / TOTAL", "", totals, shade=True) if totals else ""
    return header + "".join(body) + total_html + "</tbody></table>"


# NOTE: these 3-segment routes are declared before the generic /{org_slug}/{table_name} route
@router.get("/{org_slug}/traffic_matrix/sql")
def traffic_matrix_sql(org_slug: str, table: str = DEFAULT_TRAFFIC_TABLE):
    """The exact SQL used by the report (filter shown as a ? placeholder)."""
    return {"sql": build_traffic_sql(table, "<your column> LIKE ?")}


@router.get("/{org_slug}/traffic_matrix/debug")
def traffic_matrix_debug(org_slug: str, table: str = DEFAULT_TRAFFIC_TABLE):
    db_file = get_strict_copied_db_path(org_slug)
    if not os.path.exists(db_file):
        return {"success": False, "message": "Database file not found."}
    conn = sqlite3.connect(db_file)
    try:
        t = resolve_traffic_table(conn, table)
        df = pd.read_sql_query(f"SELECT * FROM {t}", conn)
    except Exception as e:
        return {"success": False, "error": str(e)}
    finally:
        conn.close()
    return {
        "table": t, "columns": list(df.columns), "row_count": len(df),
        "years": sorted(df["year"].astype(str).unique().tolist()) if "year" in df else None,
        "metric_category": df["metric_category"].astype(str).unique().tolist() if "metric_category" in df else None,
        "metric_type": df["metric_type"].astype(str).unique().tolist() if "metric_type" in df else None,
        "gender": df["gender"].astype(str).unique().tolist() if "gender" in df else None,
        "sample": df.head(5).to_dict(orient="records"),
    }


@router.get("/{org_slug}/traffic_matrix/columns")
def traffic_matrix_columns(org_slug: str, table: str = DEFAULT_TRAFFIC_TABLE):
    """Columns for the 'Select Filtering Column' dropdown - same as every other table."""
    db_file = get_strict_copied_db_path(org_slug)
    if not os.path.exists(db_file):
        return {"success": False, "columns": []}
    conn = sqlite3.connect(db_file)
    try:
        t = resolve_traffic_table(conn, table)
        return {"success": True, "columns": get_table_columns(conn, t)}
    except Exception as e:
        return {"success": False, "columns": [], "error": str(e)}
    finally:
        conn.close()


@router.get("/{org_slug}/traffic_matrix/html", response_class=HTMLResponse)
def traffic_matrix_html(
    org_slug: str,
    table: str = DEFAULT_TRAFFIC_TABLE,
    column: str = Query(None, description="Selected column name for filtering"),
    value: str = Query(None, description="Typed value to search for within the column"),
):
    db_file = get_strict_copied_db_path(org_slug)
    if not os.path.exists(db_file):
        return "<h3>Database file not found.</h3>"

    conn = None
    try:
        conn = sqlite3.connect(db_file)
        conn.row_factory = sqlite3.Row
        t = resolve_traffic_table(conn, table)
        filter_sql, params = build_filter(conn, t, column, value)

        rows = conn.execute(build_traffic_sql(t, filter_sql), params).fetchall()
        if not rows:
            return _no_data_html(column, value)

        # does the data actually record sex for ACCIDENT rows? (in your table it does not)
        extra = f" AND {filter_sql}" if filter_sql else ""
        accident_by_sex = conn.execute(
            f"SELECT 1 FROM {t} WHERE {CAT}='ACCIDENT' AND {SEX}<>''{extra} LIMIT 1", params
        ).fetchone() is not None
        return render_traffic_matrix(rows, accident_by_sex) + build_check_html(conn, t, filter_sql, params)
    except Exception as e:
        return f"<h3>Error generating traffic report: {html.escape(str(e))}</h3>"
    finally:
        if conn:
            conn.close()


@router.get("/{org_slug}/{table_name}")
def get_copied_table_data(
    org_slug: str,
    table_name: str,
    column: str = Query(None, description="Selected column name for filtering"),
    value: str = Query(None, description="Typed value to search for within the column")
):
    db_file = get_strict_copied_db_path(org_slug)

    if not os.path.exists(db_file):
        return {
            "success": False, 
            "message": f"No copied database exists for '{org_slug}'.", 
            "columns": [], 
            "data": []
        }

    try:
        conn = sqlite3.connect(db_file)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table_name,))
        if not cursor.fetchone():
            conn.close()
            return {
                "success": False, 
                "message": f"Table '{table_name}' not found.", 
                "columns": [], 
                "data": []
            }

        cursor.execute(f"PRAGMA table_info(`{table_name}`)")
        pragma_info = cursor.fetchall()
        columns = [col["name"] for col in pragma_info]

        if not columns:
            conn.close()
            return {"success": False, "message": f"Table has no columns.", "columns": [], "data": []}

        query = f"SELECT * FROM `{table_name}`"
        params = []

        if column and value and column in columns:
            query += f" WHERE `{column}` LIKE ?"
            params.append(f"%{value}%")

        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()

        data = [dict(row) for row in rows]
        return {
            "success": True,
            "columns": columns,
            "data": data,
            "total_records": len(data)
        }
    except Exception as e:
        return {"success": False, "error": str(e), "columns": [], "data": []}