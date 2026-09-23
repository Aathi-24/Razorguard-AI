from pydantic import BaseModel


class TransactionRequest(BaseModel):

    transaction_id: str

    amount: float

    currency: str = "INR"

    customer_id: str | None = None

    ip_address: str | None = None

    ip_risk: bool = False

    device_id: str | None = None

    device_reused: bool = False

    location: str | None = None

    account_age_days: int = 0

    failed_attempts: int = 0

    velocity_risk: bool = False

    amount_anomaly: bool = False

class PaymentOrderRequest(BaseModel):
    amount: float
    customer_id: str
    device_id: str