from pydantic import BaseModel, Field


class TransactionRequest(BaseModel):
    transaction_id: str
    order_id: str | None = None
    amount: float = Field(..., gt=0)
    currency: str = "INR"
    customer_id: str | None = None
    payment_status: str = "SUCCESS"
    failure_reason: str | None = None
    ip_address: str | None = None
    ip_risk: bool = False
    device_id: str | None = None
    device_reused: bool = False
    location: str | None = None
    location_anomaly: bool = False
    account_age_days: int = 0
    failed_attempts: int = 0
    velocity_risk: bool = False
    amount_anomaly: bool = False
    failure_risk: bool = False


class PaymentOrderRequest(BaseModel):
    amount: float = Field(..., gt=0)
    customer_id: str = Field(..., min_length=1)
    device_id: str = Field(..., min_length=1)
    location: str | None = None


class PaymentVerifyRequest(BaseModel):
    razorpay_payment_id: str = Field(..., min_length=1)
    razorpay_order_id: str = Field(..., min_length=1)
    razorpay_signature: str = Field(..., min_length=1)
    amount: float | None = None
    customer_id: str | None = None
    device_id: str | None = None
    location: str | None = None


class PaymentFailureRequest(BaseModel):
    payment_id: str | None = None
    order_id: str | None = None
    amount: float = Field(..., gt=0)
    customer_id: str | None = None
    device_id: str | None = None
    location: str | None = None
    error_reason: str | None = None
    error_description: str | None = None
