from decimal import Decimal

from app.database import SessionLocal
from app.models import Product


with SessionLocal() as db:
    new_product = Product(
        name="Mouse",
        price=Decimal("15.99"),
        quantity=20
    )

    db.add(new_product)

    db.commit()

    db.refresh(new_product)

    print(f"Product created! ID: {new_product.id}")