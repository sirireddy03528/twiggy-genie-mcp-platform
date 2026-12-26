

import { useState, useRef } from "react";
import "./App.css";

const RUPEE = "\u20B9";
const BURGER = "\u{1F354}";
const FOOD = "\u{1F37D}\uFE0F";
const STAR = "\u2B50";
const CART = "\u{1F6D2}";
const PARTY = "\u{1F389}";
const RECEIPT = "\u{1F9FE}";

function App() {
  const [message, setMessage] = useState("");
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      text: `Hi! I'm Twiggy Genie ${BURGER} What would you like to eat today?`
    }
  ]);

  const [loading, setLoading] = useState(false);
  const [cartId, setCartId] = useState("");
  const [clarificationPending, setClarificationPending] = useState(false);
  const [pendingCuisine, setPendingCuisine] = useState("");
  const [pendingOrderAction, setPendingOrderAction] = useState("");

  const checkoutStageRef = useRef("none");

  const suggestions = [
    "Find vegetarian restaurants",
    "Show me South Indian food",
    "Show menu for R010",
    "View my cart"
  ];

  function updateCheckoutStage(stage) {
    checkoutStageRef.current = stage;
  }

  function addReply(reply) {
    setMessages(previous => [
      ...previous,
      { role: "assistant", text: reply }
    ]);
  }

  
   async function apiRequest(endpoint, body) {
  const response = await fetch(
    `https://twiggy-genie-mcp-platform-1.onrender.com/api/genie/${endpoint}`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify(body),
      signal: AbortSignal.timeout(30000)
    }
  );

  const data = await response.json();

  if (!response.ok) {
    throw new Error(
      typeof data.detail === "string"
        ? data.detail
        : data.error || "Request failed"
    );
  }

  if (data.error) {
    throw new Error(data.error);
  }

  return data;
}

  async function sendMessage(text = message) {
    if (!text.trim() || loading) return;

    const userText = text.trim();
    const lowerText = userText.toLowerCase();

    setMessages(previous => [
      ...previous,
      { role: "user", text: userText }
    ]);

    setMessage("");
    setLoading(true);

    try {
      let reply = "";

      const currentStage = checkoutStageRef.current;

const orderIdMatch = userText.match(
  /[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/i
);

const handledPendingOrder = Boolean(
  pendingOrderAction && orderIdMatch
);

      
if (pendingOrderAction && orderIdMatch) {
  const orderId = orderIdMatch[0];
  const action = pendingOrderAction;

  setPendingOrderAction("");

  if (action === "track") {
    const data = await apiRequest("track-order", {
      order_id: orderId
    });

    reply =
      `📦 ORDER TRACKING\n\n` +
      `Order ID: ${data.order_id}\n` +
      `Status: ${data.status}\n` +
      `Subtotal: ₹${data.subtotal}\n` +
      `Delivery fee: ₹${data.delivery_fee}\n` +
      `Final total: ₹${data.total}`;
  } else if (action === "simulate") {
    const data = await apiRequest("simulate-status", {
      order_id: orderId
    });

    reply =
      `📦 ORDER STATUS UPDATED\n\n` +
      `Order ID: ${orderId}\n` +
      `New status: ${data.status || data.message}`;
  } else if (action === "cancel") {
    const data = await apiRequest("cancel-order", {
      order_id: orderId
    });

    reply =
      `Order cancellation result:\n${data.message || data.status}`;
  }
}

      const isYes = ["yes", "y", "confirm"].includes(lowerText);

      const isNo = ["no", "n", "cancel", "no thanks"].includes(lowerText);
      
      const foodPreferences = [
  "south indian",
  "north indian",
  "chinese",
  "biryani",
  "desserts",
  "dessert",
  "healthy",
  "vegetarian",
  "veg",
  "seafood",
  "street food"
];

const hasFoodPreference = foodPreferences.some(
  preference => lowerText.includes(preference)
);

const availableCities = [
  "bengaluru",
  "mumbai",
  "delhi",
  "hyderabad",
  "chennai",
  "pune"
];

const selectedCity = availableCities.find(city =>
  lowerText.includes(city)
) || "";

      // 1. CANCEL CHECKOUT
      if (handledPendingOrder) {
  // Pending order action was already processed above.
}
else if (currentStage !== "none" && isNo) {
        updateCheckoutStage("none");

        reply =
          "Checkout cancelled successfully.\n\n" +
          "Your cart is still available. You can continue shopping.";
      }

      // 2. HIGH-VALUE ORDER: FIRST CONFIRMATION
      else if (
        currentStage === "high_value_first" &&
        isYes
      ) {
        updateCheckoutStage("high_value_confirm");

        reply =
          `Your order exceeds ${RUPEE}2,000.\n\n` +
          "For your security, an additional confirmation is required.\n\n" +
          "Type YES again to confirm this high-value order or NO to cancel.";
      }

      // 3. PLACE ORDER AFTER REQUIRED CONFIRMATION
      else if (currentStage !== "none" && isYes) {
        if (!cartId) {
          updateCheckoutStage("none");
          throw new Error(
            "Your cart is empty. Please add dishes again."
          );
        }

        const highValueConfirmed =
          currentStage === "high_value_confirm";

        const data = await apiRequest("place-order", {
          cart_id: cartId,
          confirmed: true,
          high_value_confirmed: highValueConfirmed
        });

        reply =
          `${PARTY} ORDER PLACED SUCCESSFULLY!\n\n` +
          `Order ID: ${data.order_id}\n` +
          `Restaurant: ${data.restaurant}\n` +
          `Status: ${data.status}\n` +
          `Subtotal: ${RUPEE}${data.subtotal}\n` +
          `Delivery fee: ${RUPEE}${data.delivery_fee}\n` +
          `Final total: ${RUPEE}${data.total}\n\n` +
          `Thank you for ordering with Twiggy Genie! ${BURGER}`;

        setCartId("");
        updateCheckoutStage("none");
      }

      // 4. YES WITHOUT CHECKOUT
      else if (isYes) {
        reply =
          "Please preview your order first before confirming checkout.";
      }

     // UPDATE ORDER STATUS
else if (/update\s+(my\s+)?order\s+status|simulate\s+order\s+status/i.test(userText)) {
  const orderMatch = userText.match(
    /[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/i
  );

  if (!orderMatch) {
    setPendingOrderAction("simulate");
    reply = "Please provide your Order ID to update its status.";
  } else {
    const data = await apiRequest("simulate-status", {
      order_id: orderMatch[0]
    });

    reply =
      `ORDER STATUS UPDATED\n\n` +
      `Order ID: ${orderMatch[0]}\n` +
      `New Status: ${data.status || data.message}`;
  }
}

// CANCEL ORDER
else if (/cancel\s+(my\s+)?order/i.test(userText)) {
  const orderMatch = userText.match(
    /[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/i
  );

  if (!orderMatch) {
    setPendingOrderAction("cancel");
    reply = "Please provide your Order ID to cancel the order.";
  } else {
    const data = await apiRequest("cancel-order", {
      order_id: orderMatch[0]
    });

    reply = `Order cancellation result:\n${JSON.stringify(data)}`;
  }
}

// TRACK ORDER
else if (/track\s+(my\s+)?order/i.test(userText)) {
  const orderMatch = userText.match(
    /[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/i
  );

  if (!orderMatch) {
    setPendingOrderAction("track");
    reply = "Please provide your Order ID to track your order.";
  } else {
    const data = await apiRequest("track-order", {
      order_id: orderMatch[0]
    });

    reply =
      `📦 ORDER TRACKING\n\n` +
      `Order ID: ${data.order_id}\n` +
      `Status: ${data.status}\n` +
      `Subtotal: ₹${data.subtotal}\n` +
      `Delivery fee: ₹${data.delivery_fee}\n` +
      `Final total: ₹${data.total}`;
  }
}

      // CANCEL ORDER
      else if (/cancel\s+(my\s+)?order/i.test(userText)) {
        const orderMatch = userText.match(
          /[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/i
        );

        if (!orderMatch) {
          reply =
            "Please provide your Order ID.\n\n" +
            "Example: Cancel my order YOUR-ORDER-ID";
        } else {
          const data = await apiRequest("cancel-order", {
            order_id: orderMatch[0]
          });

          reply =
            "Order cancellation request completed.\n\n" +
            `Order ID: ${orderMatch[0]}\n` +
            `Response: ${JSON.stringify(data)}`;
        }
      }

      // 5. TRACK ORDER
      else if (/track\s+(my\s+)?order/i.test(userText)) {
        const orderMatch = userText.match(
          /[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/i
        );

        if (!orderMatch) {
          reply =
            "Please provide your Order ID.\n\n" +
            "Example: Track my order YOUR-ORDER-ID";
        } else {
          const data = await apiRequest("track-order", {
            order_id: orderMatch[0]
          });

          reply =
            "📦 ORDER TRACKING\n\n" +
            `Order ID: ${data.order_id}\n` +
            `Restaurant ID: ${data.restaurant_id}\n` +
            `Status: ${data.status}\n\n`;

          (data.items || []).forEach((item, index) => {
            reply += `${index + 1}. ${item.dish_name}\n`;
            reply += `Quantity: ${item.quantity}\n`;
            reply += `Amount: ${RUPEE}${item.price * item.quantity}\n\n`;
          });

          reply +=
            `Subtotal: ${RUPEE}${data.subtotal}\n` +
            `Delivery fee: ${RUPEE}${data.delivery_fee}\n` +
            `Final total: ${RUPEE}${data.total}`;
        }
      }


      // 5. ADD DISH TO CART
      else if (/add/i.test(userText) && /D\d{4}/i.test(userText)) {
        if (currentStage !== "none") {
          throw new Error(
            "Please confirm or cancel your current checkout first."
          );
        }

        const dishMatch = userText.match(/D\d{4}/i);
        const quantityMatch = userText.match(/quantity\s*(\d+)/i);

        const dishId = dishMatch[0].toUpperCase();

        const quantity = quantityMatch
          ? parseInt(quantityMatch[1], 10)
          : 1;

        const data = await apiRequest("add-to-cart", {
          dish_id: dishId,
          quantity,
          cart_id: cartId
        });

        if (data.cart_id) {
          setCartId(data.cart_id);
        }

        reply =
          `${"\u2705"} DISH ADDED SUCCESSFULLY!\n\n` +
          `Dish: ${data.dish}\n` +
          `Quantity: ${data.quantity}\n` +
          `Cart subtotal: ${RUPEE}${data.subtotal}\n` +
          `Budget: ${RUPEE}${data.budget}\n\n` +
          "You can add another dish or type 'View my cart'.";
      }

      // 6. VIEW CART
      else if (/view\s+(my\s+)?cart|show\s+(my\s+)?cart/i.test(userText)) {
        if (!cartId) {
          reply = "Your cart is empty. Please add a dish first.";
        } else {
          const data = await apiRequest("view-cart", {
            cart_id: cartId
          });

          reply = `${CART} YOUR CART\n\n`;
          reply += `Restaurant: ${data.restaurant}\n\n`;

          (data.items || []).forEach((item, index) => {
            const amount =
              item.total ?? item.price * item.quantity;

            reply += `${index + 1}. ${item.dish_name || item.name}\n`;
            reply += `Quantity: ${item.quantity}\n`;
            reply += `Amount: ${RUPEE}${amount}\n\n`;
          });

          reply += `Subtotal: ${RUPEE}${data.subtotal}\n\n`;
          reply += "Type 'Preview my order' to continue.";
        }
      }

      // 7. PREVIEW ORDER
      else if (/preview|checkout|order summary/i.test(userText)) {
        if (currentStage !== "none") {
          reply =
            "Your checkout is already awaiting confirmation.\n\n" +
            "Type YES to continue or NO to cancel.";
        } else if (!cartId) {
          reply =
            "Your cart is empty. Please add a dish before checkout.";
        } else {
          const data = await apiRequest("preview-order", {
            cart_id: cartId
          });

          const cart = data.cart || {};
          const items = data.items || cart.items || [];

          const subtotal = cart.subtotal ?? data.subtotal;

          reply = `${RECEIPT} ORDER SUMMARY\n\n`;

          items.forEach((item, index) => {
            const amount =
              item.total ?? item.price * item.quantity;

            reply += `${index + 1}. ${item.dish_name || item.name}\n`;
            reply += `Quantity: ${item.quantity}\n`;
            reply += `Amount: ${RUPEE}${amount}\n\n`;
          });

          reply += `Subtotal: ${RUPEE}${subtotal}\n`;
          reply += `Delivery fee: ${RUPEE}${data.delivery_fee}\n`;
          reply += `Final total: ${RUPEE}${data.total}\n`;
          reply += `Your budget: ${RUPEE}${data.budget}\n\n`;

          if (data.confirmation_required) {
            if (data.total > 2000) {
              updateCheckoutStage("high_value_first");
            } else {
              updateCheckoutStage("normal");
            }

            reply +=
              "Would you like to place this order?\n\n" +
              "Type YES to confirm or NO to cancel.";
          } else {
            updateCheckoutStage("none");
            reply += "Your order is ready for checkout.";
          }
        }
      }

      // 8. RESTAURANT MENU
      else if (/menu/i.test(userText) && /R\d{3}/i.test(userText)) {
        if (currentStage !== "none") {
          reply =
            "Please complete or cancel your current checkout first.";
        } else {
          const restaurantMatch = userText.match(/R\d{3}/i);
          const restaurantId = restaurantMatch[0].toUpperCase();

          const data = await apiRequest("menu", {
            restaurant_id: restaurantId
          });

          reply = `${FOOD} MENU FOR ${data.restaurant}\n\n`;
          reply += `Available dishes: ${data.total_dishes}\n\n`;

          (data.menu || []).forEach((dish, index) => {
            reply += `${index + 1}. ${dish.name}\n`;
            reply += `Price: ${RUPEE}${dish.price}\n`;
            reply += `Rating: ${STAR} ${dish.rating}\n`;
            reply += `Spice Level: ${dish.spice_level}/5\n`;
            reply += `Dish ID: ${dish.id}\n\n`;
          });

          if (data.menu.length > 0) {
  reply += `To order, type: Add ${data.menu[0].id} to cart`;
}
        }
      }

      // 9. ASK FOR FOOD PREFERENCE
else if (
  /\b(food|something to eat|anything to eat)\b/i.test(userText) &&
  !hasFoodPreference
) {
  setClarificationPending(true);

  reply =
    "I'd be happy to help you find food! What would you prefer?\n\n" +
    "For example: South Indian, North Indian, Chinese, Biryani, Pizza, or Desserts.";
}


      // 10. RESTAURANT SEARCH
      else {
        if (currentStage !== "none") {
          reply =
            "Please answer YES to confirm your order or NO to cancel checkout.";
        } else {
          let cuisine = foodPreferences.find(preference =>
  lowerText.includes(preference)
) || "";

let searchCity = selectedCity
  ? selectedCity.charAt(0).toUpperCase() + selectedCity.slice(1)
  : "Hyderabad";

if (clarificationPending && selectedCity && pendingCuisine) {
  cuisine = pendingCuisine;

  searchCity = selectedCity
    .split(" ")
    .map(word => word.charAt(0).toUpperCase() + word.slice(1))
    .join(" ");
}

if (cuisine === "dessert" || cuisine === "desserts") {
  cuisine = "Desserts";
} else if (cuisine) {
  cuisine = cuisine
    .split(" ")
    .map(word => word.charAt(0).toUpperCase() + word.slice(1))
    .join(" ");
}

if (clarificationPending && selectedCity && pendingCuisine) {
  setClarificationPending(false);
  setPendingCuisine("");
}
          const data = await apiRequest("search", {
  cuisine,
  city: searchCity
});

          if (data.restaurants?.length > 0) {
            reply =
              `I found ${data.total_restaurants} restaurants in ${data.city}! ${FOOD}\n\n`;

            data.restaurants.forEach((restaurant, index) => {
              reply += `${index + 1}. ${restaurant.name}\n`;
              reply += `Cuisine: ${restaurant.cuisine}\n`;
              reply += `Rating: ${STAR} ${restaurant.rating}\n`;
              reply += `Restaurant ID: ${restaurant.id}\n\n`;
            });

            if (data.restaurants.length > 0) {
  reply += `Explore a menu by typing: Show menu for ${data.restaurants[0].id}`;
}
          } else {
  if (cuisine === "Desserts") {
  setPendingCuisine(cuisine);
  setClarificationPending(true);

  reply =
    "Sorry! There are currently no open dessert restaurants in " +
    `${data.city}.\n\n` +
    "Dessert restaurants are available in Bengaluru, Delhi, and Pune.\n\n" +
    "Would you like to explore desserts in another city?";
} else {
    reply =
      `Sorry! I couldn't find any open ${cuisine || "matching"} restaurants in ${data.city}.`;
  }
}
        }
      }

      addReply(reply);

    } catch (error) {
      console.error("Genie API Error:", error);
      addReply(`Sorry! ${error.message}`);
    } finally {
      setLoading(false);
    }
  }

  function startNewChat() {
    setMessages([
      {
        role: "assistant",
        text: `Hi! I'm Twiggy Genie ${BURGER} What would you like to eat today?`
      }
    ]);

    setMessage("");
    updateCheckoutStage("none");
  }

  return (
    <div className="app">
      <aside className="sidebar">
        <h2>{`${FOOD} Twiggy Genie`}</h2>

        <button className="new-chat" onClick={startNewChat}>
          + New Chat
        </button>

        <div className="sidebar-bottom">
          <p>AI Food Ordering Assistant</p>
          <small>Powered by MCP</small>
        </div>
      </aside>

      <main className="main">
        <header className="header">
          <div>
            <h2>{`${BURGER} Twiggy Genie`}</h2>
            <p>Your personal AI food assistant</p>
          </div>

          <span className="status">
            {"\u25CF Online"}
          </span>
        </header>

        <section className="chat-area">
          <div className="welcome">
            <div className="welcome-icon">{FOOD}</div>

            <h1>What are you craving today?</h1>

            <p>
              Tell me what you want.
              I'll help you find the perfect meal.
            </p>
          </div>

          <div className="messages">
            {messages.map((item, index) => (
              <div
                key={index}
                className={`message ${item.role}`}
              >
                {item.text}
              </div>
            ))}

            {loading && (
              <div className="message assistant">
                Processing your request... {CART}
              </div>
            )}
          </div>

          <div className="suggestions">
            {suggestions.map(item => (
              <button
                key={item}
                onClick={() => sendMessage(item)}
                disabled={loading}
              >
                {item}
              </button>
            ))}
          </div>
        </section>

        <footer className="chat-footer">
          <div className="input-box">
            <input
              type="text"
              placeholder="Ask Twiggy Genie anything about food..."
              value={message}
              onChange={event => setMessage(event.target.value)}
              onKeyDown={event => {
                if (event.key === "Enter") {
                  sendMessage();
                }
              }}
            />

            <button
              onClick={() => sendMessage()}
              disabled={loading}
            >
              {"\u27A4"}
            </button>
          </div>

          <small>
            AI-powered food ordering {"\u2022"} Secure checkout
          </small>
        </footer>
      </main>
    </div>
  );
}

export default App;

