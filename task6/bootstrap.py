"""Initialize only the separate Task 6 database and verify the intended grants."""
import os
from psycopg import sql
from app.database import Base, engine
from app.models import User, GenerationJob

if engine.url.database != "task6" or engine.url.host != "postgres":
    raise RuntimeError("Expected the isolated Task 6 database")

with engine.begin() as db:
    Base.metadata.create_all(db)
    db.exec_driver_sql("REVOKE CREATE ON SCHEMA public FROM PUBLIC")
    db.exec_driver_sql("REVOKE TEMP ON DATABASE task6 FROM PUBLIC")
    db.exec_driver_sql("""
        INSERT INTO users (id,email,credits_available,credits_reserved,credits_spent)
        VALUES (1,'one@example.invalid',100,0,0),(2,'two@example.invalid',100,0,0)
        ON CONFLICT (id) DO NOTHING
    """)
    for role, variable in [("t6_api","API_PASSWORD"), ("t6_worker","WORKER_PASSWORD")]:
        if not db.exec_driver_sql("SELECT 1 FROM pg_roles WHERE rolname=%s", (role,)).scalar():
            statement = sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(
                sql.Identifier(role), sql.Literal(os.environ[variable]))
            db.connection.driver_connection.execute(statement)
        db.exec_driver_sql(f"GRANT USAGE ON SCHEMA public TO {role}")
        db.exec_driver_sql(f"GRANT SELECT ON users, generation_jobs TO {role}")
        db.exec_driver_sql(f"GRANT UPDATE (credits_available,credits_reserved,credits_spent) ON users TO {role}")
    db.exec_driver_sql("GRANT INSERT, UPDATE (rq_job_id, updated_at) ON generation_jobs TO t6_api")
    db.exec_driver_sql("""GRANT UPDATE (status, attempt_count, result_url, error_message, updated_at)
                          ON generation_jobs TO t6_worker""")
    for role in ("t6_api","t6_worker"):
        row = db.exec_driver_sql("""
            SELECT rolsuper, rolcreatedb, rolcreaterole, rolbypassrls,
                   has_schema_privilege(rolname,'public','CREATE'),
                   has_table_privilege(rolname,'users','DELETE'),
                   has_table_privilege(rolname,'generation_jobs','DELETE'),
                   has_table_privilege(rolname,'generation_jobs','INSERT'),
                   has_column_privilege(rolname,'generation_jobs','status','UPDATE'),
                   has_column_privilege(rolname,'generation_jobs','user_id','UPDATE'),
                   has_column_privilege(rolname,'users','email','UPDATE')
            FROM pg_roles WHERE rolname=%s""", (role,)).one()
        expected = (False,)*7 + (role == 't6_api',role == 't6_worker',False,False)
        if tuple(row) != expected:
            raise RuntimeError("Unexpected Task 6 database permissions")
        print(role, "super/create_db/create_role/bypass_rls/schema_create/delete_users/delete_jobs/"
              "insert_jobs/update_status/update_owner/update_email", *row)
