"""Keep only login status with feedback, and store optional contact explicitly.

Revision ID: u4v5w6x7y8z9
Revises: t3u4v5w6x7y8
"""
from alembic import op
import sqlalchemy as sa

revision = 'u4v5w6x7y8z9'
down_revision = 't3u4v5w6x7y8'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('users') as batch_op:
        batch_op.add_column(sa.Column('last_visit_purpose_survey_at', sa.DateTime(), nullable=True))

    with op.batch_alter_table('visit_purpose_survey_events') as batch_op:
        batch_op.add_column(sa.Column('is_logged_in', sa.Boolean(), nullable=True))
    op.execute(sa.text(
        "UPDATE visit_purpose_survey_events SET is_logged_in = "
        "CASE WHEN audience = 'visitor' THEN 0 ELSE 1 END"
    ))
    op.execute(sa.text(
        "UPDATE users SET last_visit_purpose_survey_at = "
        "(SELECT MAX(created_at) FROM visit_purpose_survey_events "
        "WHERE user_id = users.id)"
    ))
    op.drop_index('ix_visit_purpose_survey_events_user_id', table_name='visit_purpose_survey_events')
    op.drop_index('ix_visit_purpose_survey_events_visitor_token', table_name='visit_purpose_survey_events')
    with op.batch_alter_table('visit_purpose_survey_events') as batch_op:
        batch_op.drop_column('user_id')
        batch_op.drop_column('visitor_token')
        batch_op.create_index('ix_visit_purpose_survey_events_is_logged_in', ['is_logged_in'])

    for table in ('post_page_feedback', 'onboarding_feedback', 'experience_feedback'):
        with op.batch_alter_table(table) as batch_op:
            batch_op.add_column(sa.Column('is_logged_in', sa.Boolean(), nullable=True))
            batch_op.create_index(f'ix_{table}_is_logged_in', ['is_logged_in'])

    op.create_table(
        'general_feedback',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('category', sa.String(length=32), nullable=False),
        sa.Column('feedback_type', sa.String(length=32), nullable=False),
        sa.Column('message', sa.Text(), nullable=False),
        sa.Column('allow_follow_up', sa.Boolean(), nullable=False),
        sa.Column('follow_up_contact', sa.String(length=254), nullable=True),
        sa.Column('is_logged_in', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
    )
    op.create_index('ix_general_feedback_is_logged_in', 'general_feedback', ['is_logged_in'])
    op.create_index('ix_general_feedback_created_at', 'general_feedback', ['created_at'])
    op.drop_index('ix_auth_funnel_events_user_id', table_name='auth_funnel_events')
    with op.batch_alter_table('auth_funnel_events') as batch_op:
        batch_op.add_column(sa.Column('is_logged_in', sa.Boolean(), nullable=True))
    op.execute(sa.text(
        'UPDATE auth_funnel_events SET is_logged_in = '
        'CASE WHEN user_id IS NULL THEN 0 ELSE 1 END'
    ))
    with op.batch_alter_table('auth_funnel_events') as batch_op:
        batch_op.drop_column('user_id')
        batch_op.create_index('ix_auth_funnel_events_is_logged_in', ['is_logged_in'])


def downgrade():
    with op.batch_alter_table('auth_funnel_events') as batch_op:
        batch_op.drop_index('ix_auth_funnel_events_is_logged_in')
        batch_op.drop_column('is_logged_in')
        batch_op.add_column(sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=True))
        batch_op.create_index('ix_auth_funnel_events_user_id', ['user_id'])
    op.drop_table('general_feedback')
    for table in ('experience_feedback', 'onboarding_feedback', 'post_page_feedback'):
        with op.batch_alter_table(table) as batch_op:
            batch_op.drop_index(f'ix_{table}_is_logged_in')
            batch_op.drop_column('is_logged_in')
    with op.batch_alter_table('visit_purpose_survey_events') as batch_op:
        batch_op.drop_index('ix_visit_purpose_survey_events_is_logged_in')
        batch_op.drop_column('is_logged_in')
        batch_op.add_column(sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=True))
        batch_op.add_column(sa.Column('visitor_token', sa.String(length=64), nullable=True))
        batch_op.create_index('ix_visit_purpose_survey_events_user_id', ['user_id'])
        batch_op.create_index('ix_visit_purpose_survey_events_visitor_token', ['visitor_token'])
    with op.batch_alter_table('users') as batch_op:
        batch_op.drop_column('last_visit_purpose_survey_at')
