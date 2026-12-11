from fastapi import FastAPI, Depends
from pydantic import BaseModel, Field
from decimal import Decimal
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Product
from sqlalchemy import select
app = FastAPI()

class ProductCreate(BaseModel):
    name: str = Field(min_length=1)
    price: Decimal = Field(ge=0)
    quantity: int = Field(ge=0)

@app.get("/")
def root():
    return {"message": "Hello World"}

@app.get("/products/{product_id}")
def get_product(product_id: int):
    return {"product_id": product_id}

@app.get("/products")
def list_products(db: Session = Depends(get_db)):
    products = db.scalars(select(Product)).all()

    return products
    
@app.post("/products")
def create_product(product: ProductCreate, db: Session = Depends(get_db)):
    
    new_product = Product(
        name = product.name,
        price = product.price,
        quantity = product.quantity
    )
    
    db.add(new_product)
    db.commit()
    db.refresh(new_product)
    
    
    return {
        "message": "Product created successfully",
        "product": {
            "id": new_product.id,
            "name": new_product.name,
            "price": new_product.price,
            "quantity": new_product.quantity
        }
    }