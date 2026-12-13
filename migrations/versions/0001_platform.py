"""Initial multi-user relational schema; legacy table names are not modified."""
from alembic import op
from migrations.schema_v1 import Base
revision='0001_platform'
down_revision=None
branch_labels=None
depends_on=None

def upgrade():
 bind=op.get_bind();Base.metadata.create_all(bind)

def downgrade():
 raise RuntimeError('Destructive downgrades disabled. Restore a verified backup instead.')
