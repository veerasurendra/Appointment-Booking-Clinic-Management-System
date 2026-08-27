"""initial schema"""
from alembic import op
import sqlalchemy as sa

revision = "20260821_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    from app.core.database import Base
    import app.models
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)


def downgrade():
    from app.core.database import Base
    import app.models
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)

