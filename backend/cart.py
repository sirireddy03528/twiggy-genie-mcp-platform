
import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import Cart, CartItem, Dish, Restaurant, User
from auth import get_current_user


router = APIRouter(prefix="/cart", tags=["Shopping Cart"])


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


def get_owned_cart(cart_id, current_user, db):
    cart = db.query(Cart).filter(
        Cart.id == cart_id,
        Cart.user_id == current_user.id
    ).first()

    if not cart:
        raise HTTPException(
            status_code=404,
            detail="Cart not found for this user"
        )

    return cart


def build_cart_data(cart, db):
    items = db.query(CartItem).filter(
        CartItem.cart_id == cart.id
    ).all()

    result = []
    subtotal = 0

    for item in items:
        dish = db.query(Dish).filter(
            Dish.id == item.dish_id
        ).first()

        if dish:
            item_total = dish.price * item.quantity
            subtotal += item_total

            result.append({
                "dish_id": dish.id,
                "name": dish.name,
                "price": dish.price,
                "quantity": item.quantity,
                "item_total": item_total
            })

    return {
        "cart_id": cart.id,
        "restaurant_id": cart.restaurant_id,
        "items": result,
        "subtotal": subtotal
    }


# Create authenticated user's cart
@router.post("/create")
def create_cart(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    cart_id = str(uuid.uuid4())

    cart = Cart(
        id=cart_id,
        user_id=current_user.id,
        status="active"
    )

    db.add(cart)
    db.commit()

    return {
        "message": "Cart created successfully",
        "cart_id": cart_id
    }


# Add dish to authenticated user's cart
@router.post("/{cart_id}/items")
def add_to_cart(
    cart_id: str,
    dish_id: str,
    quantity: int = 1,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if quantity < 1:
        raise HTTPException(
            status_code=400,
            detail="Quantity must be at least 1"
        )

    cart = get_owned_cart(cart_id, current_user, db)

    if cart.status != "active":
        raise HTTPException(
            status_code=400,
            detail="This cart is not active"
        )

    dish = db.query(Dish).filter(
        Dish.id == dish_id
    ).first()

    if not dish:
        raise HTTPException(
            status_code=404,
            detail="Dish not found"
        )

    restaurant = db.query(Restaurant).filter(
        Restaurant.id == dish.restaurant_id
    ).first()

    if not restaurant or not restaurant.is_open:
        raise HTTPException(
            status_code=400,
            detail="Restaurant is closed"
        )

    if restaurant.city.lower() != current_user.city.lower():
        raise HTTPException(
            status_code=403,
            detail="Restaurant is outside your selected city"
        )

    # Enforce dietary preferences
    if current_user.diet == "veg" and dish.veg_type.lower() != "veg":
        raise HTTPException(
            status_code=400,
            detail="This dish does not match your vegetarian preference"
        )

    if current_user.diet == "jain":
        if dish.veg_type.lower() != "veg" or not dish.jain_friendly:
            raise HTTPException(
                status_code=400,
                detail="This dish does not match your Jain preference"
            )

    if current_user.diet == "eggetarian":
        if dish.veg_type.lower() not in ["veg", "egg"]:
            raise HTTPException(
                status_code=400,
                detail="This dish does not match your eggetarian preference"
            )

    # Enforce allergen restrictions
    user_allergens = {
        normalize_allergen(a)
        for a in (current_user.allergens or "").split(";")
        if a.strip()
    }

    dish_allergens = {
        normalize_allergen(a)
        for a in (dish.allergens or "").split(";")
        if a.strip()
    }

    if user_allergens.intersection(dish_allergens):
        raise HTTPException(
            status_code=400,
            detail="This dish contains an allergen excluded in your profile"
        )

    # One restaurant per cart
    if cart.restaurant_id and cart.restaurant_id != dish.restaurant_id:
        raise HTTPException(
            status_code=400,
            detail="A cart can contain dishes from only one restaurant"
        )

    item = db.query(CartItem).filter(
        CartItem.cart_id == cart_id,
        CartItem.dish_id == dish_id
    ).first()

    existing_subtotal = build_cart_data(cart, db)["subtotal"]

    proposed_quantity = quantity + (item.quantity if item else 0)
    proposed_subtotal = existing_subtotal + (dish.price * quantity)

    # Enforce user budget
    if proposed_subtotal > current_user.budget:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "Adding this dish exceeds your budget",
                "current_subtotal": existing_subtotal,
                "dish_cost": dish.price * quantity,
                "budget": current_user.budget
            }
        )

    cart.restaurant_id = dish.restaurant_id

    if item:
        item.quantity = proposed_quantity
    else:
        item = CartItem(
            cart_id=cart_id,
            dish_id=dish_id,
            quantity=quantity
        )
        db.add(item)

    db.commit()

    return {
        "message": "Dish added successfully",
        "dish": dish.name,
        "quantity": proposed_quantity,
        "subtotal": proposed_subtotal,
        "budget": current_user.budget
    }


# View authenticated user's cart
@router.get("/{cart_id}")
def view_cart(
    cart_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    cart = get_owned_cart(cart_id, current_user, db)

    return build_cart_data(cart, db)


# Preview authenticated user's cart
@router.get("/{cart_id}/preview")
def preview_cart(
    cart_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    cart = get_owned_cart(cart_id, current_user, db)
    cart_data = build_cart_data(cart, db)

    if not cart_data["items"]:
        raise HTTPException(
            status_code=400,
            detail="Your cart is empty"
        )

    return {
        "message": "Order preview generated",
        "cart": cart_data,
        "total": cart_data["subtotal"],
        "budget": current_user.budget,
        "confirmation_required": True
    }
