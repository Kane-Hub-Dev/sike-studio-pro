"""Store workspace uploads separately from immutable original sources."""
from alembic import op
import sqlalchemy as sa
revision='0004_workspace_uploads'
down_revision='0003_agenda_reminders'
branch_labels=None
depends_on=None

def upgrade():
 op.create_table('workspace_uploads',
  sa.Column('id',sa.String(64),primary_key=True),
  sa.Column('user_id',sa.String(64),sa.ForeignKey('platform_users.id'),nullable=False),
  sa.Column('project_id',sa.String(64),sa.ForeignKey('user_projects.id'),nullable=True),
  sa.Column('filename',sa.String(180),nullable=False),sa.Column('media_type',sa.String(80),nullable=False),
  sa.Column('size',sa.Integer,nullable=False),sa.Column('sha256',sa.String(64),nullable=False),
  sa.Column('content',sa.LargeBinary,nullable=False),sa.Column('request_key',sa.String(80),nullable=False),
  sa.Column('created',sa.Float,nullable=False),sa.UniqueConstraint('user_id','request_key',name='uq_workspace_upload_request'))
 op.create_index('ix_workspace_uploads_user_id','workspace_uploads',['user_id'])
 bind=op.get_bind()
 if bind.dialect.name=='postgresql':
  bind.execute(sa.text('ALTER TABLE workspace_uploads ENABLE ROW LEVEL SECURITY'))
  for role in ('anon','authenticated'):
   if bind.execute(sa.text('SELECT 1 FROM pg_roles WHERE rolname=:r'),{'r':role}).first():
    bind.execute(sa.text(f'REVOKE ALL ON TABLE workspace_uploads FROM "{role}"'))
def downgrade():raise RuntimeError('Destructive downgrades disabled. Restore a verified backup instead.')
