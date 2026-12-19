from fastapi import FastAPI, Depends, HTTPException, Query
from pydantic import BaseModel, Field, ConfigDict
from decimal import Decimal
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Product
from sqlalchemy import select
from fastapi.middleware.cors import CORSMiddleware
from typing import Literal

app = FastAPI()
PAGE_SIZE = 10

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
    
class ProductDetailResponse(BaseModel):
    product_id: int = Field(ge=0)
    product_name: str = Field(min_length=1)
    product_price: Decimal = Field(ge=0)
    product_quantity: int = Field(ge=0)
    
class ProductDataResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    name: str
    price: Decimal
    quantity: int

class ProductMutationResponse(BaseModel):
    message: str
    product: ProductDataResponse
    
@app.get("/")
def root():
    return {"message": "Hello World"}

@app.get("/products/{product_id}",
         response_model= ProductDetailResponse)
def get_product(product_id: int, db: Session = Depends(get_db)):
    
    product = db.get(Product, product_id)
    
    if product:
        return {
            "product_id" : product.id,
            "product_name" : product.name,
            "product_price" : product.price,
            "product_quantity" : product.quantity,
            "security" : "test"
        }
    else:
        raise HTTPException(
            status_code=404,
            detail="Product not found!"
        )
    
@app.get("/products",
         response_model=list[ProductDetailResponse])
def list_products(
    min_price: Decimal | None = None,
    max_price: Decimal | None = None,
    search_name: str | None = None,
    sort_order: Literal["asc", "desc"] = "asc",
    page: int = Query(default=1, ge=1),
    db: Session = Depends(get_db)
):

    statement = select(Product)

    if sort_order == "desc":
        statement = statement.order_by(Product.price.desc())
    else:
        statement = statement.order_by(Product.price.asc())

    if search_name is not None:
        statement = statement.where(
            Product.name.ilike(f"%{search_name}%")
        )

    if min_price is not None:
        statement = statement.where(Product.price >= min_price)

    if max_price is not None:
        statement = statement.where(Product.price <= max_price)

    offset = (page - 1) * PAGE_SIZE

    statement = statement.offset(offset).limit(PAGE_SIZE)

    products = db.scalars(statement).all()
    
    
    result = []

    for product in products:
        result.append({
            "product_id": product.id,
            "product_name": product.name,
            "product_price": product.price,
            "product_quantity": product.quantity
        })

    return result

  
@app.post("/products",
          response_model=ProductMutationResponse)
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
        "product": new_product
    }
    
    
@app.put("/products/{product_id}",
         response_model=ProductMutationResponse)
def update_product(product_id: int, product: ProductUpdate, db: Session = Depends(get_db)):

    producs = db.get(Product, product_id)

    if not producs:
        raise HTTPException(
            status_code=404,
            detail="Product not found!"
        )

    producs.name = product.name
    producs.price = product.price
    producs.quantity = product.quantity

    db.commit()
    db.refresh(producs)

    return {
        "message": "Product updated successfully",
        "product": {
            "id": producs.id,
            "name": producs.name,
            "price": producs.price,
            "quantity": producs.quantity
        }
    }
    
@app.patch("/products/{product_id}",
           response_model=ProductMutationResponse)
def patch_product(product_id: int, product: ProductPatch, db: Session = Depends(get_db)):

    producs = db.get(Product, product_id)

    if not producs:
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
        setattr(producs, key, value)

    db.commit()
    db.refresh(producs)

    return {
        "message": "Product updated successfully",
        "product": {
            "id": producs.id,
            "name": producs.name,
            "price": producs.price,
            "quantity": producs.quantity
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
