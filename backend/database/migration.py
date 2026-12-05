import logging
from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine
from backend.database.session import Base

logger = logging.getLogger("skill_lens.migration")

def get_sqlite_type(column) -> str:
    type_name = type(column.type).__name__.upper()
    if "INT" in type_name:
        return "INTEGER"
    elif "FLOAT" in type_name or "NUMERIC" in type_name or "DECIMAL" in type_name:
        return "REAL"
    elif "BOOL" in type_name:
        return "INTEGER"
    else:
        return "TEXT"

def auto_migrate_sqlite(engine: Engine):
    """
    Safely inspects existing SQLite tables against SQLAlchemy models.
    Executes ALTER TABLE ADD COLUMN for any missing columns without dropping existing data.
    Backfills missing foreign key references for multi-tenant candidate/job features.
    """
    inspector = inspect(engine)
    existing_tables = inspector.get_table_names()

    with engine.begin() as conn:
        for table_name, table in Base.metadata.tables.items():
            if table_name not in existing_tables:
                continue

            # Fetch current column names in SQLite
            columns_info = conn.execute(text(f"PRAGMA table_info({table_name});")).fetchall()
            db_column_names = {row[1] for row in columns_info}

            for column in table.columns:
                if column.name not in db_column_names:
                    col_type = get_sqlite_type(column)
                    alter_stmt = f"ALTER TABLE {table_name} ADD COLUMN {column.name} {col_type}"
                    logger.info(f"Auto-migrating SQLite table '{table_name}': {alter_stmt}")
                    conn.execute(text(alter_stmt))

        # Data Backfilling for Candidates
        conn.execute(text("""
            UPDATE candidates 
            SET user_id = (SELECT users.id FROM users WHERE users.email = candidates.email)
            WHERE candidates.user_id IS NULL AND candidates.email IN (SELECT email FROM users);
        """))

        # Explicit fallback mappings for demo candidates if emails differ
        conn.execute(text("UPDATE candidates SET user_id = 'user_cand_alex' WHERE id = 'cand_01_alex' AND user_id IS NULL;"))
        conn.execute(text("UPDATE candidates SET user_id = 'user_cand_sophia' WHERE id = 'cand_02_sophia' AND user_id IS NULL;"))
        conn.execute(text("UPDATE candidates SET user_id = 'user_cand_marcus' WHERE id = 'cand_03_marcus' AND user_id IS NULL;"))

        # Data Backfilling for Jobs
        conn.execute(text("UPDATE jobs SET company_id = 'comp_techcorp' WHERE company_id IS NULL AND id IN ('job_senior_ml_eng', 'job_fullstack_lead');"))
        conn.execute(text("UPDATE jobs SET company_id = 'comp_cloudnative' WHERE company_id IS NULL AND id = 'job_cloud_devops_eng';"))
        conn.execute(text("UPDATE jobs SET company_id = 'comp_techcorp' WHERE company_id IS NULL;"))
        conn.execute(text("UPDATE jobs SET created_by_recruiter_id = 'rec_user_rec_sarah' WHERE created_by_recruiter_id IS NULL;"))
        conn.execute(text("UPDATE jobs SET location = 'Remote / San Francisco' WHERE id = 'job_senior_ml_eng' AND location IS NULL;"))
        conn.execute(text("UPDATE jobs SET location = 'New York, NY' WHERE id = 'job_fullstack_lead' AND location IS NULL;"))
        conn.execute(text("UPDATE jobs SET location = 'Austin, TX / Remote' WHERE id = 'job_cloud_devops_eng' AND location IS NULL;"))
        conn.execute(text("UPDATE jobs SET location = 'Remote' WHERE location IS NULL;"))
        conn.execute(text("UPDATE jobs SET employment_type = 'Full-time' WHERE employment_type IS NULL;"))
        conn.execute(text("UPDATE jobs SET status = 'ACTIVE' WHERE status IS NULL;"))
        conn.execute(text("UPDATE jobs SET experience_years = 2.0 WHERE experience_years IS NULL;"))
        conn.execute(text("UPDATE jobs SET salary_range = '$150,000 - $220,000' WHERE salary_range IS NULL;"))
