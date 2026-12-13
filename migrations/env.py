from alembic import context
from models import Base
config=context.config
connection=config.attributes.get('connection')
if connection is None:
 from config import Config
 from database import engine_for
 engine=engine_for(Config.env().database_url)
 with engine.begin() as connection:
  context.configure(connection=connection,target_metadata=Base.metadata,compare_type=True)
  with context.begin_transaction():context.run_migrations()
else:
 context.configure(connection=connection,target_metadata=Base.metadata,compare_type=True)
 with context.begin_transaction():context.run_migrations()
