"""Store abuse reports submitted through the site-wide report form."""
from alembic import op
import sqlalchemy as sa

revision = 'v5w6x7y8z9a0'
down_revision = 'u4v5w6x7y8z9'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'site_abuse_reports',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('message', sa.Text(), nullable=False),
        sa.Column('page_path', sa.String(255), nullable=False),
        sa.Column('reporter_id', sa.Integer(), nullable=True),
        sa.Column('reporter_username', sa.String(64), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('email_sent_at', sa.DateTime(), nullable=True),
    )
    op.create_index('ix_site_abuse_reports_created_at', 'site_abuse_reports', ['created_at'])


def downgrade():
    op.drop_index('ix_site_abuse_reports_created_at', table_name='site_abuse_reports')
    op.drop_table('site_abuse_reports')
