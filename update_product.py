from decimal import Decimal

from app.database import SessionLocal
from app.models import Product

with SessionLocal() as db:
    product = db.get(Product, 1)
    
    if product:
        product.price = Decimal("59.99")
        db.commit()
        print(f"Updated price: {product.price}")
    else:
        print("product not found")
        