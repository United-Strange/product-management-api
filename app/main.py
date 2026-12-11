from fastapi import FastAPI, Depends, HTTPException
from pydantic import BaseModel, Field
from decimal import Decimal
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Product
from sqlalchemy import select
app = FastAPI()


class ProductUpdate(BaseModel):
    name: str = Field(min_length=1)
    price: Decimal = Field(ge=0)
    quantity: int = Field(ge=0)

class ProductCreate(BaseModel):
    name: str = Field(min_length=1)
    price: Decimal = Field(ge=0)
    quantity: int = Field(ge=0)

@app.get("/")
def root():
    return {"message": "Hello World"}

@app.get("/products/{product_id}")
def get_product(product_id: int, db: Session = Depends(get_db)):
    
    product = db.get(Product, product_id)
    
    if product:
        return {
            "product_id" : product.id,
            "product_name" : product.name,
            "product_price" : product.price,
            "product_quantity" : product.quantity
        }
    else:
        raise HTTPException(
            status_code=404,
            detail="Product not found!"
        )
    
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
    
    
@app.put("/products/{product_id}")
def update_product(product_id: int, product: ProductUpdate, db: Session = Depends(get_db)):

    produc = db.get(Product, product_id)

    if not produc:
        raise HTTPException(
            status_code=404,
            detail="Product not found!"
        )

    produc.name = product.name
    produc.price = product.price
    produc.quantity = product.quantity

    db.commit()
    db.refresh(produc)

    return {
        "message": "Product updated successfully",
        "product": {
            "id": produc.id,
            "name": produc.name,
            "price": produc.price,
            "quantity": produc.quantity
        }
    }