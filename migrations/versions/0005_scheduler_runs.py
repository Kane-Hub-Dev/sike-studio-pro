"""Record scheduler invocations without changing existing reminders."""
from alembic import op
import sqlalchemy as sa
revision='0005_scheduler_runs'
down_revision='0004_workspace_uploads'
branch_labels=None
depends_on=None

def upgrade():
 op.create_table('scheduler_runs',
  sa.Column('id',sa.String(64),primary_key=True),
  sa.Column('job',sa.String(40),nullable=False),
  sa.Column('started',sa.Float,nullable=False),
  sa.Column('finished',sa.Float,nullable=True),
  sa.Column('status',sa.String(20),nullable=False))
 op.create_index('ix_scheduler_runs_started','scheduler_runs',['started'])
 bind=op.get_bind()
 if bind.dialect.name=='postgresql':
  bind.execute(sa.text('ALTER TABLE scheduler_runs ENABLE ROW LEVEL SECURITY'))
  for role in ('anon','authenticated'):
   if bind.execute(sa.text('SELECT 1 FROM pg_roles WHERE rolname=:r'),{'r':role}).first():
    bind.execute(sa.text(f'REVOKE ALL ON TABLE scheduler_runs FROM "{role}"'))

def downgrade():raise RuntimeError('Destructive downgrades disabled. Restore a verified backup instead.')
