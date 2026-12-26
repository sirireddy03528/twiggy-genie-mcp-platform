
import json
from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from fastmcp import Client


router = APIRouter(prefix="/api/genie", tags=["Genie"])

MCP_URL = "http://127.0.0.1:8001/mcp"

TOKEN_PATH = Path(__file__).resolve().parent.parent / "token.txt"


# REQUEST MODELS

class RestaurantSearchRequest(BaseModel):
    cuisine: str = ""
    city: str = ""

class MenuRequest(BaseModel):
    restaurant_id: str


class AddToCartRequest(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=1)
    cart_id: str = ""

class ViewCartRequest(BaseModel):
    cart_id: str

class TrackOrderRequest(BaseModel):
    order_id: str

class PlaceOrderRequest(BaseModel):
    cart_id: str
    confirmed: bool = False
    high_value_confirmed: bool = False

class PreviewOrderRequest(BaseModel):
    cart_id: str

class PreviewOrderRequest(BaseModel):
    cart_id: str

class PlaceOrderRequest(BaseModel):
    cart_id: str
    confirmed: bool = False
    high_value_confirmed: bool = False

# AUTHENTICATION

def get_access_token():
    if not TOKEN_PATH.exists():
        raise HTTPException(
            status_code=500,
            detail="MCP access token file not found."
        )

    token = TOKEN_PATH.read_text(encoding="utf-8").strip()

    if not token:
        raise HTTPException(
            status_code=500,
            detail="MCP access token is empty."
        )

    return token


# MCP CONNECTION

async def call_mcp_tool(tool_name: str, arguments: dict):
    token = get_access_token()

    try:
        async with Client(MCP_URL) as client:
            result = await client.call_tool(
                tool_name,
                {
                    "access_token": token,
                    **arguments
                }
            )

        if getattr(result, "isError", False):
            raise HTTPException(
                status_code=400,
                detail="MCP tool execution failed. Check the dish, cart, and user restrictions."
            )

        structured = getattr(result, "structuredContent", None)

        if structured is not None:
            return structured

        for item in getattr(result, "content", []):
            text = getattr(item, "text", None)

            if text:
                try:
                    return json.loads(text)
                except json.JSONDecodeError:
                    return {"message": text}

        return {"message": "MCP tool completed."}

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Could not communicate with the MCP server."
        )


# RESTAURANT SEARCH

@router.post("/search")
async def search_restaurants(request: RestaurantSearchRequest):
    return await call_mcp_tool(
        "search_restaurants",
        {
            "cuisine": request.cuisine,
            "city": request.city
        }
    )

# RESTAURANT MENU

@router.post("/menu")
async def get_restaurant_menu(request: MenuRequest):
    return await call_mcp_tool(
        "get_menu",
        {"restaurant_id": request.restaurant_id}
    )


# ADD DISH TO CART

@router.post("/add-to-cart")
async def add_dish_to_cart(request: AddToCartRequest):
    return await call_mcp_tool(
        "add_to_cart",
        {
            "dish_id": request.dish_id,
            "quantity": request.quantity,
            "cart_id": request.cart_id
        }
    )

@router.post("/view-cart")
async def view_user_cart(request: ViewCartRequest):
    return await call_mcp_tool(
        "view_cart",
        {
            "cart_id": request.cart_id
        }
    )

@router.post("/preview-order")
async def preview_user_order(request: PreviewOrderRequest):
    return await call_mcp_tool(
        "preview_order",
        {
            "cart_id": request.cart_id
        }
    )

@router.post("/place-order")
async def place_user_order(request: PlaceOrderRequest):
    return await call_mcp_tool(
        "place_order",
        {
            "cart_id": request.cart_id,
            "confirmed": request.confirmed,
            "high_value_confirmed": request.high_value_confirmed
        }
    )

@router.post("/place-order")
async def place_user_order(request: PlaceOrderRequest):
    return await call_mcp_tool(
        "place_order",
        {
            "cart_id": request.cart_id,
            "confirmed": request.confirmed,
            "high_value_confirmed": request.high_value_confirmed
        }
    )

@router.post("/track-order")
async def track_user_order(request: TrackOrderRequest):
    return await call_mcp_tool(
        "track_order",
        {
            "order_id": request.order_id
        }
    )

class CancelOrderRequest(BaseModel):
    order_id: str


@router.post("/cancel-order")
async def cancel_user_order(request: CancelOrderRequest):
    return await call_mcp_tool(
        "cancel_order",
        {
            "order_id": request.order_id
        }
    )

class SimulateStatusRequest(BaseModel):
    order_id: str


@router.post("/simulate-status")
async def simulate_user_order_status(request: SimulateStatusRequest):
    return await call_mcp_tool(
        "simulate_order_status",
        {
            "order_id": request.order_id
        }
    )