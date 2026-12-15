"""Add short-lived worker leases for item email deliveries."""
from alembic import op
import sqlalchemy as sa
revision='0007_reminder_leases'
down_revision='0006_item_reminders'
branch_labels=None
depends_on=None

def upgrade():
 if op.get_bind().dialect.name=='sqlite':
  op.execute('ALTER TABLE notifications ADD COLUMN delivery_id VARCHAR(64) REFERENCES mail_outbox(id)')
 else:
  op.add_column('notifications',sa.Column('delivery_id',sa.String(64),sa.ForeignKey('mail_outbox.id'),nullable=True))
 op.add_column('mail_outbox',sa.Column('processed_backend',sa.String(20),nullable=True))
 op.add_column('item_reminder_history',sa.Column('lease_token',sa.String(64),nullable=True))
 op.add_column('item_reminder_history',sa.Column('lease_until',sa.Float,nullable=True))
 op.create_table('notification_preferences',sa.Column('user_id',sa.String(64),sa.ForeignKey('platform_users.id'),primary_key=True),sa.Column('item_email',sa.Boolean,nullable=False,server_default=sa.true()))
 bind=op.get_bind()
 # Only never-attempted messages can safely change their payload. Attempted
 # old admin messages stay untouched and require manual review.
 bind.execute(sa.text("UPDATE mail_outbox SET recipient='sike.studiohub@gmail.com' WHERE sent = false AND attempts = 0 AND id IN (SELECT h.delivery_id FROM item_reminder_history h JOIN platform_users u ON u.id=h.user_id WHERE u.role='admin')"))
 if bind.dialect.name=='postgresql':
  bind.execute(sa.text('ALTER TABLE notification_preferences ENABLE ROW LEVEL SECURITY'))
  for role in ('anon','authenticated'):
   if bind.execute(sa.text('SELECT 1 FROM pg_roles WHERE rolname=:r'),{'r':role}).first():
    bind.execute(sa.text(f'REVOKE ALL ON TABLE notification_preferences FROM "{role}"'))

def downgrade():raise RuntimeError('Destructive downgrades disabled. Restore a verified backup instead.')
