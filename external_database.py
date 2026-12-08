"""
Module: external_database.py
Description: FastAPI router handling organization lookups, empty database initialization, 
             and saving strictly filtered query results into persistent organization databases.
"""

from fastapi import APIRouter
import sqlite3
import os
from pydantic import BaseModel
from typing import List, Dict, Any
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

external_router = APIRouter(prefix="/api/external", tags=["External Data"])

MYSQL_DATABASE_URL = "mysql+pymysql://root:1234@localhost:3306/fastapi_login_db"
mysql_engine = create_engine(MYSQL_DATABASE_URL)
MySQLSessionLocal = sessionmaker(
    autocommit=False, autoflush=False, bind=mysql_engine
)

FALLBACK_ORGANIZATIONS = [
    {"name": "Ministry of Justice", "slug": "justice"},
    {"name": "Ministry of Education", "slug": "education"},
    {"name": "Ministry of Health", "slug": "health"},
    {"name": "Ministry of Agriculture", "slug": "agriculture"},
    {"name": "Policy Studies Institute", "slug": "psi"},
    {"name": "UNESCO", "slug": "unesco"}  # <--- Added UNESCO here
]


class SaveFilteredRequest(BaseModel):
    org_slug: str
    table_name: str
    rows: List[Dict[str, Any]]


def get_org_db_file(org_slug: str) -> str:
    """Resolves the dedicated organization database file path accurately without dangerous cross-slug fallback."""
    slug = org_slug.lower().strip()
    db_file = f"external_{slug}.db"
    if os.path.exists(db_file):
        return db_file
    
    # Specific fallback mapping for known ministry slugs including unesco
    slug_mapping = {
        "justice": "external_justice.db",
        "education": "external_education.db",
        "health": "external_health.db",
        "unesco": "external_unesco.db"  # <--- Added unesco mapping
    }
    if slug in slug_mapping and os.path.exists(slug_mapping[slug]):
        return slug_mapping[slug]
        
    return db_file

@external_router.post("/initialize-databases")
def initialize_org_databases():
    """
    Endpoint: POST /api/external/initialize-databases
    Purpose: Creates clean, empty SQLite database files for all organizations 
             without copying any tables.
    """
    try:
        orgs = []
        try:
            session = MySQLSessionLocal()
            query = text("SELECT * FROM organizations")
            result = session.execute(query)
            rows = result.fetchall()
            keys = result.keys()
            session.close()

            for row in rows:
                row_dict = dict(zip(keys, row))
                name = (
                    row_dict.get("name") or 
                    row_dict.get("org_name") or 
                    str(row[1] if len(row) > 1 else row[0])
                )
                slug = (
                    row_dict.get("slug") or 
                    row_dict.get("code") or 
                    str(name).lower().replace("ministry of ", "").replace(" ", "_").strip()
                )
                if name:
                    orgs.append({"name": str(name), "slug": str(slug).lower().strip()})
        except Exception:
            orgs = FALLBACK_ORGANIZATIONS

        if not orgs:
            orgs = FALLBACK_ORGANIZATIONS

        created_count = 0
        for org in orgs:
            org_slug = org["slug"].lower().strip()
            db_file = f"central_{org_slug}_copied.db"

            # Create empty database file if it doesn't exist yet
            if not os.path.exists(db_file):
                conn = sqlite3.connect(db_file)
                conn.close()
            created_count += 1

        return {
            "success": True, 
            "message": f"Successfully initialized empty databases for {created_count} organizations."
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


@external_router.post("/save-filtered")
def save_filtered_data(payload: SaveFilteredRequest):
    """
    Endpoint: POST /api/external/save-filtered
    Purpose: Creates the table and inserts ONLY the currently filtered records 
             into the selected organization's database (`central_{org_slug}_copied.db`).
    """
    try:
        org_slug = payload.org_slug.lower().strip()
        table_name = payload.table_name.strip()
        rows = payload.rows

        if not rows:
            return {"success": True, "message": "No rows provided to save.", "saved_count": 0}

        db_file = f"central_{org_slug}_copied.db"

        conn = sqlite3.connect(db_file)
        cursor = conn.cursor()

        columns = list(rows[0].keys())
        target_table = f"{table_name}_saved" if table_name else f"{org_slug}_filtered_storage"

        # Create table dynamically based on filtered columns
        col_defs = ", ".join([f"`{col}` TEXT" for col in columns])
        cursor.execute(f"CREATE TABLE IF NOT EXISTS `{target_table}` ({col_defs})")

        # Clear previous saved records for this table to ensure clean storage
        cursor.execute(f"DELETE FROM `{target_table}`")

        placeholders = ", ".join(["?" for _ in columns])
        col_names = ", ".join([f"`{col}`" for col in columns])
        insert_query = f"INSERT INTO `{target_table}` ({col_names}) VALUES ({placeholders})"

        saved_count = 0
        for row in rows:
            values = [str(row.get(col)) if row.get(col) is not None else "" for col in columns]
            cursor.execute(insert_query, values)
            saved_count += 1

        conn.commit()
        conn.close()

        return {
            "success": True,
            "message": f"Successfully stored {saved_count} filtered records into '{db_file}' (Table: '{target_table}').",
            "saved_count": saved_count
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


@external_router.get("/organizations")
def get_organizations_lookup():
    """
    Endpoint: GET /api/external/organizations
    Purpose: Fetches all registered organizations/ministries from MySQL Workbench with fallback.
    """
    try:
        session = MySQLSessionLocal()
        query = text("SELECT * FROM organizations")
        result = session.execute(query)
        rows = result.fetchall()
        keys = result.keys()
        session.close()

        orgs = []
        for row in rows:
            row_dict = dict(zip(keys, row))
            name = (
                row_dict.get("name") or 
                row_dict.get("org_name") or 
                row_dict.get("organization_name") or 
                str(row[1] if len(row) > 1 else row[0])
            )
            slug = (
                row_dict.get("slug") or 
                row_dict.get("code") or 
                str(name).lower().replace("ministry of ", "").replace(" ", "_").strip()
            )

            if name:
                orgs.append({"name": str(name), "slug": str(slug).lower().strip()})

        if not orgs:
            return {"success": True, "organizations": FALLBACK_ORGANIZATIONS}

        return {"success": True, "organizations": orgs}

    except Exception as err:
        return {"success": True, "organizations": FALLBACK_ORGANIZATIONS}


@external_router.get("/{org_slug}/tables")
def get_organization_tables(org_slug: str):
    """
    Endpoint: GET /api/external/{org_slug}/tables
    Purpose: Probes the simulation database for raw UI browsing.
    """
    try:
        db_file = get_org_db_file(org_slug)
        if not os.path.exists(db_file):
            return {"success": True, "tables": []}

        conn = sqlite3.connect(db_file)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';")
        result = cursor.fetchall()
        conn.close()

        tables = [row[0] for row in result if row[0]]
        return {"success": True, "tables": tables}
    except Exception as e:
        return {"success": False, "tables": [], "error": str(e)}


@external_router.get("/{org_slug}/{table_slug}")
def get_external_table(org_slug: str, table_slug: str):
    """
    Endpoint: GET /api/external/{org_slug}/{table_slug}
    Purpose: Queries the raw simulation table from its dedicated DB file.
    """
    try:
        db_file = get_org_db_file(org_slug)
        if not os.path.exists(db_file):
            return {"success": False, "error": f"Database file {db_file} not found.", "data": [], "query": f"SELECT * FROM `{table_slug}`"}

        conn = sqlite3.connect(db_file)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute(f"SELECT * FROM `{table_slug}`")
        rows = cursor.fetchall()
        conn.close()

        if not rows:
            return {"success": True, "data": [], "columns": [], "query": f"SELECT * FROM `{table_slug}`"}

        columns = list(rows[0].keys())
        data = [dict(row) for row in rows]
        return {"success": True, "data": data, "columns": columns, "query": f"SELECT * FROM `{table_slug}`"}
    except Exception as e:
        return {"success": False, "error": str(e), "data": [], "query": f"SELECT * FROM `{table_slug}`"}