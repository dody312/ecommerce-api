from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
import models, schemas, security, jwt
from database import engine, SessionLocal
from security import SECRET_KEY, ALGORITHM
from typing import List

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="E-Commerce API")

# Dependency untuk mendapatkan sesi database per request
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/register", response_model=schemas.UserResponse, status_code=status.HTTP_201_CREATED)
def register_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    # Cek apakah email sudah terdaftar
    db_user = db.query(models.User).filter(models.User.email == user.email).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Hash password dan simpan ke database
    hashed_password = security.get_password_hash(user.password)
    new_user = models.User(email=user.email, password_hash=hashed_password)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

@app.post("/login", response_model=schemas.Token)
def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    # Autentikasi user
    user = db.query(models.User).filter(models.User.email == form_data.username).first()
    if not user or not security.verify_password(form_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Generate JWT
    access_token = security.create_access_token(data={"sub": user.email})
    return {"access_token": access_token, "token_type": "bearer"}

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

# Midleware: Fungsi untuk mencegat request dan memvalidasi token
def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credential",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        #Dekode token JWT menggunakan Secret Key
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except jwt.PyJWTError:
        raise credentials_exception
    
    # Verifikasi apakah user masih ada di database
    user = db.query(models.User).filter(models.User.email == email).first()
    if user is None:
        raise credentials_exception
    return user

# Rute Terlindungi: Membuat Produk Baru
@app.post("/products", response_model=schemas.ProductResponse, status_code=status.HTTP_201_CREATED)
def create_product(product: schemas.ProductCreate, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    # Cek apakah SKU sudah digunakan untuk mencegah duplikasi data
    db_product = db.query(models.Product).filter(models.Product.sku == product.sku).first()
    if db_product:
        raise HTTPException(status_code=400, detail="SKU already registered")
        
    new_product = models.Product(
        sku=product.sku,
        name=product.name,
        price=product.price,
        stock=product.stock
    )
    db.add(new_product)
    db.commit()
    db.refresh(new_product)
    return new_product

# 1. GET ALL PRODUCTS (Membaca semua data produk)
@app.get("/products", response_model=List[schemas.ProductResponse])
def get_all_products(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    products = db.query(models.Product).all()
    return products

# 2. GET PRODUCT BY ID (Membaca detail satu produk)
@app.get("/products/{product_id}", response_model=schemas.ProductResponse)
def get_product_by_id(product_id: str, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    product = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not product:
        raise HTTPException(us_code=404, detail="Product not found")
    return product

# 3. UPDATE PRODUCT (Memperbarui data produk)
@app.put("/products/{product_id}", response_model=schemas.ProductResponse)
def update_product(product_id: str, updated_data: schemas.ProductCreate, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    product_query = db.query(models.Product).filter(models.Product.id == product_id)
    product = product_query.first()

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    # Validasi jika SKU diubah dan ternyata sudah digunakan oleh produk lain
    if updated_data.sku != product.sku:
        sku_check = db.query(models.Product).filter(models.Product.sku == updated_data.sku).first()
        if sku_check:
            raise HTTPException(status_code=400, detail="SKU already registered by another product")
        
    product_query.update(updated_data.dict(), synchronize_session=False)
    db.commit()
    db.refresh(product)
    return product

# 4. DELETE PRODUCT (Menghapus procuk dari sistem)
@app.delete("/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(product_id:str, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    product_query = db.query(models.Product).filter(models.Product.id == product_id)
    product = product_query.first()

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    product_query.delete(synchronize_session=False)
    db.commit()
    return None