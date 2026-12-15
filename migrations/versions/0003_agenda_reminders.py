"""Add independent agenda and daily reminder records without touching originals."""
from alembic import op
import sqlalchemy as sa

revision = '0003_agenda_reminders'
down_revision = '0002_vault_guards'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('agenda_items',
        sa.Column('id',sa.String(64),primary_key=True),
        sa.Column('user_id',sa.String(64),sa.ForeignKey('platform_users.id'),nullable=False),
        sa.Column('title',sa.String(300),nullable=False),
        sa.Column('description',sa.Text,nullable=False),
        sa.Column('scheduled_at',sa.String(16),nullable=False),
        sa.Column('deadline',sa.String(16),nullable=False),
        sa.Column('priority',sa.String(20),nullable=False),
        sa.Column('status',sa.String(20),nullable=False),
        sa.Column('project_id',sa.String(64),sa.ForeignKey('user_projects.id'),nullable=True),
        sa.Column('notes',sa.Text,nullable=False),
        sa.Column('reminder_minutes',sa.Integer,nullable=False),
        sa.Column('created',sa.Float,nullable=False),sa.Column('updated',sa.Float,nullable=False))
    op.create_index('ix_agenda_items_user_id','agenda_items',['user_id'])
    op.create_table('daily_reminders',sa.Column('day',sa.String(10),primary_key=True),
        sa.Column('delivery_id',sa.String(64),sa.ForeignKey('mail_outbox.id'),nullable=False,unique=True),
        sa.Column('created',sa.Float,nullable=False))
    bind=op.get_bind()
    if bind.dialect.name == 'postgresql':
        for table in ('agenda_items','daily_reminders'):
            bind.execute(sa.text(f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY'))
            for role in ('anon','authenticated'):
                if bind.execute(sa.text('SELECT 1 FROM pg_roles WHERE rolname=:r'),{'r':role}).first():
                    bind.execute(sa.text(f'REVOKE ALL ON TABLE "{table}" FROM "{role}"'))


def downgrade():
    raise RuntimeError('Destructive downgrades disabled. Restore a verified backup instead.')
