""" Alembic environment configuration for PayFlow Intelligence. """

import os
import sys
import importlib.util
from logging.config import fileConfig

# Get the directory where this env.py lives
current_dir = os.path.dirname(os.path.abspath(__file__))
# From C:\...\backend\migrations\ , go up to C:\...\backend\
backend_dir = os.path.dirname(current_dir)

# Add backend directory to path
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

# Add app directory to path
app_dir = os.path.join(backend_dir, 'app')
if app_dir not in sys.path:
    sys.path.insert(0, app_dir)

from sqlalchemy import engine_from_config
from sqlalchemy import pool

# Import our SQLAlchemy models directly from the file path
# Construct the path to models.py
models_path = os.path.join(backend_dir, 'app', 'db', 'models.py')
spec = importlib.util.spec_from_file_location("app.db.models", models_path)
models_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(models_module)

# Use the Base metadata for Alembic operations
target_metadata = models_module.Base.metadata

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = fileConfig(__file__)

# add your model's MetaData object here
# for 'autogenerate' support
target_metadata = models_module.Base.metadata

def run_migrations_offline():
    """Run migrations in 'offline' mode."""
    url = config.get_main_option("sqlalchemy.url")
    
    context = alembic.context
    context.configure(url=url, target_metadata=target_metadata, literal_beta=True)
    
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    """Run migrations in 'online' mode."""
    configuration = config.get_section(config.config_ini_section)
    
    # Override with our database URL
    if "sqlalchemy.url" not in configuration:
        configuration["sqlalchemy.url"] = "postgresql://payflow:payflow@localhost:5432/payflow"
    
    connectable = engine_from_config(
        configuration, prefix="sqlalchemy.", poolclass=pool.NullPool
    )
    
    with connectable.connect() as connection:
        context.configure(
            connection=connection, target_metadata=target_metadata
        )
    
        with context.begin_transaction():
            context.run_migrations()


if __name__ == "__main__":
    from alembic import command
    from alembic.config import Config
    
    alembic_cfg = Config("alembic.ini")
    
    # Get the database URL from command line or env
    import os
    db_url = os.getenv("DATABASE_URL", "postgresql://payflow:payflow@localhost:5432/payflow")
    
    # Set the URL in the config
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)
    
    # upgrade head
    command.upgrade(alembic_cfg, "head")