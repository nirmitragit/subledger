from fastapi import APIRouter, Depends, status

from app.dependencies import get_plan_service
from app.schemas import PlanCreate, PlanOut
from app.services.plan_service import PlanService

router = APIRouter(prefix="/plans", tags=["plans"])


@router.post("", status_code=status.HTTP_201_CREATED, response_model=PlanOut)
def create_plan(data: PlanCreate, service: PlanService = Depends(get_plan_service)):
    return service.create_plan(data)


@router.get("", response_model=list[PlanOut])
def list_plans(service: PlanService = Depends(get_plan_service)):
    return service.list_plans()


@router.get("/{plan_id}", response_model=PlanOut)
def get_plan(plan_id: int, service: PlanService = Depends(get_plan_service)):
    return service.get_plan(plan_id)


@router.patch("/{plan_id}/deactivate", response_model=PlanOut)
def deactivate_plan(plan_id: int, service: PlanService = Depends(get_plan_service)):
    return service.deactivate_plan(plan_id)
