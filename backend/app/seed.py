from .database import Base, SessionLocal, engine
from .models import HCP


def run():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(HCP).count():
            return
        db.add_all(
            [
                HCP(
                    name="Dr. Ananya Mehta",
                    specialty="Cardiologist",
                    institution="Apollo Heart Institute",
                    tier="A",
                    territory="Mumbai Central",
                    preference="Prefers concise trial data and digital leave-behinds",
                ),
                HCP(
                    name="Dr. Rohan Iyer",
                    specialty="Endocrinologist",
                    institution="City Diabetes Centre",
                    tier="B",
                    territory="Pune West",
                    preference="Responds well to patient adherence data",
                ),
                HCP(
                    name="Dr. Sara Khan",
                    specialty="Nephrologist",
                    institution="Lakeside Medical College",
                    tier="A",
                    territory="Bengaluru North",
                    preference="Asks detailed safety and renal subgroup questions",
                ),
            ]
        )
        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    run()
