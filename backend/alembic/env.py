from alembic import context
from sqlalchemy import create_engine, pool

import app.models  # noqa: F401  registers every table
from app.core.config import get_settings
from app.core.db import Base

url = get_settings().database_url_direct
if context.is_offline_mode():
    context.configure(url=url, target_metadata=Base.metadata, literal_binds=True, dialect_opts={"paramstyle": "named"})
    with context.begin_transaction():
        context.run_migrations()
else:
    with create_engine(url, poolclass=pool.NullPool).connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata)
        with context.begin_transaction():
            context.run_migrations()
