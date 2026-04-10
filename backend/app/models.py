import uuid
from sqlalchemy import (
    Column,
    String,
    Boolean,
    ForeignKey,
    DateTime,
    Text,
    Integer,
    Numeric
)
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime

from app.database import Base
from base.base_model import BaseModel


class User(Base, BaseModel):
    __tablename__ = "user"

    user_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    full_name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False, index=True)
    password_hash = Column(String, nullable=False)
    mobile_no = Column(String, nullable=False)
    stripe_customer_id = Column(String, nullable=True)
    is_admin = Column(Boolean, default=False, nullable=False)


class Category(Base, BaseModel):
    __tablename__ = "category"

    category_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    name = Column(String, nullable=False)


class Product(Base, BaseModel):
    __tablename__ = "product"

    product_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    category_id = Column(UUID(as_uuid=True), ForeignKey("category.category_id"), nullable=False)
    name = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    stock_quantity = Column(Integer, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)


class ProductVariant(Base, BaseModel):
    __tablename__ = "product_variant"

    variant_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    product_id = Column(UUID(as_uuid=True), ForeignKey("product.product_id"), nullable=False)
    size = Column(String, nullable=False)
    color = Column(String, nullable=False)
    price = Column(Numeric(10, 2), nullable=False)
    image = Column(String, nullable=True)


class Cart(Base, BaseModel):
    __tablename__ = "cart"

    cart_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("user.user_id", ondelete="CASCADE"), nullable=False)


class CartItem(Base, BaseModel):
    __tablename__ = "cart_item"

    cart_item_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    cart_id = Column(UUID(as_uuid=True), ForeignKey("cart.cart_id", ondelete="CASCADE"), nullable=False)
    product_id = Column(UUID(as_uuid=True), ForeignKey("product.product_id", ondelete="CASCADE"), nullable=False)
    variant_id = Column(UUID(as_uuid=True), ForeignKey("product_variant.variant_id", ondelete="CASCADE"), nullable=False)
    quantity = Column(Integer, nullable=False)


class Address(Base, BaseModel):
    __tablename__ = "address"

    address_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("user.user_id", ondelete="CASCADE"), nullable=False)
    street_address = Column(String, nullable=False)
    city = Column(String, nullable=False)
    state = Column(String, nullable=False)
    pin_code = Column(String, nullable=False)
    landmark = Column(String, nullable=True)
    is_primary = Column(Boolean, default=False, nullable=False)
    is_deleted = Column(Boolean, default=False, nullable=False)


# Coupon must be defined before Order due to FK reference
class Coupon(Base, BaseModel):
    __tablename__ = "coupon"

    coupon_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    code = Column(String, unique=True, nullable=False)
    discount_type = Column(String, nullable=False)  # 'percentage' or 'flat'
    discount_value = Column(Numeric(10, 2), nullable=False)
    min_order_amount = Column(Numeric(10, 2), nullable=False)
    max_discount_amount = Column(Numeric(10, 2), nullable=True)
    usage_limit = Column(Integer, nullable=True)
    used_count = Column(Integer, default=0, nullable=False)
    valid_from = Column(DateTime(timezone=True), nullable=True)
    valid_until = Column(DateTime(timezone=True), nullable=True)


class Order(Base, BaseModel):
    __tablename__ = "order"

    order_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("user.user_id", ondelete="CASCADE"), nullable=False)
    address_id = Column(UUID(as_uuid=True), ForeignKey("address.address_id", ondelete="CASCADE"), nullable=False)
    total_amount = Column(Numeric(precision=10, scale=2), nullable=False)
    order_status = Column(String, nullable=False, default="pending")
    is_coupon_used = Column(Boolean, default=False, nullable=False)
    coupon_id = Column(UUID(as_uuid=True), ForeignKey("coupon.coupon_id"), nullable=True)
    # order_number = Column(String, nullable=True, unique=True)

    order_number = Column(String(7), unique=True, index=True, nullable=True)


class OrderItem(Base, BaseModel):
    __tablename__ = "order_item"

    order_item_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_id = Column(UUID(as_uuid=True), ForeignKey("order.order_id", ondelete="CASCADE"), nullable=False)
    variant_id = Column(UUID(as_uuid=True), ForeignKey("product_variant.variant_id", ondelete="CASCADE"), nullable=False)
    quantity = Column(Integer, nullable=False)
    price_at_purchase = Column(Numeric(precision=10, scale=2), nullable=False)
    is_deleted = Column(Boolean, default=False, nullable=False)


class UserCouponUsage(Base):
    __tablename__ = "user_coupon_usage"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("user.user_id", ondelete="CASCADE"), nullable=False)
    coupon_id = Column(UUID(as_uuid=True), ForeignKey("coupon.coupon_id", ondelete="CASCADE"), nullable=False)
    used_at = Column(DateTime(timezone=True), server_default="now()")


class Payment(Base, BaseModel):
    __tablename__ = "payment"

    payment_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_id = Column(UUID(as_uuid=True), ForeignKey("order.order_id", ondelete="CASCADE"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("user.user_id", ondelete="SET NULL"), nullable=True)
    payment_status = Column(String, nullable=False, default="failed")
    amount = Column(Numeric(precision=10, scale=2), nullable=False)
    transaction_id = Column(Integer, nullable=False, unique=True)
    stripe_payment_intent_id = Column(String, nullable=True)
    stripe_refund_id = Column(String, nullable=True)
    refund_status = Column(String, nullable=True)

