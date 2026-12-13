from fastapi import FastAPI, Depends, HTTPException
from pydantic import BaseModel, Field
from decimal import Decimal
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Product
from sqlalchemy import select, schema
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["*"],
)


class ProductPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1)
    price: Decimal | None = Field(default=None, ge=0)
    quantity: int | None = Field(default=None, ge=0)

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
    
@app.patch("/products/{product_id}")
def patch_product(product_id: int, product: ProductPatch, db: Session = Depends(get_db)):

    produc = db.get(Product, product_id)

    if not produc:
        raise HTTPException(
            status_code=404,
            detail="Product not found!"
        )

    update_data = product.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=400,
            detail="No fields provided for update!"
        )

    if any(value is None for value in update_data.values()):
        raise HTTPException(
            status_code=422,
            detail="Fields cannot be null!"
        )

    for key, value in update_data.items():
        setattr(produc, key, value)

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
    
@app.delete("/products/{product_id}")
def delete_product(product_id : int, db: Session = Depends(get_db)):
    product = db.get(Product, product_id)
    if product:
        db.delete(product)
        db.commit()
        return {"message" : "Product deleted successfully!"}
    if product is None:
        raise HTTPException(
            status_code=404,
            detail=f"no product with {product_id} to delete!! "
        )

@app.get("/products")
def minimum_price_filter(min_price: int, db: Session = Depends(get_db)):
    product = db.scalars(select(Product).where(Product.price >= min_price)).all()
    if not product:
        raise HTTPException(
            status_code=404,
            detail={"Message : no product on this price range ! "}
        )
    return product