"""FoundStack initial schema with PostgreSQL pgvector and RLS policies.

Revision ID: 0001_initial
Revises:
Create Date: 2026-10-26 22:00:00
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from app.core.database import Base
import app.models.entities  # noqa: F401

revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

RLS_TABLES = [
    "startups",
    "startup_members",
    "agent_configs",
    "founder_requests",
    "agent_runs",
    "documents",
    "document_chunks",
    "memories",
    "conflicts",
    "meetings",
    "meeting_participants",
    "meeting_events",
    "decisions",
    "tasks",
    "audit_logs",
    "evaluation_runs",
]


def upgrade() -> None:
    bind = op.get_bind()
    dialect_name = bind.dialect.name

    if dialect_name == "postgresql":
        op.execute(sa.text("CREATE EXTENSION IF NOT EXISTS vector"))

    Base.metadata.create_all(bind=bind)

    if dialect_name == "postgresql":
        for table in RLS_TABLES:
            op.execute(sa.text(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY"))
            op.execute(
                sa.text(
                    f"""
                    DO $$
                    BEGIN
                        IF NOT EXISTS (
                            SELECT 1 FROM pg_policies
                            WHERE tablename = '{table}' AND policyname = 'tenant_isolation_{table}'
                        ) THEN
                            CREATE POLICY tenant_isolation_{table} ON {table}
                            USING (
                                current_setting('app.current_org_id', true) IS NULL
                                OR current_setting('app.current_org_id', true) = ''
                                OR organization_id = current_setting('app.current_org_id', true)
                            );
                        END IF;
                    END
                    $$;
                    """
                )
            )


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
