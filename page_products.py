from app.models import Product
from app.database import SessionLocal
from sqlalchemy import select

with SessionLocal() as db:
    statement = select(Product).order_by(Product.price.desc(), Product.id.asc()).limit(2).offset(2)
    
    products = db.scalars(statement).all()

for product in products:
    print(f"ID: {product.id}")
    print(f"Name: {product.name}")
    print(f"Price: {product.price}")
    print("-" * 30)