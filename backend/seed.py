import pandas as pd
from pathlib import Path

from database import Base, engine, SessionLocal
from models import Restaurant, Dish


# Dataset folder
DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "twiggy_genie_v1"


def to_bool(value):
    if isinstance(value, bool):
        return value

    return str(value).strip().lower() in ("true", "1", "yes")


def seed_database():
    # Create database tables
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    try:
        # Read CSV files
        restaurants_df = pd.read_csv(DATA_DIR / "restaurants.csv")
        dishes_df = pd.read_csv(DATA_DIR / "dishes.csv")

        # Clear existing restaurant and dish records
        db.query(Dish).delete()
        db.query(Restaurant).delete()

        # Import restaurants
        for _, row in restaurants_df.iterrows():
            restaurant = Restaurant(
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
            )

            db.add(restaurant)

        db.commit()

        # Import dishes
        for _, row in dishes_df.iterrows():
            allergens = row["allergens"]

            if pd.isna(allergens):
                allergens = ""

            dish = Dish(
                id=str(row["id"]),
                restaurant_id=str(row["restaurant_id"]),
                name=row["name"],
                veg_type=row["veg_type"],
                jain_friendly=to_bool(row["jain_friendly"]),
                spice_level=int(row["spice_level"]),
                allergens=str(allergens),
                price=float(row["price"]),
                prep_minutes=int(row["prep_minutes"]),
                rating=float(row["rating"])
            )

            db.add(dish)

        db.commit()

        print("Database seeding completed!")
        print("Restaurants imported:", db.query(Restaurant).count())
        print("Dishes imported:", db.query(Dish).count())

    except Exception as error:
        db.rollback()
        print("Database seeding failed:", error)
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_database()