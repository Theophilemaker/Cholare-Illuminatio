"""one admin

Super Admin and Admin become one role, Admin, with everything. Every person who was Super Admin becomes Admin, so nobody loses access.

Revision ID: 0011
Revises: 0010
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0011"
down_revision: Union[str, Sequence[str], None] = "0010"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

NEW = "Owner and developer of CIMS. Can open and change everything."
OLD = "Developer of CIMS: website, design, texts, AI keys, settings and technical health."
OWNER = "Owner of the system. Holds everything of the Admin and the President, for emergencies."


def swap(a: str, b: str) -> None:
    """Forms name the roles that decide."""
    for t in ("form_defs", "form_entries"):
        op.execute(f"update {t} set steps = replace(steps::text, '\"{a}\"', '\"{b}\"')::jsonb where steps::text like '%\"{a}\"%'")


def upgrade() -> None:
    op.execute(f"update roles set is_full_access = true, position = 0, description = case when description = '{OLD}' then '{NEW}' else description end where code = 'admin'")
    op.execute("insert into user_roles (user_id, role_code) select user_id, 'admin' from user_roles where role_code = 'super_admin' on conflict do nothing")
    swap("super_admin", "admin")
    op.execute("delete from user_roles where role_code = 'super_admin'")
    op.execute("delete from role_permissions where role_code = 'super_admin'")
    op.execute("delete from roles where code = 'super_admin'")
    op.execute("update users set full_name = 'Admin 2' where full_name = 'Super Admin'")


def downgrade() -> None:
    """Two roles again. Every Admin keeps full access as Super Admin, because the old difference between the persons is not stored."""
    op.execute(f"insert into roles (code, name, description, is_full_access, is_leadership, position) select 'super_admin', 'Super Admin', '{OWNER}', true, true, 0 from roles where code = 'admin'")
    op.execute("insert into user_roles (user_id, role_code) select user_id, 'super_admin' from user_roles where role_code = 'admin' on conflict do nothing")
    op.execute(f"update roles set is_full_access = false, position = 1, description = case when description = '{NEW}' then '{OLD}' else description end where code = 'admin'")
    op.execute("update users set full_name = 'Super Admin' where full_name = 'Admin 2'")
