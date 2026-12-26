import pandas as pd
from pathlib import Path

from database import Base, engine, SessionLocal
from models import Restaurant, Dish


DATA_DIR = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "twiggy_genie_v1"
)


def to_bool(value):
    if isinstance(value, bool):
        return value

    return str(value).strip().lower() in (
        "true", "1", "yes"
    )


def seed_database():
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    try:
        restaurant_count = db.query(Restaurant).count()
        dish_count = db.query(Dish).count()

        # Skip seeding if database already contains data
        if restaurant_count > 0 and dish_count > 0:
            print("Database already seeded. Skipping.")
            print("Restaurants:", restaurant_count)
            print("Dishes:", dish_count)
            return

        # Stop if database is only partially populated
        if restaurant_count > 0 or dish_count > 0:
            raise RuntimeError(
                "Database is partially seeded. "
                "Manual repair is required."
            )

        restaurants_df = pd.read_csv(
            DATA_DIR / "restaurants.csv"
        )

        dishes_df = pd.read_csv(
            DATA_DIR / "dishes.csv"
        )

        for _, row in restaurants_df.iterrows():
            db.add(Restaurant(
                id=str(row["id"]),
                name=row["name"],
                city=row["city"],
                cuisine=row["cuisine"],
                description=row["description"],
                lat=float(row["lat"]),
                lng=float(row["lng"]),
                rating=float(row["rating"]),
                open_hours=row["open_hours"],
                is_open=to_bool(row["is_open"]),
                price_band=int(row["price_band"])
            ))

        # Insert restaurants before dishes
        db.flush()

        for _, row in dishes_df.iterrows():
            allergens = row["allergens"]

            if pd.isna(allergens):
                allergens = ""

            db.add(Dish(
                id=str(row["id"]),
                restaurant_id=str(row["restaurant_id"]),
                name=row["name"],
                veg_type=row["veg_type"],
                jain_friendly=to_bool(
                    row["jain_friendly"]
                ),
                spice_level=int(row["spice_level"]),
                allergens=str(allergens),
                price=float(row["price"]),
                prep_minutes=int(row["prep_minutes"]),
                rating=float(row["rating"])
            ))

        db.commit()

        print("Database seeding completed!")
        print(
            "Restaurants imported:",
            db.query(Restaurant).count()
        )
        print(
            "Dishes imported:",
            db.query(Dish).count()
        )

    except Exception as error:
        db.rollback()
        print("Database seeding failed:", error)
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
