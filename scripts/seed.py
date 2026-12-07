"""Explicit, isolated test-data account; never seeds real user organizations."""

import getpass
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

root = Path(__file__).resolve().parent.parent
os.chdir(root)
sys.path.insert(0, str(root))
load_dotenv(root / ".env")
from backend.db import Base, Business, Organization, Session, User, engine  # noqa: E402
from backend.discovery import identity  # noqa: E402
from backend.security import hash_password  # noqa: E402


def main():
    email = input("TEST hesabı e-posta: ").strip().lower()
    password = getpass.getpass("TEST hesabı parolası (en az 12 karakter): ")
    if len(password) < 12 or "@" not in email:
        raise ValueError("Geçersiz test hesabı bilgisi")
    Base.metadata.create_all(engine)
    with Session() as db:
        org = Organization(name="TEST VERİSİ • Eğitim Ajansı", settings={})
        db.add(org)
        db.flush()
        db.add(User(org_id=org.id, email=email, password=hash_password(password)))
        for index, category in enumerate(["Restoran", "Güzellik merkezi", "Oto servisi"]):
            data = {
                "name": f"TEST VERİSİ • Örnek {category}",
                "address": "GERÇEK İŞLETME DEĞİLDİR",
                "website_status": "absent" if index == 0 else "unknown",
                "source": "synthetic-test-fixture",
                "verification": "TEST VERİSİ",
                "email": f"test{index}@example.invalid",
            }
            db.add(Business(org_id=org.id, name=data["name"], category=category, identity=identity(data), data=data))
        db.commit()
    print("Ayrı TEST VERİSİ organizasyonu oluşturuldu. Gerçek müşteri verisi yok.")


if __name__ == "__main__":
    main()
