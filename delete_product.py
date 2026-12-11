from app.database import SessionLocal
from app.models import Product

with SessionLocal() as db:
    product = db.get(Product, 1)
    
    if product:
        db.delete(product)
        db.commit()
        print("the product has deleted")
    else:
        print("we couldn't found your product!")
        