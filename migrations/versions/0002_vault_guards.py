"""Database-level immutable vault and PostgreSQL API-role lockdown."""
from alembic import op
from sqlalchemy import text,inspect
from models import Base
revision='0002_vault_guards'
down_revision='0001_platform'
branch_labels=None
depends_on=None

def upgrade():
 bind=op.get_bind()
 if bind.dialect.name=='sqlite':
  for table in ['original_documents','original_blocks']:
   for operation in ['UPDATE','DELETE']:
    bind.execute(text(f"CREATE TRIGGER IF NOT EXISTS protect_{table}_{operation.lower()} BEFORE {operation} ON {table} BEGIN SELECT RAISE(ABORT, 'SIKE ORIGINAL SOURCE VAULT is immutable'); END"))
 else:
  bind.execute(text("CREATE OR REPLACE FUNCTION sike_reject_vault_changes() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'SIKE ORIGINAL SOURCE VAULT is immutable'; END; $$"))
  for table in ['original_documents','original_blocks']:
   bind.execute(text(f'CREATE TRIGGER protect_{table} BEFORE UPDATE OR DELETE OR TRUNCATE ON {table} FOR EACH STATEMENT EXECUTE FUNCTION sike_reject_vault_changes()'))
  tables=[name for name in Base.metadata.tables if inspect(bind).has_table(name)]
  # Supabase REST roles get no direct table access. FastAPI alone is the authorization boundary.
  for role in ['anon','authenticated']:
   if bind.execute(text('SELECT 1 FROM pg_roles WHERE rolname=:r'),{'r':role}).first():
    for table in tables:
     bind.execute(text(f'REVOKE ALL ON TABLE "{table}" FROM "{role}"'))
  for table in tables:
   bind.execute(text(f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY'))

def downgrade():raise RuntimeError('Vault guards cannot be removed by application migration.')
