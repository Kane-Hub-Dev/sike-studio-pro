"""Separate reminder preferences and retain new delivery-attempt history."""
from alembic import op
import sqlalchemy as sa
revision='0008_notification_preferences_history'
down_revision='0007_reminder_leases'
branch_labels=None
depends_on=None

def upgrade():
 # Alembic creates a VARCHAR(32) version column; widen it before stamping
 # this revision without changing the already-published revision identifier.
 if op.get_bind().dialect.name=='postgresql':
  op.execute('ALTER TABLE alembic_version ALTER COLUMN version_num TYPE VARCHAR(64)')
 op.add_column('mail_outbox',sa.Column('lease_token',sa.String(64),nullable=True))
 op.add_column('mail_outbox',sa.Column('lease_until',sa.Float,nullable=True))
 for name in ('upload_in_app','daily_in_app','agenda_email','task_email'):
  op.add_column('notification_preferences',sa.Column(name,sa.Boolean,nullable=False,server_default=sa.true()))
 op.execute('UPDATE notification_preferences SET agenda_email=item_email, task_email=item_email')
 op.create_table('delivery_attempts',
  sa.Column('id',sa.String(64),primary_key=True),
  sa.Column('delivery_id',sa.String(64),nullable=False,index=True),
  sa.Column('started',sa.Float,nullable=False),sa.Column('finished',sa.Float,nullable=True),
  sa.Column('status',sa.String(32),nullable=False),sa.Column('backend',sa.String(20),nullable=False),
  sa.Column('attempt_number',sa.Integer,nullable=True))
 bind=op.get_bind()
 if bind.dialect.name=='postgresql':
  bind.execute(sa.text('ALTER TABLE delivery_attempts ENABLE ROW LEVEL SECURITY'))
  for role in ('anon','authenticated'):
   if bind.execute(sa.text('SELECT 1 FROM pg_roles WHERE rolname=:r'),{'r':role}).first():
    bind.execute(sa.text(f'REVOKE ALL ON TABLE delivery_attempts FROM "{role}"'))
def downgrade():raise RuntimeError('Destructive downgrades disabled. Restore a verified backup instead.')
