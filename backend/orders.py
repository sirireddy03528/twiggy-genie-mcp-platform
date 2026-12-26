
import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import (
    Cart, CartItem, Dish, Restaurant,
    Order, OrderItem, User
)
from auth import get_current_user

router = APIRouter(prefix="/orders", tags=["Orders"])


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


def get_owned_order(order_id, current_user, db):
    order = db.query(Order).filter(
        Order.id == order_id
    ).first()

    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    cart = db.query(Cart).filter(
        Cart.id == order.cart_id,
        Cart.user_id == current_user.id
    ).first()

    if not cart:
        raise HTTPException(status_code=404, detail="Order not found")

    return order, cart


def check_dish_eligibility(dish, current_user):
    diet = current_user.diet

    if diet == "veg" and dish.veg_type.lower() != "veg":
        raise HTTPException(
            status_code=400,
            detail=f"{dish.name} does not match your vegetarian preference"
        )

    if diet == "jain":
        if dish.veg_type.lower() != "veg" or not dish.jain_friendly:
            raise HTTPException(
                status_code=400,
                detail=f"{dish.name} does not match your Jain preference"
            )

    if diet == "eggetarian" and dish.veg_type.lower() not in ["veg", "egg"]:
        raise HTTPException(
            status_code=400,
            detail=f"{dish.name} does not match your eggetarian preference"
        )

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
            detail=f"{dish.name} contains an allergen excluded in your profile"
        )


# Place an order after customer confirmation
@router.post("/place/{cart_id}")
def place_order(
    cart_id: str,
    confirmed: bool = False,
    high_value_confirmed: bool = False,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if not confirmed:
        raise HTTPException(
            status_code=400,
            detail="Please confirm the order before placing it"
        )

    cart = db.query(Cart).filter(
        Cart.id == cart_id,
        Cart.user_id == current_user.id
    ).first()

    if not cart or cart.status != "active":
        raise HTTPException(
            status_code=404,
            detail="Active cart not found for this user"
        )

    items = db.query(CartItem).filter(
        CartItem.cart_id == cart_id
    ).all()

    if not items:
        raise HTTPException(
            status_code=400,
            detail="Your cart is empty"
        )

    restaurant = db.query(Restaurant).filter(
        Restaurant.id == cart.restaurant_id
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

    subtotal = 0
    order_items = []

    for item in items:
        dish = db.query(Dish).filter(
            Dish.id == item.dish_id
        ).first()

        if not dish:
            raise HTTPException(
                status_code=404,
                detail=f"Dish {item.dish_id} not found"
            )

        if dish.restaurant_id != restaurant.id:
            raise HTTPException(
                status_code=400,
                detail="Cart contains a dish from another restaurant"
            )

        check_dish_eligibility(dish, current_user)

        item_total = dish.price * item.quantity
        subtotal += item_total

        order_items.append(
            OrderItem(
                dish_id=dish.id,
                dish_name=dish.name,
                price=dish.price,
                quantity=item.quantity
            )
        )

    delivery_fee = 30
    total = subtotal + delivery_fee

    # Enforce user budget
    if total > current_user.budget:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "Order exceeds your selected budget",
                "subtotal": subtotal,
                "delivery_fee": delivery_fee,
                "total": total,
                "budget": current_user.budget
            }
        )

    # Require additional confirmation for orders above ₹2,000
    if total > 2000 and not high_value_confirmed:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "Additional confirmation is required for orders above Rs. 2,000",
                "order_total": total,
                "high_value_confirmation_required": True
            }
        )

    order_id = str(uuid.uuid4())

    order = Order(
        id=order_id,
        cart_id=cart_id,
        restaurant_id=cart.restaurant_id,
        status="placed",
        subtotal=subtotal,
        delivery_fee=delivery_fee,
        total=total
    )

    db.add(order)
    db.flush()

    for item in order_items:
        item.order_id = order_id
        db.add(item)

    cart.status = "placed"

    db.commit()

    return {
        "message": "Order placed successfully",
        "order_id": order_id,
        "status": "placed",
        "restaurant": restaurant.name,
        "subtotal": subtotal,
        "delivery_fee": delivery_fee,
        "total": total
    }


# Track an authenticated user's order
@router.get("/{order_id}")
def track_order(
    order_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    order, cart = get_owned_order(order_id, current_user, db)

    items = db.query(OrderItem).filter(
        OrderItem.order_id == order_id
    ).all()

    return {
        "order_id": order.id,
        "status": order.status,
        "restaurant_id": order.restaurant_id,
        "items": [
            {
                "dish_id": item.dish_id,
                "dish_name": item.dish_name,
                "price": item.price,
                "quantity": item.quantity
            }
            for item in items
        ],
        "subtotal": order.subtotal,
        "delivery_fee": order.delivery_fee,
        "total": order.total
    }


# Simulate order status progression
@router.post("/{order_id}/simulate-status")
def simulate_order_status(
    order_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    order, cart = get_owned_order(order_id, current_user, db)

    status_flow = [
        "placed",
        "preparing",
        "out_for_delivery",
        "delivered"
    ]

    if order.status == "cancelled":
        raise HTTPException(
            status_code=400,
            detail="Cancelled orders cannot be updated"
        )

    if order.status not in status_flow:
        raise HTTPException(
            status_code=400,
            detail="Invalid order status"
        )

    current_index = status_flow.index(order.status)

    if current_index == len(status_flow) - 1:
        return {
            "message": "Order is already delivered",
            "status": order.status
        }

    order.status = status_flow[current_index + 1]
    db.commit()

    return {
        "message": "Order status updated",
        "order_id": order.id,
        "status": order.status
    }


# Cancel an authenticated user's order
@router.post("/{order_id}/cancel")
def cancel_order(
    order_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    order, cart = get_owned_order(order_id, current_user, db)

    if order.status != "placed":
        raise HTTPException(
            status_code=400,
            detail="Only placed orders can be cancelled"
        )

    order.status = "cancelled"
    cart.status = "cancelled"

    db.commit()

    return {
        "message": "Order cancelled successfully",
        "order_id": order.id,
        "status": order.status
    }
