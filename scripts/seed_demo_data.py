from app import create_app
from app.seed import seed_all


if __name__ == "__main__":
    application = create_app()
    with application.app_context():
        created = seed_all()
        print("Seeded demo data." if created else "Demo data already present.")
