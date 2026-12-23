"""The list of permissions and the starting roles. Roles can be edited later in the dashboard."""

PERMISSIONS: dict[str, str] = {
    "content.manage": "Edit website design, logo, banner, pages and news",
    "media.manage": "Upload, edit and delete pictures",
    "events.manage": "Create and edit rehearsals and events",
    "attendance.manage": "Record attendance for every family",
    "music.manage": "Manage songs and videos",
    "members.view": "See members and applicants",
    "members.manage": "Approve members, assign families and suspend accounts",
    "families.manage": "Edit choir families and their leaders",
    "users.manage": "Create staff accounts, assign roles and reset passwords",
    "roles.manage": "Change what each role can do",
    "submissions.manage": "Read and answer contact messages",
    "alumni.manage": "Approve and edit alumni records",
    "birthdays.manage": "See all birthdays and manage greetings",
    "ai.use": "Use the AI writing assistants",
    "ai.configure": "Add AI keys, choose models and set limits",
    "reports.view": "See reports and export data",
    "settings.manage": "Change security and system settings",
    "audit.view": "See the activity log and undo changes",
}

# code, name, full access, leadership, description, permissions
ROLES = [
    ("super_admin", "Super Admin", True, True, "Technical owner of the system. Full control.", []),
    ("admin", "Admin", True, True, "Full control, equal to the President.", []),
    ("president", "President", True, True, "Full control, equal to the Admin.", []),
    ("vice_president", "Vice President", False, True, "Oversees members, activities and reports.",
     ["content.manage", "media.manage", "events.manage", "attendance.manage", "members.view", "members.manage",
      "families.manage", "submissions.manage", "alumni.manage", "birthdays.manage", "ai.use", "reports.view"]),
    ("maestro", "Maestro", False, True, "Leads music, rehearsals and attendance.",
     ["events.manage", "attendance.manage", "music.manage", "media.manage", "members.view", "families.manage", "ai.use",
      "reports.view"]),
    ("secretary", "Secretary", False, True, "Keeps records, news and correspondence.",
     ["content.manage", "media.manage", "events.manage", "attendance.manage", "members.view", "members.manage",
      "submissions.manage", "alumni.manage", "birthdays.manage", "ai.use", "reports.view"]),
    ("treasurer", "Treasurer", False, True, "Finance officer. The finance module arrives in Phase 4.",
     ["members.view", "reports.view", "ai.use"]),
    ("family_leader", "Choir Family Leader", False, True, "Records attendance for their own family.", []),
    ("member", "Choir Member", False, False, "Approved member of the choir.", []),
    ("alumni", "Alumni", False, False, "Former member with alumni access only.", []),
]
