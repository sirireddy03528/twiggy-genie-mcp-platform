
import uuid
from typing import Literal

from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field

from database import get_db, Base, engine
from models import Restaurant, Dish, User

from cart import router as cart_router
from orders import router as orders_router
from auth import get_current_user
from seed import seed_database

from fastapi.middleware.cors import CORSMiddleware
app = FastAPI()
from genie import router as genie_router


class EvalProfile(BaseModel):
    diet: Literal["veg", "jain", "eggetarian", "nonveg"]
    allergens: list[str] = Field(default_factory=list)
    city: str
    budget: float = 500


app = FastAPI(title="Twiggy Genie API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://twiggy-genie-frontend-jm62.onrender.com",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(cart_router)
app.include_router(orders_router)
app.include_router(genie_router)

@app.on_event("startup")
def startup_event():
    Base.metadata.create_all(bind=engine)
    seed_database()


# Normalize allergen names
def normalize_allergen(allergen):
    allergen = (
        allergen.strip()
        .lower()
        .replace(" ", "_")
        .replace("-", "_")
    )

    aliases = {
        "peanut": "peanuts",
        "peanuts": "peanuts",
        "tree_nuts": "tree_nut",
        "tree_nut": "tree_nut",
        "milk": "milk",
        "dairy": "milk"
    }

    return aliases.get(allergen, allergen)


# Create evaluation user and bearer token
@app.post("/api/eval/token")
def create_eval_token(
    profile: EvalProfile,
    db: Session = Depends(get_db)
):
    token = str(uuid.uuid4())

    user = User(
        name="Twiggy Eval User",
        diet=profile.diet,
        allergens=";".join(profile.allergens),
        city=profile.city,
        budget=profile.budget,
        access_token=token
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return {
        "user_id": user.id,
        "access_token": token,
        "token_type": "bearer",
        "profile": {
            "diet": user.diet,
            "allergens": profile.allergens,
            "city": user.city,
            "budget": user.budget
        }
    }


# Home
@app.get("/")
def home():
    return {
        "message": "Welcome to Twiggy Genie!",
        "status": "Backend is running"
    }


# Health check
@app.get("/health")
def health():
    return {"status": "healthy"}


# Get all restaurants
@app.get("/restaurants")
def get_restaurants(db: Session = Depends(get_db)):
    return db.query(Restaurant).all()


# Search restaurants by city
@app.get("/restaurants/search")
def search_restaurants(
    city: str,
    db: Session = Depends(get_db)
):
    return db.query(Restaurant).filter(
        Restaurant.city.ilike(f"%{city}%")
    ).all()


# Get restaurants matching authenticated user's city
@app.get("/api/restaurants/recommended")
def recommended_restaurants(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    restaurants = db.query(Restaurant).filter(
        Restaurant.city.ilike(current_user.city),
        Restaurant.is_open == True
    ).all()

    return {
        "city": current_user.city,
        "total_restaurants": len(restaurants),
        "restaurants": restaurants
    }


# Get restaurant details
@app.get("/restaurants/{restaurant_id}")
def get_restaurant(
    restaurant_id: str,
    db: Session = Depends(get_db)
):
    restaurant = db.query(Restaurant).filter(
        Restaurant.id == restaurant_id
    ).first()

    if not restaurant:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    return restaurant


# Get personalized restaurant menu
@app.get("/restaurants/{restaurant_id}/menu")
def get_menu(
    restaurant_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    restaurant = db.query(Restaurant).filter(
        Restaurant.id == restaurant_id
    ).first()

    if not restaurant:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )


    dishes = db.query(Dish).filter(
        Dish.restaurant_id == restaurant_id
    ).all()

    # Apply diet filter
    if current_user.diet == "veg":
        dishes = [
            dish for dish in dishes
            if dish.veg_type.lower() == "veg"
        ]

    elif current_user.diet == "jain":
        dishes = [
            dish for dish in dishes
            if dish.veg_type.lower() == "veg"
            and dish.jain_friendly is True
        ]

    elif current_user.diet == "eggetarian":
        dishes = [
            dish for dish in dishes
            if dish.veg_type.lower() in ["veg", "egg"]
        ]

    # Apply allergen filter
    user_allergens = {
        normalize_allergen(a)
        for a in (current_user.allergens or "").split(";")
        if a.strip()
    }

    filtered_dishes = []

    for dish in dishes:
        dish_allergens = {
            normalize_allergen(a)
            for a in (dish.allergens or "").split(";")
            if a.strip()
        }

        if not user_allergens.intersection(dish_allergens):
            filtered_dishes.append(dish)

    return {
        "restaurant": restaurant.name,
        "restaurant_id": restaurant.id,
        "diet": current_user.diet,
        "excluded_allergens": list(user_allergens),
        "total_dishes": len(filtered_dishes),
        "menu": filtered_dishes
    }


# Get authenticated user's profile
@app.get("/api/profile")
def get_profile(
    current_user: User = Depends(get_current_user)
):
    return {
        "user_id": current_user.id,
        "diet": current_user.diet,
        "allergens": current_user.allergens.split(";")
        if current_user.allergens else [],
        "city": current_user.city,
        "budget": current_user.budget
    }


from pydantic import BaseModel
from fastapi import HTTPException

class UpdateCityRequest(BaseModel):
    city: str


@app.put("/api/profile/city")
def update_delivery_city(
    request: UpdateCityRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    allowed_cities = [
        "Bengaluru",
        "Mumbai",
        "Delhi",
        "Hyderabad",
        "Chennai",
        "Pune"
    ]

    selected_city = next(
        (
            city for city in allowed_cities
            if city.lower() == request.city.strip().lower()
        ),
        None
    )

    if not selected_city:
        raise HTTPException(
            status_code=400,
            detail="City is not supported"
        )

    current_user.city = selected_city
    db.commit()
    db.refresh(current_user)

    return {
        "message": "Delivery city updated successfully",
        "city": current_user.city
    }

