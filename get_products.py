from sqlalchemy import select
from app.database import SessionLocal
from app.models import Product

with SessionLocal() as db:
    statement = select(Product)
    products = db.scalars(statement).all()
    
    for product in products:
        print(f"ID: {product.id}")
        print(f"Name: {product.name}")
        print(f"Price: {product.price}")
        print(f"Quantity: {product.quantity}")
        print("-" * 30)