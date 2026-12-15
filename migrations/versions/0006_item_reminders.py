"""Task scheduling and durable item-reminder deduplication history."""
from alembic import op
import sqlalchemy as sa
revision='0006_item_reminders'
down_revision='0005_scheduler_runs'
branch_labels=None
depends_on=None

def upgrade():
 op.add_column('user_tasks',sa.Column('scheduled_at',sa.String(16),nullable=False,server_default=''))
 op.add_column('user_tasks',sa.Column('deadline',sa.String(16),nullable=False,server_default=''))
 op.add_column('user_tasks',sa.Column('reminder_minutes',sa.Integer,nullable=False,server_default='30'))
 op.create_table('item_reminder_history',
  sa.Column('id',sa.String(64),primary_key=True),
  sa.Column('user_id',sa.String(64),sa.ForeignKey('platform_users.id'),nullable=False),
  sa.Column('item_type',sa.String(12),nullable=False),sa.Column('item_id',sa.String(64),nullable=False),
  sa.Column('event_type',sa.String(12),nullable=False),sa.Column('event_at',sa.String(16),nullable=False),
  sa.Column('reminder_minutes',sa.Integer,nullable=False),
  sa.Column('notification_id',sa.String(64),sa.ForeignKey('notifications.id'),nullable=False),
  sa.Column('delivery_id',sa.String(64),sa.ForeignKey('mail_outbox.id'),nullable=False,unique=True),
  sa.Column('cancelled',sa.Boolean,nullable=False,server_default=sa.false()),
  sa.Column('created',sa.Float,nullable=False))
 op.create_index('ix_item_reminder_history_user_id','item_reminder_history',['user_id'])
 bind=op.get_bind()
 if bind.dialect.name=='postgresql':
  bind.execute(sa.text('ALTER TABLE item_reminder_history ENABLE ROW LEVEL SECURITY'))
  for role in ('anon','authenticated'):
   if bind.execute(sa.text('SELECT 1 FROM pg_roles WHERE rolname=:r'),{'r':role}).first():
    bind.execute(sa.text(f'REVOKE ALL ON TABLE item_reminder_history FROM "{role}"'))

def downgrade():raise RuntimeError('Destructive downgrades disabled. Restore a verified backup instead.')
