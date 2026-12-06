"""Allow short free-text answers in the weekly check-in."""
from alembic import op
import sqlalchemy as sa

revision = 'w6x7y8z9a0b1'
down_revision = 'v5w6x7y8z9a0'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('weekly_checkin_responses', sa.Column('answer', sa.String(120), nullable=True))


def downgrade():
    op.drop_column('weekly_checkin_responses', 'answer')
