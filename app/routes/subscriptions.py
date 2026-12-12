from fastapi import APIRouter, Depends, status

from app.dependencies import get_subscription_service
from app.schemas import SubscriptionCreate, SubscriptionOut
from app.services.subscription_service import SubscriptionService

router = APIRouter(prefix="/subscriptions", tags=["subscriptions"])


@router.post("", status_code=status.HTTP_201_CREATED, response_model=SubscriptionOut)
def create_subscription(data: SubscriptionCreate, service: SubscriptionService = Depends(get_subscription_service)):
    return service.create_subscription(data)


@router.get("/{subscription_id}", response_model=SubscriptionOut)
def get_subscription(subscription_id: int, service: SubscriptionService = Depends(get_subscription_service)):
    return service.get_subscription(subscription_id)


@router.post("/{subscription_id}/cancel", response_model=SubscriptionOut)
def cancel_subscription(subscription_id: int, service: SubscriptionService = Depends(get_subscription_service)):
    return service.cancel_subscription(subscription_id)
