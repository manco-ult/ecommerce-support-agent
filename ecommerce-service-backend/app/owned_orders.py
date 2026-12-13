from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Request
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, joinedload

from app.config import settings
from app.database import get_db
from app.knowledge_schemas import Id, LogisticsFacts, OrderFacts, Response
from app.models import LogisticsRecord, Order, OrderItem, User
from app.service_http import ServiceError, authorize, bearer, error_response, validation_response


class OwnedOrderRoute(APIRoute):
    def get_route_handler(self):
        handle = super().get_route_handler()

        async def dispatch(request: Request):
            try:
                return await handle(request)
            except ServiceError as exc:
                return error_response(request, exc)
            except RequestValidationError as exc:
                return validation_response(request, exc)
            except SQLAlchemyError:
                return error_response(request, ServiceError(503, "unavailable", "订单数据库暂不可用。"))

        return dispatch


def authenticate(credentials=Depends(bearer)):
    authorize(credentials, settings.commerce_service_token)


router = APIRouter(prefix="/v1/users", dependencies=[Depends(authenticate)], route_class=OwnedOrderRoute)


def owned_order(user_id: Id, order_id: Id, db: Session = Depends(get_db)):
    order = (db.query(Order).join(User, User.id == Order.user_id)
             .options(joinedload(Order.items).joinedload(OrderItem.product))
             .filter(User.user_id == user_id, Order.order_id == order_id).first())
    if order is None:
        raise ServiceError(404, "not_found", "订单不可见，请重新选择。")
    return order


def local_time(value):
    if value.tzinfo is None:
        return value.replace(tzinfo=ZoneInfo(settings.commerce_timezone))
    return value


@router.get("/{user_id}/orders/{order_id}", response_model=Response[OrderFacts])
def order_facts(order: Order = Depends(owned_order)):
    return {"code": 0, "message": "ok", "data": {
        "order_id": order.order_id, "status": order.status, "status_desc": order.status_desc,
        "amount": str(order.amount), "created_at": local_time(order.created_at),
        "items": [{"product_id": item.product.product_id, "title": item.title_snapshot,
                   "quantity": item.quantity, "price": str(item.price)} for item in order.items],
    }}


@router.get("/{user_id}/orders/{order_id}/logistics", response_model=Response[LogisticsFacts])
def logistics_facts(order: Order = Depends(owned_order), db: Session = Depends(get_db)):
    record = (db.query(LogisticsRecord).options(joinedload(LogisticsRecord.traces))
              .filter(LogisticsRecord.order_id == order.id)
              .order_by(LogisticsRecord.updated_at.desc()).first())
    shipment = None
    if record:
        shipment = {"logistics_company": record.logistics_company, "status": record.status,
                    "status_desc": record.status_desc, "traces": [
                        {"time": local_time(t.trace_time), "desc": t.trace_desc}
                        for t in sorted(record.traces, key=lambda t: t.trace_time, reverse=True)
                    ]}
    return {"code": 0, "message": "ok", "data": {"order_id": order.order_id, "shipment": shipment}}
