"""Create commerce tables and insert synthetic demo records once."""
from datetime import datetime
from decimal import Decimal

from sqlalchemy import select

from app.database import SessionLocal, engine
from app.models import Base, LogisticsRecord, LogisticsTrace, Order, OrderItem, Product, User


def main():
    Base.metadata.create_all(engine)
    with SessionLocal.begin() as session:
        if session.scalar(select(User).where(User.user_id == "u1001")):
            print("Demo user already exists")
            return

        now = datetime.now()
        user = User(user_id="u1001", nickname="演示用户", level="standard",
                    mobile_masked="DEMO", created_at=now)
        product = Product(product_id="SKU10005", title="美的空气炸锅 5L",
                          description="仅用于客服演示的模拟商品", price=Decimal("299.00"),
                          stock_status="有货", cover_url=None, attributes_json={}, created_at=now)
        order = Order(
            order_id="DEMO-ORDER-001", user=user, status="运输中", status_desc="包裹运输中",
            amount=product.price, created_at=now, receiver_name="演示收件人",
            receiver_phone_masked="DEMO", receiver_address="演示地址",
        )
        order.items.append(OrderItem(product=product, title_snapshot=product.title,
                                     quantity=1, price=product.price))
        record = LogisticsRecord(logistics_company="演示物流", tracking_number="DEMO-TRACK-001",
                                 status="运输中", status_desc="已发出", updated_at=now)
        record.traces.append(LogisticsTrace(trace_time=now, trace_desc="包裹已离开演示物流中心"))
        order.logistics_records.append(record)
        session.add(order)
    print("Demo user u1001 and order DEMO-ORDER-001 are ready")


if __name__ == "__main__":
    main()
