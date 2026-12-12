from sqlalchemy import select

from app.models import Plan
from app.repositories.base import BaseRepository


class PlanRepository(BaseRepository):
    model = Plan

    def get_by_code(self, code: str) -> Plan | None:
        return self.session.scalar(select(Plan).where(Plan.code == code))

    def list_all(self) -> list[Plan]:
        return list(self.session.scalars(select(Plan).order_by(Plan.id)))
