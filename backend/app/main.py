from sqlalchemy import func
from fastapi import FastAPI, Depends, HTTPException, status, BackgroundTasks, Query, Header, Path, Request
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from datetime import datetime, timezone, timedelta

# IST = UTC+5:30  — all timestamps stored in IST
_IST = timezone(timedelta(hours=5, minutes=30))

def now_ist() -> datetime:
    """Return current datetime in IST (naive, for DB storage)."""
    return datetime.now(_IST).replace(tzinfo=None)
from typing import Any, Dict

from fastapi.middleware.cors import CORSMiddleware
import stripe
import os

from app.database import get_db, SessionLocal
from app.models import User, Product, ProductVariant, Cart, Order, OrderItem, Address, Category, CartItem, Payment as PaymentModel, Coupon, UserCouponUsage
from app.validators import UserRegisterValidator, UserLoginValidator, AddCartValidator, AddressCreateValidator, OrderItemCreateValidator, AddOrderItemSchema, PaymentCreateValidator
from base.utils import (
    send_welcome_email,
    send_order_confirmation_email,
    create_access_token,
    create_refresh_token,
    verify_token,
)

from uuid import UUID, uuid4

from fastapi.staticfiles import StaticFiles



_BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_IMAGES_DIR       = os.environ.get("IMAGES_DIR",       os.path.join(_BACKEND_DIR, "images"))
_MODEL_IMAGES_DIR = os.environ.get("MODEL_IMAGES_DIR", os.path.join(_BACKEND_DIR, "model_images"))

app = FastAPI()

# Create directories if they don't exist so StaticFiles doesn't crash on startup
os.makedirs(_IMAGES_DIR,       exist_ok=True)
os.makedirs(_MODEL_IMAGES_DIR, exist_ok=True)

app.mount("/images",       StaticFiles(directory=_IMAGES_DIR),       name="images")
app.mount("/model_images", StaticFiles(directory=_MODEL_IMAGES_DIR), name="model_images")


def fix_image_url(image: str, request: Request) -> str:
    """
    Rewrite stored image URLs to use the actual request host.
    DB stores: http://localhost:8000/images/foo.png
    Returns:   https://your-backend.onrender.com/images/foo.png
    """
    if not image:
        return image
    # Extract just the path portion (/images/foo.png)
    import re
    match = re.search(r'(/images/.+)', image)
    if match:
        return str(request.base_url).rstrip("/") + match.group(1)
    return image

# Stripe setup — key must be set via STRIPE_SECRET_KEY environment variable
stripe.api_key = os.getenv("STRIPE_SECRET_KEY")
if not stripe.api_key:
    raise RuntimeError("STRIPE_SECRET_KEY environment variable is not set")

# Auto-create all tables on startup
from app.database import engine as db_engine
from app.models import Base as AppBase
AppBase.metadata.create_all(bind=db_engine)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:3001",
        "https://ecommerce-frontend-gfym.onrender.com",
        "https://ecommerce-admin-9cfs.onrender.com",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

pwd_context = None  # replaced by direct bcrypt usage below

def hash_password(password: str) -> str:
    import bcrypt
    return bcrypt.hashpw(password[:72].encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    import bcrypt
    try:
        return bcrypt.checkpw(plain_password[:72].encode("utf-8"), hashed_password.encode("utf-8"))
    except Exception:
        return False

@app.on_event("startup")
def create_default_user():
    """Ensure a default admin user always exists with correct credentials."""
    db = SessionLocal()
    try:
        admin = db.query(User).filter(User.email == "admin@example.com").first()
        if not admin:
            now = now_ist()
            user = User(
                email="admin@example.com",
                full_name="Admin",
                mobile_no="0000000000",
                password_hash=hash_password("li123"),
                created_at=now,
                updated_at=now,
                is_deleted=False,
                is_admin=True,
            )
            db.add(user)
            db.commit()
        else:
            # Always reset password hash and ensure is_admin=True
            # This fixes stale hashes from old passlib format
            admin.password_hash = hash_password("admin123")
            admin.is_admin = True
            admin.is_deleted = False
            db.commit()
    finally:
        db.close()


@app.on_event("startup")
def preload_search_models():
    """Pre-load CLIP and clothing detector at startup to avoid timeout on first search."""
    try:
        from app.clip_model.clothing_detector import _get_model
        _get_model()
        print("[STARTUP] Clothing detector loaded.")
    except Exception as e:
        print(f"[STARTUP] Clothing detector load failed: {e}")

    try:
        CLIP_EMBEDDINGS_PATH = os.path.join(os.path.dirname(__file__), "clip_model", "clip_variant_embeddings.npz")
        if os.path.exists(CLIP_EMBEDDINGS_PATH):
            from app.clip_model.inference import get_inference_model
            get_inference_model()
            print("[STARTUP] CLIP model loaded.")
        else:
            print("[STARTUP] CLIP embeddings not found, skipping preload.")
    except Exception as e:
        print(f"[STARTUP] CLIP model load failed: {e}")

def get_current_user(authorization: str = Header(...)) -> Dict[str, Any]:
    """
    Extract and verify JWT access token from Authorization header
    """
    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authorization header",
        )

    token = authorization.split(" ")[1]
    payload = verify_token(token, expected_type="access")
    return payload


@app.post("/register", status_code=status.HTTP_201_CREATED)
def register_user(
    payload: UserRegisterValidator,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    user_exists = db.query(User).filter(User.email == payload.email).first()
    if user_exists:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already exists",
        )

    current_time = now_ist()

    user = User(
        email=payload.email,
        password_hash=hash_password(payload.password),
        mobile_no=payload.mobile_no,
        full_name=payload.full_name,
        created_at=current_time,
        updated_at=current_time,
        is_deleted=False,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    # Create Stripe Customer and store customer ID
    try:
        customer = stripe.Customer.create(
            email=user.email,
            name=user.full_name,
            metadata={"user_id": str(user.user_id)}
        )
        user.stripe_customer_id = customer.id
        db.commit()
    except Exception:
        pass  # Non-blocking: user is created even if Stripe fails

    background_tasks.add_task(
        send_welcome_email,
        user.email,
        user.full_name,
    )

    return {
        "message": "User registered successfully",
        "user_id": user.user_id,
    }


@app.post("/login", status_code=status.HTTP_200_OK)
def login_user(payload: UserLoginValidator, db: Session = Depends(get_db)):
    user = (
        db.query(User)
        .filter(
            User.email == payload.email,
            User.is_deleted == False,
        )
        .first()
    )

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not registered",
        )

    if not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password does not match",
        )

    # Convert UUID to string before passing to token
    user_id_str = str(user.user_id)

    access_token = create_access_token(
        user_id=user_id_str,
        email=user.email,
    )

    refresh_token = create_refresh_token(
        user_id=user_id_str,
        email=user.email,
    )

    return {
        "message": f"Hello {user.full_name}, login successful",
        "access_token": access_token,
        "refresh_token": refresh_token,
        "user_id": user_id_str,  # Send as string
    }


@app.get("/products", status_code=status.HTTP_200_OK) 
def get_products(
    request: Request,
    page: int = Query(1, ge=1),
    limit: int = Query(100, ge=1),
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user),
):
    offset = (page - 1) * limit

    total_products = (
        db.query(Product)
        .filter(Product.is_deleted == False)
        .count()
    )

    products = (
        db.query(Product)
        .filter(Product.is_deleted == False)
        .offset(offset)
        .limit(limit)
        .all()
    )

    result = []

    for product in products:
        variants = (
            db.query(ProductVariant)
            .filter(
                ProductVariant.product_id == product.product_id,
                ProductVariant.is_deleted == False,
            )
            .all()
        )

        result.append({
            "product_id": str(product.product_id),  # Convert UUID to string
            "name": product.name,
            "description": product.description,
            "stock_quantity": product.stock_quantity,
            "variants": [
                {
                    "variant_id": str(v.variant_id),  # Convert UUID to string
                    "size": v.size,
                    "color": v.color,
                    "price": float(v.price),
                    "image": fix_image_url(v.image, request),
                }
                for v in variants
            ],
        })

    return {
        "page": page,
        "limit": limit,
        "total": total_products,
        "products": result,
    }

@app.post("/address", status_code=status.HTTP_201_CREATED)
def add_address(
    payload: AddressCreateValidator,
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    address = Address(
        user_id=user["user_id"],
        street_address=payload.street_address,
        city=payload.city,
        state=payload.state,
        pin_code=payload.pin_code,
        landmark=payload.landmark,
        is_primary=payload.is_primary,
    )

    db.add(address)
    db.commit()
    db.refresh(address)

    return {
        "message": "Address added",
        "address_id": str(address.address_id),
    }

@app.get("/address", status_code=status.HTTP_200_OK)
def view_addresses(db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    user_id = user["user_id"]
    addresses = db.query(Address).filter(Address.user_id == user_id, Address.is_deleted == False).all()
    return [{
        "address_id": str(a.address_id),
        "street_address": a.street_address,
        "city": a.city,
        "state": a.state,
        "pin_code": a.pin_code,
        "landmark": a.landmark,
        "is_primary": a.is_primary
    } for a in addresses]

@app.put("/address/{address_id}", status_code=status.HTTP_200_OK)
def update_address(address_id: UUID, payload: AddressCreateValidator, db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    user_id = user["user_id"]
    address = db.query(Address).filter(Address.address_id == address_id, Address.user_id == user_id).first()
    if not address:
        raise HTTPException(status_code=404, detail="Address not found")
    address.street_address = payload.street_address
    address.city = payload.city
    address.state = payload.state
    address.pin_code = payload.pin_code
    address.landmark = payload.landmark
    # If making this address primary, unset previous primary
    if payload.is_primary:
        db.query(Address).filter(Address.user_id == user_id, Address.is_primary == True, Address.address_id != address_id).update({Address.is_primary: False})
    address.is_primary = payload.is_primary
    db.commit()
    db.refresh(address)
    return {"message": "Address updated", "address_id": str(address.address_id)}

# Set address as primary (toggle)
from uuid import UUID as UUIDType
@app.put("/address/{address_id}/primary", status_code=status.HTTP_200_OK)
def set_primary_address(address_id: UUIDType, db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    user_id = user["user_id"]
    address = db.query(Address).filter(Address.address_id == address_id, Address.user_id == user_id, Address.is_deleted == False).first()
    if not address:
        raise HTTPException(status_code=404, detail="Address not found")
    # Unset previous primary
    db.query(Address).filter(Address.user_id == user_id, Address.is_primary == True, Address.address_id != address_id).update({Address.is_primary: False})
    address.is_primary = True
    db.commit()
    db.refresh(address)
    return {"message": "Primary address set", "address_id": str(address.address_id)}

@app.delete("/address/{address_id}", status_code=status.HTTP_200_OK)
def delete_address(address_id: UUID, db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    user_id = user["user_id"]
    address = db.query(Address).filter(Address.address_id == address_id, Address.user_id == user_id).first()
    if not address:
        raise HTTPException(status_code=404, detail="Address not found")
    address.is_deleted = True
    db.commit()
    return {"message": "Address deleted (soft)"}

@app.post("/add_cart", status_code=status.HTTP_201_CREATED)
def add_cart(
    payload: AddCartValidator,
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    # Use user_id from JWT, ignore payload.user_id for security
    user_id = user["user_id"]
    print(f"[DEBUG] /add_cart user_id: {user_id}")

    # Find or create cart for user
    cart = db.query(Cart).filter(Cart.user_id == user_id).first()
    if not cart:
        cart = Cart(user_id=user_id)
        db.add(cart)
        db.commit()
        db.refresh(cart)
    print(f"[DEBUG] /add_cart cart_id: {cart.cart_id}")

    # Check product stock
    product = db.query(Product).filter(Product.product_id == payload.product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    if product.stock_quantity <= 0:
        raise HTTPException(status_code=400, detail="Sorry! Stock is not available at this time.")

    # Decrement stock
    product.stock_quantity -= 1
    db.commit()

    # If variant already in cart, increment quantity instead of adding new row
    existing_item = db.query(CartItem).filter(
        CartItem.cart_id == cart.cart_id,
        CartItem.variant_id == payload.variant_id,
        CartItem.is_deleted == False
    ).first()

    if existing_item:
        existing_item.quantity += payload.quantity
        db.commit()
        db.refresh(existing_item)
        return {
            "message": "Cart item quantity updated",
            "cart_id": str(cart.cart_id),
            "cart_item_id": str(existing_item.cart_item_id),
            "new_stock_quantity": product.stock_quantity,
        }

    # Add item to cart_item
    cart_item = CartItem(
        cart_id=cart.cart_id,
        product_id=payload.product_id,
        variant_id=payload.variant_id,
        quantity=payload.quantity,
        is_deleted=False,
    )
    db.add(cart_item)
    db.commit()
    db.refresh(cart_item)
    print(f"[DEBUG] /add_cart cart_item_id: {cart_item.cart_item_id}, product_id: {cart_item.product_id}, variant_id: {cart_item.variant_id}, quantity: {cart_item.quantity}")

    return {
        "message": "Item added to cart",
        "cart_id": str(cart.cart_id),
        "cart_item_id": str(cart_item.cart_item_id),
        "new_stock_quantity": product.stock_quantity,
    }

from fastapi import Response
# ------------------------------------------------------------------
# VIEW CART ENDPOINT
# ------------------------------------------------------------------
from sqlalchemy.orm import joinedload

@app.get("/cart/view", status_code=status.HTTP_200_OK)
def view_cart(request: Request, db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    user_id = user["user_id"]
    print(f"[DEBUG] /cart/view user_id: {user_id}")
    cart = db.query(Cart).filter(Cart.user_id == user_id).first()
    print(f"[DEBUG] /cart/view cart: {cart}")
    if not cart:
        print("[DEBUG] /cart/view: No cart found for user.")
        return {"items": []}
    cart_items = db.query(CartItem).filter(CartItem.cart_id == cart.cart_id, CartItem.is_deleted == False).all()
    print(f"[DEBUG] /cart/view cart_items: {[{'cart_item_id': str(i.cart_item_id), 'product_id': str(i.product_id), 'variant_id': str(i.variant_id), 'quantity': i.quantity, 'is_deleted': i.is_deleted} for i in cart_items]}")
    import sys
    sys.stdout.flush()
    items = []
    for item in cart_items:
        product = db.query(Product).filter(Product.product_id == item.product_id).first()
        variant = db.query(ProductVariant).filter(ProductVariant.variant_id == item.variant_id).first()
        items.append({
            "cart_item_id": str(item.cart_item_id),
            "product_id": str(item.product_id),
            "variant_id": str(item.variant_id),
            "quantity": item.quantity,
            "product": {
                "name": product.name if product else None,
                "description": product.description if product else None,
                "image": fix_image_url(variant.image, request) if variant else None,
            } if product else None,
            "variant": {
                "size": variant.size if variant else None,
                "color": variant.color if variant else None,
                "price": float(variant.price) if variant and variant.price else None,
                "image": fix_image_url(variant.image, request) if variant else None,
            } if variant else None,
        })
    print(f"[DEBUG] /cart/view response items: {items}")
    return {"items": items}

# ------------------------------------------------------------------
# UPDATE CART ITEM ENDPOINT
# ------------------------------------------------------------------
@app.put("/cart/item/{cart_item_id}", status_code=status.HTTP_200_OK)
def update_cart_item(cart_item_id: str, quantity: int, db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    user_id = user["user_id"]
    cart_item = db.query(CartItem).join(Cart).filter(CartItem.cart_item_id == cart_item_id, Cart.user_id == user_id, CartItem.is_deleted == False).first()
    if not cart_item:
        raise HTTPException(status_code=404, detail="Cart item not found")
    cart_item.quantity = quantity
    db.commit()
    db.refresh(cart_item)
    return {"message": "Cart item updated", "cart_item_id": str(cart_item.cart_item_id), "quantity": cart_item.quantity}

# ------------------------------------------------------------------
# DELETE CART ITEM ENDPOINT
# ------------------------------------------------------------------
@app.delete("/cart/item/{cart_item_id}", status_code=status.HTTP_200_OK)
def delete_cart_item(cart_item_id: str, db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    user_id = user["user_id"]
    cart_item = db.query(CartItem).join(Cart).filter(CartItem.cart_item_id == cart_item_id, Cart.user_id == user_id, CartItem.is_deleted == False).first()
    if not cart_item:
        raise HTTPException(status_code=404, detail="Cart item not found")
    cart_item.is_deleted = True
    db.commit()
    return {"message": "Cart item soft deleted"}

# ------------------------------------------------------------------
# CLEAR CART ENDPOINT
# ------------------------------------------------------------------
@app.delete("/cart/clear", status_code=status.HTTP_200_OK)
def clear_cart(db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    user_id = user["user_id"]
    cart = db.query(Cart).filter(Cart.user_id == user_id).first()
    if not cart:
        return {"message": "Cart already empty"}
    cart_items = db.query(CartItem).filter(CartItem.cart_id == cart.cart_id, CartItem.is_deleted == False).all()
    for item in cart_items:
        item.is_deleted = True
    db.commit()
    return {"message": "Cart cleared (soft delete)"}


from fastapi import Body
from decimal import Decimal

@app.post("/add_order")
def add_order(
    body: dict = Body(...),
    background_tasks: BackgroundTasks = None,
    db: Session = Depends(get_db)
):
    user_id = body.get("user_id")
    address_id = body.get("address_id")
    items = body.get("items", [])
    total_amount = Decimal(str(body.get("total_amount", 0)))
    if not user_id or not address_id or not items:
        raise HTTPException(status_code=400, detail="Missing user_id, address_id, or items")

    # Validate address belongs to user and is not deleted
    address = db.query(Address).filter(
        Address.address_id == address_id,
        Address.user_id == user_id,
        Address.is_deleted == False
    ).first()
    if not address:
        raise HTTPException(status_code=400, detail="Invalid address_id: address not found or does not belong to user")

    # Idempotency guard: if a pending order with same user+address+amount was
    # created in the last 60 seconds, return it instead of creating a duplicate.
    recent_cutoff = now_ist() - timedelta(seconds=60)
    existing_order = db.query(Order).filter(
        Order.user_id == user_id,
        Order.address_id == address_id,
        Order.total_amount == total_amount,
        Order.order_status == "pending",
        Order.is_deleted == False,
        Order.created_at >= recent_cutoff,
    ).first()
    if existing_order:
        return {
            "message": "Order already exists",
            "order_id": str(existing_order.order_id),
            "order_number": existing_order.order_number,
            "order_status": existing_order.order_status,
            "total_amount": float(existing_order.total_amount),
        }

    # Generate unique 7-char alphanumeric order number
    import random, string
    def generate_order_number():
        chars = string.ascii_uppercase + string.digits
        while True:
            code = ''.join(random.choices(chars, k=7))
            if not db.query(Order).filter(Order.order_number == code).first():
                return code

    order = Order(
        order_id=uuid4(),
        user_id=user_id,
        address_id=address_id,
        total_amount=total_amount,
        order_status="pending",
        order_number=generate_order_number(),
        created_at=now_ist(),
        updated_at=now_ist(),
        is_deleted=False
    )
    db.add(order)
    db.flush()  # get order_id before commit

    for item in items:
        db.add(OrderItem(
            order_id=order.order_id,
            variant_id=item["variant_id"],
            quantity=item["quantity"],
            price_at_purchase=Decimal(str(item["price_at_purchase"]))
        ))

    db.commit()
    db.refresh(order)

    return {
        "message": "Order created successfully",
        "order_id": str(order.order_id),
        "order_number": order.order_number,
        "order_status": order.order_status,
        "total_amount": float(order.total_amount)
    }

@app.get("/view_order/{user_id}")
def view_order(user_id: UUID, db: Session = Depends(get_db)):
    orders = (
        db.query(Order)
        .filter(
            Order.user_id == user_id,
            Order.is_deleted == False
        )
        .order_by(Order.created_at.desc())
        .all()
    )

    if not orders:
        raise HTTPException(status_code=404, detail="No orders found")

    # For each order, include only order_items where is_deleted == False
    result = []
    for order in orders:
        order_items = db.query(OrderItem).filter(OrderItem.order_id == order.order_id, OrderItem.is_deleted == False).all()
        result.append({
            "order_id": str(order.order_id),
            "user_id": str(order.user_id),
            "address_id": str(order.address_id),
            "total_amount": float(order.total_amount),
            "order_status": order.order_status,
            "created_at": order.created_at.isoformat() if order.created_at else None,
            "order_items": [
                {
                    "order_item_id": str(item.order_item_id),
                    "variant_id": str(item.variant_id),
                    "quantity": item.quantity,
                    "price_at_purchase": float(item.price_at_purchase),
                    "is_deleted": item.is_deleted
                }
                for item in order_items
            ]
        })
    return result

@app.put("/update_order/{user_id}")
def update_order(user_id: UUID, db: Session = Depends(get_db)):
    orders = (
        db.query(Order)
        .filter(
            Order.user_id == user_id,
            Order.is_deleted == False
        )
        .all()
    )

    if not orders:
        raise HTTPException(status_code=404, detail="No orders found to update")

    for order in orders:
        order.order_status = "completed"
        order.updated_at = now_ist()

    db.commit()

    return {
        "message": "Order status updated to completed",
        "user_id": user_id
    }

@app.delete("/delete_order/{user_id}")
def delete_order(user_id: UUID, db: Session = Depends(get_db)):
    orders = (
        db.query(Order)
        .filter(
            Order.user_id == user_id,
            Order.is_deleted == False
        )
        .all()
    )

    if not orders:
        raise HTTPException(status_code=404, detail="No orders found to delete")

    for order in orders:
        order.is_deleted = True
        order.updated_at = now_ist()

    db.commit()

    return {
        "message": "Orders soft deleted successfully",
        "user_id": user_id
    }

@app.post("/add_order_item")
def add_order_item(payload: AddOrderItemSchema, db: Session = Depends(get_db)):
    order_item = OrderItem(
        order_item_id=uuid4(),
        order_id=payload.order_id,
        variant_id=payload.variant_id,
        quantity=payload.quantity,
        price_at_purchase=payload.price_at_purchase,
        created_at=now_ist(),
        is_deleted=False
    )

    db.add(order_item)
    db.commit()
    db.refresh(order_item)

    return {
        "message": "Order item added successfully",
        "order_item_id": order_item.order_item_id
    }

@app.get("/view_order_item/{order_id}")
def view_order_item(order_id: UUID, db: Session = Depends(get_db)):
    items = (
        db.query(OrderItem)
        .filter(
            OrderItem.order_id == order_id,
            OrderItem.is_deleted == False
        )
        .all()
    )

    if not items:
        raise HTTPException(status_code=404, detail="No order items found")

    return items

@app.delete("/delete_order_item/{order_item_id}")
def delete_order_item(order_item_id: UUID, db: Session = Depends(get_db)):
    item = (
        db.query(OrderItem)
        .filter(
            OrderItem.order_item_id == order_item_id,
            OrderItem.is_deleted == False
        )
        .first()
    )

    if not item:
        raise HTTPException(status_code=404, detail="Order item not found")

    item.is_deleted = True

    db.commit()

    return {
        "message": "Order item deleted successfully",
        "order_item_id": order_item_id
    }

@app.put("/order_item/{order_item_id}/cancel", status_code=200)
def cancel_order_item(order_item_id: UUID, db: Session = Depends(get_db)):
    order_item = db.query(OrderItem).filter(OrderItem.order_item_id == order_item_id).first()
    if not order_item:
        raise HTTPException(status_code=404, detail="Order item not found")

    order = db.query(Order).filter(Order.order_id == order_item.order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    # Calculate proportional refund based on actual paid amount (after coupon)
    all_items = db.query(OrderItem).filter(OrderItem.order_id == order_item.order_id).all()
    items_total = sum(float(i.price_at_purchase) * i.quantity for i in all_items)
    item_original = float(order_item.price_at_purchase) * order_item.quantity
    # Proportional refund = (item_original / items_total) * order.total_amount
    item_refund_amount = (item_original / items_total) * float(order.total_amount) if items_total > 0 else item_original

    order_item.is_deleted = True
    db.flush()

    # Restore product stock
    variant = db.query(ProductVariant).filter(ProductVariant.variant_id == order_item.variant_id).first()
    if variant:
        product = db.query(Product).filter(Product.product_id == variant.product_id).first()
        if product and product.stock_quantity is not None:
            product.stock_quantity += order_item.quantity

    # Check remaining items
    remaining = db.query(OrderItem).filter(
        OrderItem.order_id == order_item.order_id,
        OrderItem.is_deleted == False
    ).count()

    if remaining == 0:
        order.order_status = "cancelled"
        order.updated_at = now_ist()

    # Find original successful payment
    original_payment = db.query(PaymentModel).filter(
        PaymentModel.order_id == order_item.order_id,
        PaymentModel.payment_status == "success"
    ).first()

    if original_payment and original_payment.stripe_payment_intent_id:
        try:
            refund_amount_paise = int(item_refund_amount * 100)
            refund = stripe.Refund.create(
                payment_intent=original_payment.stripe_payment_intent_id,
                amount=refund_amount_paise,
                reason="requested_by_customer"
            )
            # Create new payment entry for this refund
            db.add(PaymentModel(
                order_id=order_item.order_id,
                user_id=original_payment.user_id,
                amount=round(item_refund_amount, 2),
                transaction_id=abs(hash(refund.id)) % (10**9),
                payment_status="refunded",
                stripe_payment_intent_id=original_payment.stripe_payment_intent_id,
                stripe_refund_id=refund.id,
                refund_status=refund.status
            ))
        except stripe.error.StripeError as e:
            # Stripe refund failed — create DB entry to track it
            db.add(PaymentModel(
                order_id=order_item.order_id,
                user_id=original_payment.user_id if original_payment else None,
                amount=round(item_refund_amount, 2),
                transaction_id=abs(hash(str(order_item_id) + "refund")) % (10**9),
                payment_status="failed",
                stripe_payment_intent_id=original_payment.stripe_payment_intent_id if original_payment else None,
                refund_status="failed"
            ))

    db.commit()
    return {"message": "Order item cancelled", "order_item_id": str(order_item_id), "refund_amount": round(item_refund_amount, 2)}

@app.get("/variant/{variant_id}")
def get_variant_details(request: Request, variant_id: str, db: Session = Depends(get_db)):
    variant = db.query(ProductVariant).filter(ProductVariant.variant_id == variant_id).first()
    if not variant:
        raise HTTPException(status_code=404, detail="Variant not found")
    product = db.query(Product).filter(Product.product_id == variant.product_id).first()
    return {
        "variant_id": str(variant.variant_id),
        "product_name": product.name if product else None,
        "color": variant.color,
        "size": variant.size,
        "price": float(variant.price) if variant.price else None,
        "image": fix_image_url(variant.image, request),
    }

# ------------------------------------------------------------------
# ADMIN ENDPOINTS
# ------------------------------------------------------------------

def get_current_admin(authorization: str = Header(...)) -> Dict[str, Any]:
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header")
    token = authorization.split(" ")[1]
    payload = verify_token(token, expected_type="access")
    if not payload.get("is_admin"):
        raise HTTPException(status_code=403, detail="Admin access required")
    return payload

@app.get("/admin/reset-password-temp", status_code=200)
def reset_admin_password_temp(db: Session = Depends(get_db)):
    """Temporary endpoint to reset admin password. Remove after use."""
    admin = db.query(User).filter(User.email == "admin@example.com").first()
    if not admin:
        return {"message": "Admin not found"}
    admin.password_hash = hash_password("admin123")
    admin.is_admin = True
    admin.is_deleted = False
    db.commit()
    return {"message": "Admin password reset to admin123"}

@app.post("/admin/login", status_code=200)
def admin_login(payload: UserLoginValidator, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email, User.is_deleted == False, User.is_admin == True).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid admin credentials")
    user_id_str = str(user.user_id)
    access_token = create_access_token(user_id=user_id_str, email=user.email, extra={"is_admin": True})
    return {"access_token": access_token, "user_id": user_id_str, "full_name": user.full_name}

@app.get("/admin/dashboard", status_code=200)
def admin_dashboard(db: Session = Depends(get_db), admin: dict = Depends(get_current_admin)):
    return {
        "total_users": db.query(User).filter(User.is_deleted == False, User.is_admin == False).count(),
        "total_products": db.query(Product).filter(Product.is_deleted == False).count(),
        "total_orders": db.query(Order).filter(Order.is_deleted == False).count(),
        "total_revenue": float(db.query(func.sum(Order.total_amount)).filter(Order.is_deleted == False, Order.order_status == "success").scalar() or 0),
    }

@app.get("/admin/users", status_code=200)
def admin_get_users(db: Session = Depends(get_db), admin: dict = Depends(get_current_admin)):
    users = db.query(User).filter(User.is_deleted == False, User.is_admin == False).all()
    return [{"user_id": str(u.user_id), "full_name": u.full_name, "email": u.email, "mobile_no": u.mobile_no} for u in users]

@app.get("/admin/products", status_code=200)
def admin_get_products(db: Session = Depends(get_db), admin: dict = Depends(get_current_admin)):
    products = db.query(Product).filter(Product.is_deleted == False).all()
    result = []
    for p in products:
        variants = db.query(ProductVariant).filter(ProductVariant.product_id == p.product_id, ProductVariant.is_deleted == False).all()
        result.append({
            "product_id": str(p.product_id), "name": p.name, "description": p.description,
            "stock_quantity": p.stock_quantity, "is_active": p.is_active,
            "variants": [{"variant_id": str(v.variant_id), "size": v.size, "color": v.color, "price": float(v.price), "image": v.image} for v in variants]
        })
    return result

from pydantic import BaseModel as PydanticBase
from typing import List, Optional

class VariantSchema(PydanticBase):
    size: str
    color: str
    price: float
    image: Optional[str] = None

class ProductCreateSchema(PydanticBase):
    name: str
    description: Optional[str] = None
    stock_quantity: int
    category_id: str
    variants: List[VariantSchema] = []

class ProductUpdateSchema(PydanticBase):
    name: Optional[str] = None
    description: Optional[str] = None
    stock_quantity: Optional[int] = None
    is_active: Optional[bool] = None

@app.post("/admin/products", status_code=201)
def admin_create_product(payload: ProductCreateSchema, db: Session = Depends(get_db), admin: dict = Depends(get_current_admin)):
    product = Product(
        product_id=uuid4(), category_id=payload.category_id, name=payload.name,
        description=payload.description, stock_quantity=payload.stock_quantity, is_active=True,
        created_at=now_ist(), updated_at=now_ist(), is_deleted=False
    )
    db.add(product)
    db.flush()
    for v in payload.variants:
        db.add(ProductVariant(
            variant_id=uuid4(), product_id=product.product_id,
            size=v.size, color=v.color, price=v.price, image=v.image,
            created_at=now_ist(), updated_at=now_ist(), is_deleted=False
        ))
    db.commit()
    return {"message": "Product created", "product_id": str(product.product_id)}

@app.put("/admin/products/{product_id}", status_code=200)
def admin_update_product(product_id: UUID, payload: ProductUpdateSchema, db: Session = Depends(get_db), admin: dict = Depends(get_current_admin)):
    product = db.query(Product).filter(Product.product_id == product_id, Product.is_deleted == False).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    if payload.name is not None: product.name = payload.name
    if payload.description is not None: product.description = payload.description
    if payload.stock_quantity is not None: product.stock_quantity = payload.stock_quantity
    if payload.is_active is not None: product.is_active = payload.is_active
    product.updated_at = now_ist()
    db.commit()
    return {"message": "Product updated"}

@app.delete("/admin/products/{product_id}", status_code=200)
def admin_delete_product(product_id: UUID, db: Session = Depends(get_db), admin: dict = Depends(get_current_admin)):
    product = db.query(Product).filter(Product.product_id == product_id, Product.is_deleted == False).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    product.is_deleted = True
    product.updated_at = now_ist()
    db.commit()
    return {"message": "Product deleted"}

@app.get("/admin/orders", status_code=200)
def admin_get_orders(db: Session = Depends(get_db), admin: dict = Depends(get_current_admin)):
    orders = db.query(Order).filter(Order.is_deleted == False).order_by(Order.created_at.desc()).all()
    result = []
    for o in orders:
        user = db.query(User).filter(User.user_id == o.user_id).first()
        items = db.query(OrderItem).filter(OrderItem.order_id == o.order_id, OrderItem.is_deleted == False).all()
        result.append({
            "order_id": str(o.order_id), "user_email": user.email if user else None,
            "total_amount": float(o.total_amount), "order_status": o.order_status,
            "created_at": o.created_at.isoformat() if o.created_at else None,
            "items_count": len(items)
        })
    return result

class OrderStatusSchema(PydanticBase):
    order_status: str

@app.put("/admin/orders/{order_id}", status_code=200)
def admin_update_order_status(order_id: UUID, payload: OrderStatusSchema, db: Session = Depends(get_db), admin: dict = Depends(get_current_admin)):
    order = db.query(Order).filter(Order.order_id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    order.order_status = payload.order_status
    order.updated_at = now_ist()
    db.commit()
    return {"message": "Order status updated"}

@app.delete("/admin/orders/{order_id}", status_code=200)
def admin_delete_order(order_id: UUID, db: Session = Depends(get_db), admin: dict = Depends(get_current_admin)):
    order = db.query(Order).filter(Order.order_id == order_id, Order.is_deleted == False).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    order.is_deleted = True
    order.updated_at = now_ist()
    db.commit()
    return {"message": "Order deleted"}

@app.delete("/admin/users/{user_id}", status_code=200)
def admin_delete_user(user_id: UUID, db: Session = Depends(get_db), admin: dict = Depends(get_current_admin)):
    user = db.query(User).filter(User.user_id == user_id, User.is_deleted == False).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_deleted = True
    db.commit()
    return {"message": "User deleted"}


class AdminUserCreateSchema(PydanticBase):
    full_name: str
    email: str
    mobile_no: str
    password: str

class AdminUserUpdateSchema(PydanticBase):
    full_name: Optional[str] = None
    mobile_no: Optional[str] = None
    password: Optional[str] = None

@app.post("/admin/users", status_code=201)
def admin_create_user(payload: AdminUserCreateSchema, db: Session = Depends(get_db), admin: dict = Depends(get_current_admin)):
    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(status_code=400, detail="Email already exists")
    user = User(
        email=payload.email,
        full_name=payload.full_name,
        mobile_no=payload.mobile_no,
        password_hash=hash_password(payload.password),
        is_admin=False,
        created_at=now_ist(),
        updated_at=now_ist(),
        is_deleted=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"message": "User created", "user_id": str(user.user_id)}

@app.put("/admin/users/{user_id}", status_code=200)
def admin_update_user(user_id: UUID, payload: AdminUserUpdateSchema, db: Session = Depends(get_db), admin: dict = Depends(get_current_admin)):
    user = db.query(User).filter(User.user_id == user_id, User.is_deleted == False).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if payload.full_name is not None: user.full_name = payload.full_name
    if payload.mobile_no is not None: user.mobile_no = payload.mobile_no
    if payload.password is not None: user.password_hash = hash_password(payload.password)
    user.updated_at = now_ist()
    db.commit()
    return {"message": "User updated"}


@app.get("/admin/categories", status_code=200)
def admin_get_categories(db: Session = Depends(get_db), admin: dict = Depends(get_current_admin)):
    cats = db.query(Category).filter(Category.is_deleted == False).all()
    return [{"category_id": str(c.category_id), "name": c.name} for c in cats]

class CategorySchema(PydanticBase):
    name: str

@app.post("/admin/categories", status_code=201)
def admin_create_category(payload: CategorySchema, db: Session = Depends(get_db), admin: dict = Depends(get_current_admin)):
    cat = Category(category_id=uuid4(), name=payload.name, created_at=now_ist(), updated_at=now_ist(), is_deleted=False)
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return {"message": "Category created", "category_id": str(cat.category_id), "name": cat.name}

@app.delete("/admin/categories/{category_id}", status_code=200)
def admin_delete_category(category_id: UUID, db: Session = Depends(get_db), admin: dict = Depends(get_current_admin)):
    cat = db.query(Category).filter(Category.category_id == category_id, Category.is_deleted == False).first()
    if not cat:
        raise HTTPException(status_code=404, detail="Category not found")
    cat.is_deleted = True
    db.commit()
    return {"message": "Category deleted"}

class VariantUpdateSchema(PydanticBase):
    size: Optional[str] = None
    color: Optional[str] = None
    price: Optional[float] = None
    image: Optional[str] = None

@app.post("/admin/variants", status_code=201)
def admin_add_variant(payload: VariantSchema, product_id: str = Query(...), db: Session = Depends(get_db), admin: dict = Depends(get_current_admin)):
    variant = ProductVariant(
        variant_id=uuid4(), product_id=product_id,
        size=payload.size, color=payload.color, price=payload.price, image=payload.image,
        created_at=now_ist(), updated_at=now_ist(), is_deleted=False
    )
    db.add(variant)
    db.commit()
    return {"message": "Variant added", "variant_id": str(variant.variant_id)}

@app.put("/admin/variants/{variant_id}", status_code=200)
def admin_update_variant(variant_id: UUID, payload: VariantUpdateSchema, db: Session = Depends(get_db), admin: dict = Depends(get_current_admin)):
    variant = db.query(ProductVariant).filter(ProductVariant.variant_id == variant_id, ProductVariant.is_deleted == False).first()
    if not variant:
        raise HTTPException(status_code=404, detail="Variant not found")
    if payload.size is not None: variant.size = payload.size
    if payload.color is not None: variant.color = payload.color
    if payload.price is not None: variant.price = payload.price
    if payload.image is not None: variant.image = payload.image
    variant.updated_at = now_ist()
    db.commit()
    return {"message": "Variant updated"}

@app.delete("/admin/variants/{variant_id}", status_code=200)
def admin_delete_variant(variant_id: UUID, db: Session = Depends(get_db), admin: dict = Depends(get_current_admin)):
    variant = db.query(ProductVariant).filter(ProductVariant.variant_id == variant_id, ProductVariant.is_deleted == False).first()
    if not variant:
        raise HTTPException(status_code=404, detail="Variant not found")
    variant.is_deleted = True
    variant.updated_at = now_ist()
    db.commit()
    return {"message": "Variant deleted"}

# ------------------------------------------------------------------
# COUPON APPLY ENDPOINT (user-facing)
# ------------------------------------------------------------------

@app.get("/coupons", status_code=200)
def get_available_coupons(db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    from sqlalchemy import or_
    from datetime import timezone
    now = datetime.now(timezone.utc)
    user_id = user["user_id"]

    # Get coupon IDs already used by this user
    used_ids = {str(u.coupon_id) for u in db.query(UserCouponUsage).filter(UserCouponUsage.user_id == user_id).all()}

    coupons = db.query(Coupon).filter(
        Coupon.is_deleted == False,
        or_(Coupon.valid_from == None, Coupon.valid_from <= now),
        or_(Coupon.valid_until == None, Coupon.valid_until >= now),
        or_(Coupon.usage_limit == None, Coupon.used_count < Coupon.usage_limit)
    ).all()

    return [{
        "coupon_id": str(c.coupon_id),
        "code": c.code,
        "discount_type": c.discount_type,
        "discount_value": float(c.discount_value),
        "min_order_amount": float(c.min_order_amount),
        "max_discount_amount": float(c.max_discount_amount) if c.max_discount_amount else None,
        "valid_until": c.valid_until.isoformat() if c.valid_until else None,
        "already_used": c.code == "WELCOME150" and str(c.coupon_id) in used_ids,
    } for c in coupons]

@app.post("/coupons/remove", status_code=200)
def remove_coupon(
    body: dict = Body(...),
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user)
):
    order_id = body.get("order_id")
    if not order_id:
        raise HTTPException(status_code=400, detail="order_id required")
    order = db.query(Order).filter(Order.order_id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    # Decrement used_count on the previously applied coupon
    if order.coupon_id:
        coupon = db.query(Coupon).filter(Coupon.coupon_id == order.coupon_id).first()
        if coupon and coupon.used_count > 0:
            coupon.used_count -= 1
        # Remove per-user usage record only for WELCOME150
        if coupon and coupon.code == "WELCOME150":
            db.query(UserCouponUsage).filter(
                UserCouponUsage.user_id == order.user_id,
                UserCouponUsage.coupon_id == order.coupon_id
            ).delete()
    order.coupon_id = None
    order.is_coupon_used = False
    original_amount = sum(
        item.price_at_purchase * item.quantity
        for item in db.query(OrderItem).filter(OrderItem.order_id == order_id, OrderItem.is_deleted == False).all()
    )
    order.total_amount = original_amount
    # Restore PaymentIntent amount and payment record
    payment = db.query(PaymentModel).filter(PaymentModel.order_id == order_id).first()
    if payment:
        payment.amount = original_amount
        if payment.stripe_payment_intent_id:
            try:
                stripe.PaymentIntent.modify(
                    payment.stripe_payment_intent_id,
                    amount=int(float(original_amount) * 100)
                )
            except Exception:
                pass
    db.commit()
    return {"message": "Coupon removed"}


@app.post("/coupons/apply", status_code=200)
def apply_coupon(
    body: dict = Body(...),
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user)
):
    code = body.get("code", "").strip().upper()
    order_amount = float(body.get("order_amount", 0))
    order_id = body.get("order_id")

    if not code:
        raise HTTPException(status_code=400, detail="Coupon code is required")

    coupon = db.query(Coupon).filter(Coupon.code == code, Coupon.is_deleted == False).first()
    if not coupon:
        raise HTTPException(status_code=404, detail="Invalid coupon code")

    from datetime import timezone
    now = datetime.now(timezone.utc)
    if coupon.valid_from and coupon.valid_from.astimezone(timezone.utc) > now:
        raise HTTPException(status_code=400, detail="Coupon is not valid yet")
    if coupon.valid_until and coupon.valid_until.astimezone(timezone.utc) < now:
        raise HTTPException(status_code=400, detail="Coupon has expired")
    if coupon.usage_limit is not None and coupon.used_count >= coupon.usage_limit:
        raise HTTPException(status_code=400, detail="Coupon usage limit reached")
    if order_amount < float(coupon.min_order_amount):
        raise HTTPException(status_code=400, detail=f"Minimum order amount is ₹{coupon.min_order_amount}")

    # Check if this user already used this coupon (only for WELCOME150)
    user_id = user["user_id"]
    if coupon.code == "WELCOME150":
        already_used = db.query(UserCouponUsage).filter(
            UserCouponUsage.user_id == user_id,
            UserCouponUsage.coupon_id == coupon.coupon_id
        ).first()
        if already_used:
            raise HTTPException(status_code=400, detail="You have already used this coupon")

    # Calculate discount
    if coupon.discount_type == "percentage":
        discount = order_amount * float(coupon.discount_value) / 100
        if coupon.max_discount_amount:
            discount = min(discount, float(coupon.max_discount_amount))
    else:
        discount = float(coupon.discount_value)

    final_amount = max(0, order_amount - discount)

    # If order_id provided, update order with coupon info
    if order_id:
        order = db.query(Order).filter(Order.order_id == order_id).first()
        if order:
            order.coupon_id = coupon.coupon_id
            order.is_coupon_used = True
            order.total_amount = final_amount
            coupon.used_count += 1
            # Record per-user usage only for WELCOME150
            if coupon.code == "WELCOME150":
                db.merge(UserCouponUsage(user_id=user_id, coupon_id=coupon.coupon_id))
            # Update PaymentIntent amount on Stripe and payment record
            payment = db.query(PaymentModel).filter(PaymentModel.order_id == order_id).first()
            if payment:
                payment.amount = final_amount
                if payment.stripe_payment_intent_id:
                    try:
                        stripe.PaymentIntent.modify(
                            payment.stripe_payment_intent_id,
                            amount=int(float(final_amount) * 100)
                        )
                    except Exception:
                        pass
            db.commit()

    return {
        "coupon_id": str(coupon.coupon_id),
        "code": coupon.code,
        "discount_type": coupon.discount_type,
        "discount_value": float(coupon.discount_value),
        "discount_amount": round(discount, 2),
        "final_amount": round(final_amount, 2),
    }

# ------------------------------------------------------------------
# ADMIN COUPON ENDPOINTS
# ------------------------------------------------------------------

class CouponCreateSchema(PydanticBase):
    code: str
    discount_type: str  # 'percentage' or 'flat'
    discount_value: float
    min_order_amount: float
    max_discount_amount: Optional[float] = None
    usage_limit: Optional[int] = None
    valid_from: Optional[str] = None   # ISO string e.g. '2025-01-01T00:00:00'
    valid_until: Optional[str] = None

class CouponUpdateSchema(PydanticBase):
    code: Optional[str] = None
    discount_type: Optional[str] = None
    discount_value: Optional[float] = None
    min_order_amount: Optional[float] = None
    max_discount_amount: Optional[float] = None
    usage_limit: Optional[int] = None
    valid_from: Optional[str] = None
    valid_until: Optional[str] = None

@app.get("/admin/coupons", status_code=200)
def admin_get_coupons(db: Session = Depends(get_db), admin: dict = Depends(get_current_admin)):
    coupons = db.query(Coupon).filter(Coupon.is_deleted == False).all()
    return [{
        "coupon_id": str(c.coupon_id),
        "code": c.code,
        "discount_type": c.discount_type,
        "discount_value": float(c.discount_value),
        "min_order_amount": float(c.min_order_amount),
        "max_discount_amount": float(c.max_discount_amount) if c.max_discount_amount else None,
        "usage_limit": c.usage_limit,
        "used_count": c.used_count,
        "valid_from": c.valid_from.isoformat() if c.valid_from else None,
        "valid_until": c.valid_until.isoformat() if c.valid_until else None,
    } for c in coupons]

@app.post("/admin/coupons", status_code=201)
def admin_create_coupon(payload: CouponCreateSchema, db: Session = Depends(get_db), admin: dict = Depends(get_current_admin)):
    if payload.discount_type not in ("percentage", "flat"):
        raise HTTPException(status_code=400, detail="discount_type must be 'percentage' or 'flat'")
    existing = db.query(Coupon).filter(Coupon.code == payload.code.upper(), Coupon.is_deleted == False).first()
    if existing:
        raise HTTPException(status_code=400, detail="Coupon code already exists")
    coupon = Coupon(
        coupon_id=uuid4(),
        code=payload.code.upper(),
        discount_type=payload.discount_type,
        discount_value=payload.discount_value,
        min_order_amount=payload.min_order_amount,
        max_discount_amount=payload.max_discount_amount,
        usage_limit=payload.usage_limit,
        used_count=0,
        valid_from=datetime.fromisoformat(payload.valid_from) if payload.valid_from else None,
        valid_until=datetime.fromisoformat(payload.valid_until) if payload.valid_until else None,
        is_deleted=False,
    )
    db.add(coupon)
    db.commit()
    db.refresh(coupon)
    return {"message": "Coupon created", "coupon_id": str(coupon.coupon_id)}

@app.put("/admin/coupons/{coupon_id}", status_code=200)
def admin_update_coupon(coupon_id: UUID, payload: CouponUpdateSchema, db: Session = Depends(get_db), admin: dict = Depends(get_current_admin)):
    coupon = db.query(Coupon).filter(Coupon.coupon_id == coupon_id, Coupon.is_deleted == False).first()
    if not coupon:
        raise HTTPException(status_code=404, detail="Coupon not found")
    if payload.code is not None: coupon.code = payload.code.upper()
    if payload.discount_type is not None:
        if payload.discount_type not in ("percentage", "flat"):
            raise HTTPException(status_code=400, detail="discount_type must be 'percentage' or 'flat'")
        coupon.discount_type = payload.discount_type
    if payload.discount_value is not None: coupon.discount_value = payload.discount_value
    if payload.min_order_amount is not None: coupon.min_order_amount = payload.min_order_amount
    if payload.max_discount_amount is not None: coupon.max_discount_amount = payload.max_discount_amount
    if payload.usage_limit is not None: coupon.usage_limit = payload.usage_limit
    if payload.valid_from is not None: coupon.valid_from = datetime.fromisoformat(payload.valid_from)
    if payload.valid_until is not None: coupon.valid_until = datetime.fromisoformat(payload.valid_until)
    coupon.updated_at = now_ist()
    db.commit()
    return {"message": "Coupon updated"}

@app.delete("/admin/coupons/{coupon_id}", status_code=200)
def admin_delete_coupon(coupon_id: UUID, db: Session = Depends(get_db), admin: dict = Depends(get_current_admin)):
    coupon = db.query(Coupon).filter(Coupon.coupon_id == coupon_id, Coupon.is_deleted == False).first()
    if not coupon:
        raise HTTPException(status_code=404, detail="Coupon not found")
    coupon.is_deleted = True
    coupon.updated_at = now_ist()
    db.commit()
    return {"message": "Coupon deleted"}

@app.get("/admin/orders/{order_id}/coupon", status_code=200)
def admin_get_order_coupon(order_id: UUID, db: Session = Depends(get_db), admin: dict = Depends(get_current_admin)):
    order = db.query(Order).filter(Order.order_id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    coupon = db.query(Coupon).filter(Coupon.coupon_id == order.coupon_id).first() if order.coupon_id else None
    return {
        "order_id": str(order.order_id),
        "is_coupon_used": order.is_coupon_used,
        "coupon": {"coupon_id": str(coupon.coupon_id), "code": coupon.code, "discount_type": coupon.discount_type, "discount_value": float(coupon.discount_value)} if coupon else None
    }

@app.get("/admin/payments", status_code=200)
def admin_get_payments(db: Session = Depends(get_db), admin: dict = Depends(get_current_admin)):
    payments = db.query(PaymentModel).order_by(PaymentModel.created_at.desc()).all()
    result = []
    for p in payments:
        try:
            order = db.query(Order).filter(Order.order_id == p.order_id).first()
            user = db.query(User).filter(User.user_id == (p.user_id or (order.user_id if order else None))).first()
            result.append({
                "payment_id": str(p.payment_id),
                "order_id": str(p.order_id),
                "user_email": user.email if user else None,
                "amount": float(p.amount),
                "payment_status": p.payment_status,
                "order_status": order.order_status if order else None,
                "transaction_id": p.transaction_id,
                "created_at": p.created_at.isoformat() if p.created_at else None,
            })
        except Exception:
            continue
    return result

# ------------------------------------------------------------------
@app.post("/payments/create-intent")
def create_payment_intent(
    body: dict = Body(...),
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user)
):
    order_id = body.get("order_id")
    if not order_id:
        raise HTTPException(status_code=400, detail="order_id required")

    order = db.query(Order).filter(Order.order_id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    db_user = db.query(User).filter(User.user_id == order.user_id).first()

    # Ensure valid Stripe Customer exists for current account
    if db_user:
        if db_user.stripe_customer_id:
            # Validate the customer still exists on current Stripe account
            try:
                stripe.Customer.retrieve(db_user.stripe_customer_id)
            except stripe.error.InvalidRequestError:
                # Customer doesn't exist on this account — create a new one
                try:
                    customer = stripe.Customer.create(
                        email=db_user.email,
                        metadata={"user_id": str(db_user.user_id)}
                    )
                    db_user.stripe_customer_id = customer.id
                    db.commit()
                except Exception:
                    db_user.stripe_customer_id = None
                    db.commit()
        else:
            try:
                customer = stripe.Customer.create(
                    email=db_user.email,
                    metadata={"user_id": str(db_user.user_id)}
                )
                db_user.stripe_customer_id = customer.id
                db.commit()
            except Exception:
                pass

    # Amount in paise (INR smallest unit)
    amount_paise = int(float(order.total_amount) * 100)

    try:
        intent = stripe.PaymentIntent.create(
            amount=amount_paise,
            currency="inr",
            automatic_payment_methods={"enabled": True},
            metadata={"order_id": str(order_id)},
            **(({"customer": db_user.stripe_customer_id}) if db_user and db_user.stripe_customer_id and db_user.stripe_customer_id.startswith("cus_") else {}),
        )
    except stripe.error.StripeError as e:
        print(f"[STRIPE ERROR] create-intent failed: {e.user_message or str(e)}")
        raise HTTPException(status_code=400, detail=f"Stripe error: {e.user_message or str(e)}")

    # Save payment record as pending
    existing = db.query(PaymentModel).filter(PaymentModel.order_id == order_id).first()
    if not existing:
        db.add(PaymentModel(
            order_id=order_id,
            user_id=order.user_id,
            amount=order.total_amount,
            transaction_id=abs(hash(intent.id)) % (10**9),
            payment_status="failed",
            stripe_payment_intent_id=intent.id
        ))
        db.commit()
    else:
        existing.stripe_payment_intent_id = intent.id
        if not existing.user_id:
            existing.user_id = order.user_id
        db.commit()

    return {
        "client_secret": intent.client_secret,
        "payment_intent_id": intent.id,
    }


@app.post("/payments/update-intent")
def update_payment_intent(
    body: dict = Body(...),
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user)
):
    order_id = body.get("order_id")
    new_amount = body.get("amount")  # in rupees
    if not order_id or not new_amount:
        raise HTTPException(status_code=400, detail="order_id and amount required")

    payment = db.query(PaymentModel).filter(PaymentModel.order_id == order_id).first()
    if not payment or not payment.stripe_payment_intent_id:
        raise HTTPException(status_code=404, detail="Payment intent not found")

    amount_paise = int(float(new_amount) * 100)
    intent = stripe.PaymentIntent.modify(
        payment.stripe_payment_intent_id,
        amount=amount_paise,
    )

    payment.amount = new_amount
    db.commit()

    return {"client_secret": intent.client_secret, "payment_intent_id": intent.id}


@app.post("/payments/confirm")
def confirm_payment(
    body: dict = Body(...),
    background_tasks: BackgroundTasks = None,
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user)
):
    payment_intent_id = body.get("payment_intent_id")
    order_id = body.get("order_id")

    if not payment_intent_id or not order_id:
        raise HTTPException(status_code=400, detail="payment_intent_id and order_id required")

    intent = stripe.PaymentIntent.retrieve(payment_intent_id)

    payment = db.query(PaymentModel).filter(PaymentModel.order_id == order_id).first()
    order = db.query(Order).filter(Order.order_id == order_id).first()

    if intent.status == "succeeded":
        if payment:
            payment.payment_status = "success"
        if order:
            order.order_status = "success"
    else:
        if payment:
            payment.payment_status = "failed"
        if order:
            order.order_status = "failed"

    db.commit()

    # Send order confirmation email after successful payment
    if intent.status == "succeeded" and order and background_tasks:
        try:
            db_user = db.query(User).filter(User.user_id == order.user_id).first()
            order_items = db.query(OrderItem).filter(OrderItem.order_id == order.order_id, OrderItem.is_deleted == False).all()
            email_items = []
            for oi in order_items:
                variant = db.query(ProductVariant).filter(ProductVariant.variant_id == oi.variant_id).first()
                product = db.query(Product).filter(Product.product_id == variant.product_id).first() if variant else None
                email_items.append({
                    "name": product.name if product else "Product",
                    "size": variant.size if variant else "-",
                    "color": variant.color if variant else "-",
                    "quantity": oi.quantity,
                    "price": float(oi.price_at_purchase),
                })
            if db_user and email_items:
                background_tasks.add_task(
                    send_order_confirmation_email,
                    to_email=db_user.email,
                    full_name=db_user.full_name,
                    order_number=order.order_number or str(order.order_id)[:8].upper(),
                    order_date=order.created_at.strftime("%d %B %Y, %I:%M %p") if order.created_at else "-",
                    order_status=order.order_status.capitalize(),
                    address="-",
                    total_amount=str(float(order.total_amount)),
                    items=email_items,
                )
        except Exception:
            pass  # Non-blocking

    return {"status": intent.status}


from fastapi import UploadFile, File
from app.clip_model.inference import search_image, search_text, get_inference_model
from app.clip_model.clothing_detector import is_clothing_image
from sqlalchemy import or_
import numpy as np

def _format_products(products, db, request: Request = None) -> list:
    result = []
    for p in products:
        variants = db.query(ProductVariant).filter(
            ProductVariant.product_id == p.product_id,
            ProductVariant.is_deleted == False
        ).all()
        result.append({
            "product_id": str(p.product_id),
            "name": p.name,
            "description": p.description,
            "stock_quantity": p.stock_quantity,
            "variants": [{
                "variant_id": str(v.variant_id),
                "size": v.size, "color": v.color,
                "price": float(v.price),
                "image": fix_image_url(v.image, request) if request else v.image,
            } for v in variants],
        })
    return result

def _search_products_in_db(query: str, db: Session, top_k: int = 5, request: Request = None) -> list:
    q = f"%{query.lower()}%"
    # Search in product name, description, category name, and variant color/size
    matched_via_variant = db.query(Product.product_id).join(
        ProductVariant, ProductVariant.product_id == Product.product_id
    ).filter(
        Product.is_deleted == False,
        ProductVariant.is_deleted == False,
        or_(ProductVariant.color.ilike(q), ProductVariant.size.ilike(q))
    ).all()
    variant_pids = {pid for (pid,) in matched_via_variant}

    products = db.query(Product).join(
        Category, Product.category_id == Category.category_id
    ).filter(
        Product.is_deleted == False,
        or_(
            Product.name.ilike(q),
            Product.description.ilike(q),
            Category.name.ilike(q),
            Product.product_id.in_(variant_pids)
        )
    ).all()

    # Sort by relevance: name starts with query > name contains > rest
    ql = query.lower()
    def relevance(p):
        name = (p.name or "").lower()
        if name.startswith(ql): return 3
        if ql in name: return 2
        return 1
    products.sort(key=relevance, reverse=True)
    return _format_products(products[:top_k], db, request)

@app.get("/search/text", status_code=200)
def search_by_text(
    request: Request,
    q: str = Query(..., min_length=1),
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    results = _search_products_in_db(q, db, top_k=5, request=request)
    if not results:
        return {"results": [], "message": f"No products found for '{q}'."}
    return {"results": results, "message": ""}

@app.post("/search/image", status_code=200)
async def search_by_image(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    img_bytes = await file.read()

    # Load CLIP embeddings (cached at module level after first load)
    CLIP_EMBEDDINGS_PATH = os.path.join(os.path.dirname(__file__), "clip_model", "clip_variant_embeddings.npz")
    if not os.path.exists(CLIP_EMBEDDINGS_PATH):
        return {"results": [], "message": "Search index not built yet. Run build_clip_embeddings.py first."}

    if not hasattr(search_by_image, "_cache"):
        data = np.load(CLIP_EMBEDDINGS_PATH)
        search_by_image._cache = (data["variant_ids"].tolist(), data["embeddings"])

    variant_ids, embeddings = search_by_image._cache

    # Step 1: clothing detection via trained binary classifier
    # Trained on 15,840 clothing + 20,000 non-clothing images from model_images/.
    # Achieves 91.7% validation accuracy.
    # Threshold=0.25 passes all clothing types including sarees/skirts.
    is_clothing, clothing_score = is_clothing_image(img_bytes)
    print(f"[IMAGE SEARCH] clothing_score={clothing_score:.4f}  is_clothing={is_clothing}")

    if not is_clothing:
        return {"results": [], "message": "No clothing found in the picture. Please upload a valid clothing image."}

    similar    = search_image(img_bytes, embeddings, variant_ids, top_k=40)
    best_score = similar[0][1] if similar else 0.0
    MIN_MATCH_SCORE = 0.50
    print(f"[IMAGE SEARCH] best_score={best_score:.3f}")

    # Map variants to products, keep best score per product
    product_best_score = {}
    for vid, score in similar:
        if score < MIN_MATCH_SCORE:
            break
        variant = db.query(ProductVariant).filter(
            ProductVariant.variant_id == vid,
            ProductVariant.is_deleted == False
        ).first()
        if not variant:
            continue
        product = db.query(Product).filter(
            Product.product_id == variant.product_id,
            Product.is_deleted == False
        ).first()
        if not product:
            continue
        pid = product.product_id
        if pid not in product_best_score or score > product_best_score[pid]:
            product_best_score[pid] = score

    if not product_best_score:
        return {"results": [], "message": "No matching products found for this clothing item."}

    sorted_pids = sorted(product_best_score, key=lambda pid: product_best_score[pid], reverse=True)[:5]
    products = [db.query(Product).filter(Product.product_id == pid).first() for pid in sorted_pids]
    return {"results": _format_products(products, db, request), "message": ""}

@app.post("/payments/webhook")
async def stripe_webhook(request: Request, db: Session = Depends(get_db)):
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")
    webhook_secret = os.getenv("STRIPE_WEBHOOK_SECRET", "")

    # Verify webhook signature if secret is configured
    if webhook_secret:
        try:
            event = stripe.Webhook.construct_event(payload, sig_header, webhook_secret)
        except stripe.error.SignatureVerificationError:
            raise HTTPException(status_code=400, detail="Invalid webhook signature")
    else:
        import json
        event = json.loads(payload)

    event_type = event["type"]
    intent = event["data"]["object"]
    payment_intent_id = intent.get("id")

    # Find payment record by stripe_payment_intent_id
    payment = db.query(PaymentModel).filter(
        PaymentModel.stripe_payment_intent_id == payment_intent_id
    ).first()

    if not payment:
        return {"received": True, "message": "Payment record not found, skipping"}

    if event_type == "payment_intent.succeeded":
        payment.payment_status = "success"
        order = db.query(Order).filter(Order.order_id == payment.order_id).first()
        if order:
            order.order_status = "success"

    elif event_type in ("payment_intent.payment_failed", "payment_intent.canceled"):
        payment.payment_status = "failed"
        order = db.query(Order).filter(Order.order_id == payment.order_id).first()
        if order:
            order.order_status = "failed"

    db.commit()
    return {"received": True, "event": event_type, "status": payment.payment_status}


@app.post("/payments/refund-webhook")
async def stripe_refund_webhook(request: Request, db: Session = Depends(get_db)):
    """Handles refund.created, refund.updated, refund.failed events from Stripe."""
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")
    webhook_secret = os.getenv("STRIPE_WEBHOOK_SECRET", "")

    if webhook_secret:
        try:
            event = stripe.Webhook.construct_event(payload, sig_header, webhook_secret)
        except stripe.error.SignatureVerificationError:
            raise HTTPException(status_code=400, detail="Invalid webhook signature")
    else:
        import json
        # event = json.loads(payload)
        event = json.loads(payload.decode("utf-8"))

    event_type = event["type"]
    refund_obj = event["data"]["object"]
    refund_id = refund_obj.get("id")
    refund_status = refund_obj.get("status")  # succeeded, pending, failed, canceled
    payment_intent_id = refund_obj.get("payment_intent")

    # Find payment by stripe_refund_id or payment_intent_id
    payment = db.query(PaymentModel).filter(
        PaymentModel.stripe_refund_id == refund_id
    ).first()
    if not payment and payment_intent_id:
        payment = db.query(PaymentModel).filter(
            PaymentModel.stripe_payment_intent_id == payment_intent_id
        ).first()

    if not payment:
        return {"received": True, "message": "Payment not found, skipping"}

    if event_type == "refund.created":
        payment.stripe_refund_id = refund_id
        payment.refund_status = "pending"
        payment.payment_status = "refunded"

    elif event_type == "refund.updated":
        payment.stripe_refund_id = refund_id
        payment.refund_status = refund_status
        if refund_status == "succeeded":
            payment.payment_status = "refunded"
            order = db.query(Order).filter(Order.order_id == payment.order_id).first()
            if order:
                order.order_status = "cancelled"

    elif event_type == "refund.failed":
        payment.refund_status = "failed"
        payment.payment_status = "success"  # revert to success since refund failed
        order = db.query(Order).filter(Order.order_id == payment.order_id).first()
        if order:
            order.order_status = "success"  # revert order status

    db.commit()
    return {"received": True, "event": event_type, "refund_status": payment.refund_status}
