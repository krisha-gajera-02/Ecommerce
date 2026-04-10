from pydantic import BaseModel, EmailStr, StringConstraints, field_validator, Field
from typing_extensions import Annotated
import re
from uuid import UUID
import uuid
from decimal import Decimal

# =========================
# USER VALIDATORS
# =========================

class UserRegisterValidator(BaseModel):
    email: EmailStr

    password: Annotated[
        str,
        StringConstraints(min_length=8, max_length=72)
    ]

    mobile_no: Annotated[
        str,
        StringConstraints(
            min_length=10,
            max_length=10,
            pattern=r"^\d{10}$"
        )
    ]

    full_name: Annotated[
        str,
        StringConstraints(
            min_length=2,
            pattern=r"^[A-Za-z ]+$"
        )
    ]

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if not re.search(r"[a-z]", value):
            raise ValueError("Password must contain at least one lowercase letter")
        if not re.search(r"[A-Z]", value):
            raise ValueError("Password must contain at least one uppercase letter")
        if not re.search(r"\d", value):
            raise ValueError("Password must contain at least one digit")
        if not re.search(r"[^A-Za-z0-9]", value):
            raise ValueError("Password must contain at least one special character")
        return value


class UserLoginValidator(BaseModel):
    email: EmailStr
    password: Annotated[
        str,
        StringConstraints(min_length=8, max_length=72)
    ]


# =========================
# PRODUCT VALIDATORS
# =========================

class ProductCreateValidator(BaseModel):
    category_id: int

    name: Annotated[
        str,
        StringConstraints(
            min_length=1,
            pattern=r"^[A-Za-z ]+$"
        )
    ]

    description: str | None = None
    stock_quantity: int
    is_active: bool = True

    @field_validator("stock_quantity")
    @classmethod
    def validate_stock_quantity(cls, value: int) -> int:
        if value < 0:
            raise ValueError("Stock quantity cannot be negative")
        return value
    
class CategoryCreateValidator(BaseModel):
    name: Annotated[
        str,
        StringConstraints(
            min_length=1,
            pattern=r"^[A-Za-z ]+$"
        )
    ]

class ProductVariantCreateValidator(BaseModel):
    product_id: int

    size: Annotated[
        str,
        StringConstraints(
            min_length=1,
            pattern=r"^[A-Za-z0-9 ]+$"
        )
    ]

    color: Annotated[
        str,
        StringConstraints(
            min_length=1,
            pattern=r"^[A-Za-z ]+$"
        )
    ]

    price: float

    @field_validator("price")
    @classmethod
    def validate_price(cls, value: float) -> float:
        if value < 0:
            raise ValueError("Price cannot be negative")
        return value

class AddCartValidator(BaseModel):
    product_id: UUID
    variant_id: UUID
    quantity: int = Field(..., ge=1)

class AddressCreateValidator(BaseModel):
    street_address: Annotated[str, StringConstraints(min_length=3)]
    city: Annotated[str, StringConstraints(min_length=2)]
    state: Annotated[str, StringConstraints(min_length=2)]
    pin_code: Annotated[str, StringConstraints(min_length=4, max_length=10)]
    landmark: Annotated[str | None, StringConstraints(min_length=2)] = None
    is_primary: bool = False

    @field_validator("street_address", "landmark")
    @classmethod
    def validate_address_text(cls, value):
        if value and not re.fullmatch(r"[A-Za-z0-9 ]+", value):
            raise ValueError(
                "Street address and landmark can contain only letters, numbers and spaces"
            )
        return value

    @field_validator("city", "state")
    @classmethod
    def validate_city_state(cls, value):
        if not re.fullmatch(r"[A-Za-z ]+", value):
            raise ValueError(
                "City and state must contain only letters and spaces"
            )
        return value

    @field_validator("pin_code")
    @classmethod
    def validate_pin_code(cls, value):
        if not value.isdigit():
            raise ValueError("Pin code must contain only digits")
        return value

class OrderCreateValidator(BaseModel):
    user_id: uuid.UUID
    address_id: uuid.UUID
    total_amount: Decimal
    order_status: str = "pending"

    @field_validator("total_amount")
    @classmethod
    def validate_total_amount(cls, value: Decimal):
        if value <= 0:
            raise ValueError("Total amount must be greater than 0")
        return value

    @field_validator("order_status")
    @classmethod
    def validate_order_status(cls, value: str):
        if value != "pending":
            raise ValueError("Order status must be 'pending' at creation time")
        return value
    
class OrderItemCreateValidator(BaseModel):
    order_id: uuid.UUID
    variant_id: uuid.UUID
    quantity: int
    price_at_purchase: Decimal

    @field_validator("quantity")
    @classmethod
    def validate_quantity(cls, value: int):
        if value <= 0:
            raise ValueError("Quantity must be greater than 0")
        return value

    @field_validator("price_at_purchase")
    @classmethod
    def validate_price(cls, value: Decimal):
        if value <= 0:
            raise ValueError("Price must be greater than 0")
        return value
    
class AddOrderItemSchema(BaseModel):
    order_id: UUID
    variant_id: UUID
    quantity: int = Field(..., ge=1)
    price_at_purchase: Decimal = Field(..., gt=0)

class PaymentCreateValidator(BaseModel):
    order_id: uuid.UUID
    amount: Decimal
    transaction_id: int
    payment_status: str = "pending"

    @field_validator("amount")
    @classmethod
    def validate_amount(cls, value: Decimal):
        if value <= 0:
            raise ValueError("Payment amount must be greater than 0")
        return value

    @field_validator("transaction_id")
    @classmethod
    def validate_transaction_id(cls, value: int):
        if value <= 0:
            raise ValueError("Transaction ID must be a positive number")
        return value

    @field_validator("payment_status")
    @classmethod
    def validate_payment_status(cls, value: str):
        allowed = {"pending", "success", "failed"}
        if value not in allowed:
            raise ValueError(f"Payment status must be one of {allowed}")
        return value

class CouponCreateValidator(BaseModel):
    code: Annotated[
        str,
        StringConstraints(min_length=3, max_length=50)
    ]

    discount_type: Annotated[
        str,
        StringConstraints(
            min_length=3,
            max_length=20,
            pattern=r"^[A-Za-z_]+$"  # ✅ no digits, no special chars
        )
    ]

    discount_value: Decimal
    min_order_amount: Decimal
    max_discount_amount: Decimal | None = None

    usage_limit: int | None = None

    @field_validator(
        "discount_value",
        "min_order_amount",
        "max_discount_amount",
        mode="before"
    )
    @classmethod
    def validate_decimal_fields(cls, value):
        if value is None:
            return value
        if isinstance(value, str) and not re.match(r"^\d+(\.\d+)?$", value):
            raise ValueError("Value must be a valid decimal number")
        if Decimal(value) < 0:
            raise ValueError("Value cannot be negative")
        return value

    @field_validator("usage_limit")
    @classmethod
    def validate_usage_limit(cls, value):
        if value is not None and value < 0:
            raise ValueError("Usage limit cannot be negative")
        return value