from fastapi import FastAPI, Depends, HTTPException, Query
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from decimal import Decimal
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Product, User
from sqlalchemy import select
from fastapi.middleware.cors import CORSMiddleware
from typing import Literal
from datetime import datetime
from security import hash_password, verify_password, create_access_token, decode_access_token
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jwt.exceptions import InvalidTokenError
app = FastAPI()
PAGE_SIZE = 10



bearer_scheme = HTTPBearer()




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

class LoginInfo(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)

class ProductUpdate(BaseModel):
    name: str = Field(min_length=1)
    price: Decimal = Field(ge=0)
    quantity: int = Field(ge=0)

class ProductCreate(BaseModel):
    name: str = Field(min_length=1)
    price: Decimal = Field(ge=0)
    quantity: int = Field(ge=0)
    
class ProductDetailResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    product_id: int = Field(validation_alias="id",ge=0)
    product_name: str = Field(validation_alias="name",min_length=1)
    product_price: Decimal = Field(validation_alias="price",ge=0)
    product_quantity: int = Field(validation_alias="quantity",ge=0)

class UserCreate(BaseModel):
    username: str = Field(min_length=1)
    email: EmailStr
    password: str = Field(min_length=8)

class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: EmailStr
    created_at: datetime
    is_active: bool

class UserRegistrationResponse(BaseModel):
    message: str
    account_info: UserResponse

class UserLoginMessageResponse(BaseModel):
    message: str
    access_token: str
    token_type: str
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
        return product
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
    
    
    return products

  
@app.post("/products",
          response_model=ProductMutationResponse,
          status_code=201)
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
        "product": producs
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
        "product": producs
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
@app.post("/users/register", response_model=UserRegistrationResponse, status_code=201)
def user_register(user_info: UserCreate, db: Session = Depends(get_db)):
    statement = select(User).where(User.email == user_info.email)
    statement_2 = select(User).where(User.username == user_info.username)
    check_email = db.scalars(statement).first()
    check_username = db.scalars(statement_2).first()
    if check_username:
        raise HTTPException(
            status_code=409,
            detail= "there is an username like this"
        )
    if check_email:
            raise HTTPException(
                status_code=409,
                detail="there is an account with this email!"
            )
    else:
        new_user = User(
            username = user_info.username,
            email = user_info.email,
            password_hash = hash_password(user_info.password)
        )
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        return{
            "message" : "Your account has seccesfuly created!",
            "account_info" : new_user
        }
@app.post("/users/login", response_model=UserLoginMessageResponse)
def login(Login: LoginInfo, db:Session = Depends(get_db)):
    validation = db.scalar(select(User).where(User.email == Login.email))
    if validation is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )
    if not verify_password(Login.password, validation.password_hash):
        raise HTTPException(
            status_code=401,
            detail= "Invalid email or password"
        )
    if not validation.is_active:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )
    else:
        return {
            "message": "you have seccesfuly logined",
            "access_token": create_access_token(
                {"sub": str(validation.id)}
                ),
            "token_type": "bearer"
                }
def get_current_user(
        credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
        db: Session = Depends(get_db)
):
    try:
        user_info = decode_access_token(credentials.credentials)
        user_id = int(user_info["sub"])
    except(InvalidTokenError, ValueError, TypeError):
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication"
        )
    validation = db.get(User, user_id)

    if validation is None or not validation.is_active:
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication credentials"
        )
    return validation

@app.get("/users/me",response_model=UserResponse)
def get_my_profile(current_user: User = Depends(get_current_user)):
    return current_user

