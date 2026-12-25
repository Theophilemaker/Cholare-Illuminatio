"""python -m app.cli seed      roles, first content and staff accounts (safe to run again)
python -m app.cli new-key   a random value for APP_ENCRYPTION_KEY or CRON_SECRET
python -m app.cli reset EMAIL   a new temporary password, if a leader is locked out"""
import secrets
import sys
from pathlib import Path

from sqlalchemy import select

from . import models as m
from .core.db import SessionLocal
from .core.deps import audit, now
from .core.permissions import ROLES
from .core.security import hash_password
from .services.paper_texts import PAPERS
from .seed_content import SECTIONS, FAQS, FINANCE_CATEGORIES, GREETINGS, PAGES, SLIDES, STAFF


def seed() -> None:
    from .api.routes.people import temporary_password
    with SessionLocal() as db:
        for i, (code, name, full, lead, desc, perms) in enumerate(ROLES):
            if not db.get(m.Role, code):
                db.add(m.Role(code=code, name=name, is_full_access=full, is_leadership=lead, description=desc, position=i,
                              permissions=[m.RolePermission(permission=p) for p in perms]))
        db.flush()
        # The four voices. The mixed families are made by Suivi des membres, with real people.
        voices = {s.name: s for s in db.scalars(select(m.VocalSection))}
        if not voices:
            voices = {name: m.VocalSection(name=name, description=desc, position=i) for i, (name, desc) in enumerate(SECTIONS)}
            db.add_all(voices.values())
        # The five official documents start as proposals. What the leaders wrote is never touched.
        have = set(db.scalars(select(m.Paper.code)))
        db.add_all(m.Paper(code=c, title=t, about=a, sections=[{"title": x, "body": b, "auto": auto} for x, b, auto in parts]) for c, (t, a, parts) in PAPERS.items() if c not in have)
        first_time = not db.scalar(select(m.Page.id).limit(1))
        if first_time:  # content is written once; later edits in the dashboard are never overwritten
            db.add_all(m.HeroSlide(position=i, **s) for i, s in enumerate(SLIDES))
            db.add_all(m.Page(slug=s, title=t, subtitle=sub, body=b) for s, t, sub, b in PAGES)
            db.add_all(m.Faq(question=q, answer=a, position=i) for i, (q, a) in enumerate(FAQS))
            db.add_all(m.GreetingTemplate(style=s, body=b) for s, b in GREETINGS)
        if not db.scalar(select(m.FinanceCategory.id).limit(1)):
            db.add_all(m.FinanceCategory(kind=k, name=n) for k, names in FINANCE_CATEGORIES.items() for n in names)
        db.flush()
        made = []
        for name, email, roles, voice in STAFF:
            if db.scalar(select(m.UserRole.user_id).where(m.UserRole.role_code == roles[0]).limit(1)) and roles[0] != "vocal_leader":
                continue  # this position already has a person
            if db.scalar(select(m.User.id).where(m.User.email == email)) or (voice and (voice not in voices or voices[voice].leader_id)):
                continue
            pw = temporary_password()
            u = m.User(email=email, full_name=name, password_hash=hash_password(pw), must_change_password=True, email_verified_at=now(),
                       membership_status="approved", section_id=voices[voice].id if voice else None, profile=m.MemberProfile(),
                       roles=[m.UserRole(role_code=r, role=db.get(m.Role, r)) for r in [*roles, "member"]])
            db.add(u)
            db.flush()
            if voice:
                voices[voice].leader_id = u.id
            audit(db, None, "account.created", "user", u.id, f"{name} (first setup)")
            made.append((name, email, pw))
        db.commit()
    if made:
        path = Path("staff-accounts.txt")
        lines = [f"{n:<28}{e:<46}{p}" for n, e, p in made]
        older = path.read_text(encoding="utf-8") + "\n" if path.exists() else ""  # never lose passwords from an earlier setup
        path.write_text(older + "CIMS starting accounts. Give each person their line privately, then DELETE this file.\n"
                        "Everyone must choose a new password at the first sign-in.\n\n" + f"{'POSITION':<28}{'SIGN-IN EMAIL':<46}TEMPORARY PASSWORD\n" + "\n".join(lines) + "\n", encoding="utf-8")
        path.chmod(0o600)
        print(f"Created {len(made)} staff accounts. The passwords are in {path.resolve()}")
    else:
        print("Setup is complete. No new staff accounts were needed.")


def reset(email: str) -> None:
    from .api.routes.people import temporary_password
    with SessionLocal() as db:
        u = db.scalar(select(m.User).where(m.User.email == email.lower()))
        if not u:
            sys.exit("No account uses this email.")
        pw = temporary_password()
        u.password_hash, u.must_change_password, u.account_status, u.locked_until = hash_password(pw), True, "active", None
        u.totp_enabled, u.totp_secret_enc = False, None
        audit(db, None, "account.password_reset", "user", u.id, f"{u.full_name}: reset from the command line")
        db.commit()
        print(f"Temporary password for {u.email}: {pw}")


if __name__ == "__main__":
    match sys.argv[1:]:
        case ["seed"]:
            seed()
        case ["new-key"]:
            print(secrets.token_urlsafe(48))
        case ["reset", email]:
            reset(email)
        case _:
            sys.exit(__doc__)
