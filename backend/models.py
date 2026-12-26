from sqlalchemy import Column, Integer, String, Float, Boolean, ForeignKey, Text
from database import Base
from sqlalchemy import DateTime
from datetime import datetime
from sqlalchemy import ForeignKey


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, default="Twiggy User")
    email = Column(String, unique=True, nullable=True)
    password = Column(String, nullable=True)

    diet = Column(String, default="nonveg")
    allergens = Column(Text, default="")
    city = Column(String)
    budget = Column(Float, default=500)

    access_token = Column(String, unique=True, index=True)



class Restaurant(Base):
    __tablename__ = "restaurants"

    id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False)
    city = Column(String, nullable=False)
    cuisine = Column(String)
    description = Column(Text)
    lat = Column(Float)
    lng = Column(Float)
    rating = Column(Float)
    open_hours = Column(String)
    is_open = Column(Boolean, default=True)
    price_band = Column(Integer)


class Dish(Base):
    __tablename__ = "dishes"

    id = Column(String, primary_key=True, index=True)
    restaurant_id = Column(String, ForeignKey("restaurants.id"), nullable=False)
    name = Column(String, nullable=False)
    veg_type = Column(String)
    jain_friendly = Column(Boolean, default=False)
    spice_level = Column(Integer)
    allergens = Column(Text, default="")
    price = Column(Float)
    prep_minutes = Column(Integer)
    rating = Column(Float)

class Cart(Base):
    __tablename__ = "carts"

    id = Column(String, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    restaurant_id = Column(String, nullable=True)
    status = Column(String, default="active")


class CartItem(Base):
    __tablename__ = "cart_items"

    id = Column(Integer, primary_key=True, index=True)
    cart_id = Column(String, ForeignKey("carts.id"))
    dish_id = Column(String, ForeignKey("dishes.id"))
    quantity = Column(Integer, default=1)

class Order(Base):
    __tablename__ = "orders"

    id = Column(String, primary_key=True, index=True)
    cart_id = Column(String, ForeignKey("carts.id"))
    restaurant_id = Column(String, ForeignKey("restaurants.id"))
    status = Column(String, default="placed")
    subtotal = Column(Float)
    delivery_fee = Column(Float, default=0)
    total = Column(Float)
    created_at = Column(DateTime, default=datetime.utcnow)

class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(String, ForeignKey("orders.id"))
    dish_id = Column(String, ForeignKey("dishes.id"))
    dish_name = Column(String)
    price = Column(Float)
    quantity = Column(Integer)