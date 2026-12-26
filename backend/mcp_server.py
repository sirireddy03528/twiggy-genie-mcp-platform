
import uuid

from fastmcp import FastMCP

from database import SessionLocal
from models import (
    User, Restaurant, Dish,
    Cart, CartItem,
    Order, OrderItem
)

mcp = FastMCP("Twiggy Genie")


# -------------------------------
# Helper functions
# -------------------------------

def get_user(db, access_token):
    user = db.query(User).filter(
        User.access_token == access_token
    ).first()

    if not user:
        raise ValueError("Invalid access token")

    return user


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


def check_dish_eligibility(dish, user):
    diet = user.diet

    if diet == "veg" and dish.veg_type.lower() != "veg":
        raise ValueError("Dish does not match vegetarian preference")

    if diet == "jain":
        if dish.veg_type.lower() != "veg" or not dish.jain_friendly:
            raise ValueError("Dish does not match Jain preference")

    if diet == "eggetarian":
        if dish.veg_type.lower() not in ["veg", "egg"]:
            raise ValueError("Dish does not match eggetarian preference")

    user_allergens = {
        normalize_allergen(a)
        for a in (user.allergens or "").split(";")
        if a.strip()
    }

    dish_allergens = {
        normalize_allergen(a)
        for a in (dish.allergens or "").split(";")
        if a.strip()
    }

    if user_allergens.intersection(dish_allergens):
        raise ValueError("Dish contains an excluded allergen")


def get_owned_cart(db, cart_id, user):
    cart = db.query(Cart).filter(
        Cart.id == cart_id,
        Cart.user_id == user.id
    ).first()

    if not cart:
        raise ValueError("Cart not found for this user")

    return cart

def get_owned_order(db, order_id, user):
    order = db.query(Order).join(
        Cart,
        Order.cart_id == Cart.id
    ).filter(
        Order.id == order_id,
        Cart.user_id == user.id
    ).first()

    if not order:
        raise ValueError("Order not found for this user")

    cart = db.query(Cart).filter(
        Cart.id == order.cart_id,
        Cart.user_id == user.id
    ).first()

    return order, cart

def build_cart_data(db, cart):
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

    restaurant = db.query(Restaurant).filter(
        Restaurant.id == cart.restaurant_id
    ).first()

    return {
        "cart_id": cart.id,
        "restaurant_id": cart.restaurant_id,
        "restaurant": restaurant.name if restaurant else "Unknown Restaurant",
        "items": result,
        "subtotal": subtotal
    }

# -------------------------------
# 1. Search restaurants
# -------------------------------

@mcp.tool()
def search_restaurants(
    access_token: str,
    cuisine: str = "",
    city: str = ""
) -> dict:
    """Search open restaurants in the selected city."""

    db = SessionLocal()

    try:
        user = get_user(db, access_token)

        search_city = city.strip() if city else user.city
        search_term = cuisine.strip().lower()

        query = db.query(Restaurant).filter(
            Restaurant.city.ilike(search_city),
            Restaurant.is_open == True
        )

        vegetarian_terms = [
            "veg", "vegetarian", "pure veg",
            "jain", "vegan", "eggetarian"
        ]

        if search_term in vegetarian_terms:
            query = query.join(
                Dish,
                Dish.restaurant_id == Restaurant.id
            )

            if search_term == "jain":
                query = query.filter(
                    Dish.veg_type.ilike("veg"),
                    Dish.jain_friendly == True
                )
            elif search_term == "eggetarian":
                query = query.filter(
                    Dish.veg_type.in_(["veg", "egg"])
                )
            else:
                query = query.filter(
                    Dish.veg_type.ilike("veg")
                )

            query = query.distinct()

        elif search_term:
            query = query.filter(
                Restaurant.cuisine.ilike(
                    f"%{cuisine.strip()}%"
                )
            )

        restaurants = query.all()

        return {
            "city": search_city,
            "total_restaurants": len(restaurants),
            "restaurants": [
                {
                    "id": r.id,
                    "name": r.name,
                    "city": r.city,
                    "cuisine": r.cuisine,
                    "rating": r.rating,
                    "price_band": r.price_band,
                    "is_open": r.is_open
                }
                for r in restaurants
            ]
        }

    except Exception as e:
        return {"error": str(e)}

    finally:
        db.close()


# -------------------------------
# 2. Get personalized menu
# -------------------------------

@mcp.tool()
def get_menu(
    access_token: str,
    restaurant_id: str
) -> dict:
    """Get a restaurant menu filtered by the user's diet and allergens."""

    db = SessionLocal()

    try:
        user = get_user(db, access_token)

        restaurant = db.query(Restaurant).filter(
            Restaurant.id == restaurant_id
        ).first()

        if not restaurant:
            raise ValueError("Restaurant not found")

        # Browsing menus in other cities is allowed.
        # Adding dishes and placing orders still enforce delivery city.

        dishes = db.query(Dish).filter(
            Dish.restaurant_id == restaurant_id
        ).all()

        eligible = []

        for dish in dishes:
            try:
                check_dish_eligibility(dish, user)

                eligible.append({
                    "id": dish.id,
                    "name": dish.name,
                    "veg_type": dish.veg_type,
                    "jain_friendly": dish.jain_friendly,
                    "spice_level": dish.spice_level,
                    "allergens": dish.allergens,
                    "price": dish.price,
                    "prep_minutes": dish.prep_minutes,
                    "rating": dish.rating
                })

            except ValueError:
                continue

        return {
            "restaurant": restaurant.name,
            "restaurant_id": restaurant.id,
            "diet": user.diet,
            "total_dishes": len(eligible),
            "menu": eligible
        }

    except Exception as e:
        return {"error": str(e)}

    finally:
        db.close()


# -------------------------------
# 3. Add dish to cart
# -------------------------------

@mcp.tool()
def add_to_cart(
    access_token: str,
    dish_id: str,
    quantity: int = 1,
    cart_id: str = ""
) -> dict:
    """Add an eligible dish to the user's cart. Creates a cart if needed."""

    db = SessionLocal()

    try:
        user = get_user(db, access_token)

        if quantity < 1:
            raise ValueError("Quantity must be at least 1")

        dish = db.query(Dish).filter(
            Dish.id == dish_id
        ).first()

        if not dish:
            raise ValueError("Dish not found")

        restaurant = db.query(Restaurant).filter(
            Restaurant.id == dish.restaurant_id
        ).first()

        if not restaurant or not restaurant.is_open:
            raise ValueError("Restaurant is closed")

        if restaurant.city.lower() != user.city.lower():
            raise ValueError("Restaurant is outside your selected city")

        check_dish_eligibility(dish, user)

        if cart_id:
            cart = get_owned_cart(db, cart_id, user)
        else:
            cart = Cart(
                id=str(uuid.uuid4()),
                user_id=user.id,
                status="active"
            )
            db.add(cart)
            db.flush()

        if cart.status != "active":
            raise ValueError("Cart is not active")

        if cart.restaurant_id and cart.restaurant_id != dish.restaurant_id:
            raise ValueError("Only one restaurant is allowed per cart")

        existing_item = db.query(CartItem).filter(
            CartItem.cart_id == cart.id,
            CartItem.dish_id == dish_id
        ).first()

        existing_subtotal = build_cart_data(db, cart)["subtotal"]

        proposed_total = existing_subtotal + dish.price * quantity

        if proposed_total > user.budget:
            raise ValueError(
                f"Adding this dish exceeds your budget of Rs. {user.budget}"
            )

        cart.restaurant_id = dish.restaurant_id

        if existing_item:
            existing_item.quantity += quantity
        else:
            db.add(CartItem(
                cart_id=cart.id,
                dish_id=dish_id,
                quantity=quantity
            ))

        db.commit()

        return {
            "message": "Dish added successfully",
            "cart_id": cart.id,
            "dish": dish.name,
            "quantity": quantity,
            "subtotal": proposed_total,
            "budget": user.budget
        }

    except Exception as e:
        db.rollback()
        return {"error": str(e)}

    finally:
        db.close()


# -------------------------------
# 4. View cart
# -------------------------------

@mcp.tool()
def view_cart(
    access_token: str,
    cart_id: str
) -> dict:
    """View the authenticated user's cart."""

    db = SessionLocal()

    try:
        user = get_user(db, access_token)
        cart = get_owned_cart(db, cart_id, user)
      
        print("DEBUG CART RESPONSE:", build_cart_data(db, cart))

        return build_cart_data(db, cart)

    except Exception as e:
        return {"error": str(e)}

    finally:
        db.close()


# -------------------------------
# 5. Preview order
# -------------------------------

@mcp.tool()
def preview_order(
    access_token: str,
    cart_id: str
) -> dict:
    """Preview cart items, delivery fee and total before confirmation."""

    db = SessionLocal()

    try:
        user = get_user(db, access_token)
        cart = get_owned_cart(db, cart_id, user)

        if cart.status != "active":
            raise ValueError("Cart is not active")

        cart_data = build_cart_data(db, cart)

        if not cart_data["items"]:
            raise ValueError("Cart is empty")

        delivery_fee = 30
        total = cart_data["subtotal"] + delivery_fee

        if total > user.budget:
            raise ValueError("Order exceeds your selected budget")

        return {
            "cart": cart_data,
            "delivery_fee": delivery_fee,
            "total": total,
            "budget": user.budget,
            "confirmation_required": True
        }

    except Exception as e:
        return {"error": str(e)}

    finally:
        db.close()


# -------------------------------
# 6. Place order
# -------------------------------

@mcp.tool()
def place_order(
    access_token: str,
    cart_id: str,
    confirmed: bool = False,
    high_value_confirmed: bool = False
) -> dict:
    """Place an order only after explicit customer confirmation."""

    db = SessionLocal()

    try:
        user = get_user(db, access_token)

        if not confirmed:
            raise ValueError("Customer confirmation is required")

        cart = get_owned_cart(db, cart_id, user)

        if cart.status != "active":
            raise ValueError("Cart is not active")

        items = db.query(CartItem).filter(
            CartItem.cart_id == cart_id
        ).all()

        if not items:
            raise ValueError("Cart is empty")

        restaurant = db.query(Restaurant).filter(
            Restaurant.id == cart.restaurant_id
        ).first()

        if not restaurant or not restaurant.is_open:
            raise ValueError("Restaurant is closed")

        if restaurant.city.lower() != user.city.lower():
            raise ValueError("Restaurant is outside your selected city")

        subtotal = 0
        order_items = []

        for item in items:
            dish = db.query(Dish).filter(
                Dish.id == item.dish_id
            ).first()

            if not dish:
                raise ValueError(f"Dish {item.dish_id} not found")

            if dish.restaurant_id != restaurant.id:
                raise ValueError("Cart contains a dish from another restaurant")

            check_dish_eligibility(dish, user)

            subtotal += dish.price * item.quantity

            order_items.append(OrderItem(
                dish_id=dish.id,
                dish_name=dish.name,
                price=dish.price,
                quantity=item.quantity
            ))

        delivery_fee = 30
        total = subtotal + delivery_fee

        if total > user.budget:
            raise ValueError("Order exceeds your selected budget")

        if total > 2000 and not high_value_confirmed:
            raise ValueError("Additional confirmation required above Rs. 2,000")

        order_id = str(uuid.uuid4())

        order = Order(
            id=order_id,
            cart_id=cart_id,
            restaurant_id=restaurant.id,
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
            "restaurant": restaurant.name,
            "status": "placed",
            "subtotal": subtotal,
            "delivery_fee": delivery_fee,
            "total": total
        }

    except Exception as e:
        db.rollback()
        return {"error": str(e)}

    finally:
        db.close()


# -------------------------------
# 7. Track order
# -------------------------------

@mcp.tool()
def track_order(
    access_token: str,
    order_id: str
) -> dict:
    """Track an order belonging to the authenticated user."""

    db = SessionLocal()

    try:
        user = get_user(db, access_token)

        order, cart = get_owned_order(db, order_id, user)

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

    except Exception as e:
        return {"error": str(e)}

    finally:
        db.close()


# -------------------------------
# 8. Cancel order
# -------------------------------

@mcp.tool()
def cancel_order(
    access_token: str,
    order_id: str
) -> dict:
    """Cancel an order if its current status is placed."""

    db = SessionLocal()

    try:
        user = get_user(db, access_token)

        order, cart = get_owned_order(db, order_id, user)

        if order.status != "placed":
            raise ValueError("Only placed orders can be cancelled")

        order.status = "cancelled"
        cart.status = "cancelled"

        db.commit()

        return {
            "message": "Order cancelled successfully",
            "order_id": order.id,
            "status": order.status
        }

    except Exception as e:
        db.rollback()
        return {"error": str(e)}

    finally:
        db.close()


# -------------------------------
# 9. Simulate order status
# -------------------------------

@mcp.tool()
def simulate_order_status(
    access_token: str,
    order_id: str
) -> dict:
    """Simulate the next delivery status for an authenticated user's order."""

    db = SessionLocal()

    try:
        user = get_user(db, access_token)
        order, cart = get_owned_order(db, order_id, user)

        transitions = {
            "placed": "preparing",
            "preparing": "out_for_delivery",
            "out_for_delivery": "delivered"
        }

        if order.status not in transitions:
            raise ValueError(
                f"Cannot simulate status from current status: {order.status}"
            )

        order.status = transitions[order.status]
        db.commit()

        return {
            "message": "Order status updated successfully",
            "order_id": order.id,
            "status": order.status
        }

    except Exception as e:
        db.rollback()
        return {"error": str(e)}

    finally:
        db.close()


# -------------------------------
# Test tool
# -------------------------------

@mcp.tool()
def test_connection() -> str:
    """Check whether Twiggy Genie MCP server is working."""

    return "Twiggy Genie MCP server is working successfully!"


# -------------------------------
# Run MCP server
# -------------------------------

if __name__ == "__main__":
    mcp.run(
        transport="http",
        host="127.0.0.1",
        port=8001,
        path="/mcp"
    )
