from app.models import Product
from app.database import SessionLocal
from sqlalchemy import select, desc

with SessionLocal() as db:
    statement = select(Product).order_by(Product.price.desc())
    products = db.scalars(statement).all()
    
    for product in products:
        print(f"Name: {product.name}")
        print(f"Price: {product.price}")
        print("-" * 30)