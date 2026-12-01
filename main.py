# -*- coding:utf-8 -*-
""" 
@Project  :fastapi_shuji
@File     :main.py
@Author   :zhangyk
@Date     :2026/10/28 08:51
"""
from fastapi import FastAPI,Depends,HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel,Field
from sqlalchemy.orm import Session
from database import get_db
from models import Book,User,Excerpt
import uvicorn

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def get():
    return {"msg":"Hello World"}

class UserRegister(BaseModel):
    username:str = Field(min_length=2,max_length=20)
    password:str = Field(min_length=6,max_length=20)


@app.post("/user/register")
def post_user_register(formdata:UserRegister,db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == formdata.username).first()
    if user:
        raise HTTPException(status_code=400,detail="用户已存在")
    db_user = User(**formdata.model_dump())
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return {"msg":"注册成功","data":db_user}

@app.post("/user/login")
def post_user_login(formdata:UserRegister,db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == formdata.username).first()
    if not user:
        raise HTTPException(status_code=401,detail="用户密码不正确")
    if user.password != formdata.password:
        raise HTTPException(status_code=401, detail="用户密码不正确")
    return {"msg":"登录成功","data":{
        "username":user.username,
        "user_id":user.id
    }}

# 图书模块


# 增   http://127.0.0.1:8000/book?user_id=1
class BookCreate(BaseModel):
    title: str = Field(min_length=2, max_length=120)
    author: str = Field(min_length=2, max_length=30)
    poster: str = ''

@app.post("/book")
def create_book(user_id: int, formData: BookCreate, db: Session = Depends(get_db)):
    # 获取参数并过滤  poster 可选   title必须 4-120   author 2-30   user_id 查询参数必须
    # 操作数据库
    # - 根据 user_id 查询用户是否存在  不存在-则报错、存在继续
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=400, detail="用户不存在")
    # - 根据 user_id 和 title 查询自己的书籍是否存在  存在-则报错、不存在-则继续
    # select * from book where user_id = Query传递的用户编号 and  title = 表单传递的标题
    book = db.query(Book).filter(Book.user_id == user_id, Book.title == formData.title).first()
    if book:
        raise HTTPException(status_code=400, detail="书名已存在")
    # - 插入
    # db_book = Book(title=formData.title, author=formData.author, poster=formData.poster, user_id=user_id)
    # db_book = Book(title=formData.title, author=formData.author, poster=formData.poster, 少了用户编号)
    db_book = Book(**formData.model_dump(), user_id=user_id)
    db.add(db_book)
    db.commit()
    db.refresh(db_book)
    # 返回数据
    return {"message": f"操作成功"}



# 删  http://127.0.0.1:8000/book/5/delete?user_id=1    ?号前面是path传参 后面是query传参  实战少见  咱们这里特殊强制弄的
@app.delete("/book/{book_id}/delete")
def delete_book(book_id: int, user_id: int, db: Session = Depends(get_db)):
    # 细节1：上面book_id 是路径path获取参数、 user_id是query获取参数
    # 细节2：book_id和user_id顺序随便换  谁放第一个都行   因为fastapi底层会自动识别  是如何获取

    # 获取参数并过滤 book_id 必须
    # 操作数据库
    # - 根据 user_id 查询用户是否存在  不存在-则报错、存在继续
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=400, detail="用户不存在")
    # - 根据 book_id 查询书籍是否存在  不存在-则报错、存在继续
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=400, detail="书籍不存在")
    # - 判断是否是当前用户的
    if book.user_id != user_id:
        raise HTTPException(status_code=403, detail="无权操作")
    # - 删除
    db.delete(book)
    db.commit()
    # 返回数据
    return {"message": f"操作数据"}


# 改   http://127.0.0.1:8000/book/5/update?user_id=1
class BookUpdate(BaseModel):
    title: str = Field(min_length=2, max_length=20)
    author: str = Field(min_length=2, max_length=30)
    poster: str = ''
@app.put("/book/{book_id}/update")
def update_book(book_id: int, user_id: int, formData: BookUpdate, db: Session = Depends(get_db)):
    # 获取参数并过滤 book_id 必须  user_id 必须  表单输入的数据
    # 操作数据库
    # - 根据 user_id 查询用户是否存在  不存在-则报错、存在继续  假设传递的用户编号5
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=400, detail="用户不存在")
    # - 根据 book_id 查询书籍是否存在  不存在-则报错、存在继续  select * from book where id = 7777 问你能保证777这条数据的user_id一定是5吗   项目点击一般没事，就怕你用swagger ui测试的时候随便乱写
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=400, detail="书籍不存在")
    # - 鉴权 是不是当前用户的
    if book.user_id != user_id:
        raise HTTPException(status_code=403, detail="无权操作")
    # - 修改
    book.title = formData.title
    book.author = formData.author
    book.poster = formData.poster
    db.commit()
    db.refresh(book)
    # 返回数据
    return {"message": f"操作成功"}

# 查
@app.get("/books")
def get_books(user_id: int, db: Session = Depends(get_db)):
    # 获取参数并过滤 user_id 必须
    # 操作数据库
    # - 根据 user_id 查询用户是否存在  不存在-则报错、存在继续
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=400, detail="用户不存在")
    # - 根据 user_id 查询书籍  存在-则返回、不存在-则返回空列表
    books = db.query(Book).filter(Book.user_id == user_id).all()
    # 返回数据
    return {"message": "查询成功","data": books}




import os
from fastapi import UploadFile, File
from fastapi.staticfiles import StaticFiles
app.mount("/upload", StaticFiles(directory="upload"), name="upload")
@app.post("/upload")
def upload(file: UploadFile = File(...)):
    os.makedirs("upload", exist_ok=True)
    save_path = f"upload/{file.filename}"
    with open(save_path, "wb") as f:
        f.write(file.file.read())
    return {"message": "上传成功", "path": save_path}


class BookExcerpt(BaseModel):
    content :str = Field(min_length=10,max_length=200)
@app.post("/book/excerpt")
def post_book_excerpt(formData:BookExcerpt,user_id:int,book_id:int,db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=400,detail="用户不存在")
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=400, detail="书籍不存在")
    if book.user_id != user_id:
        raise HTTPException(status_code=403, detail="无权操作")
    db_excerpt = Excerpt(**formData.model_dump(),user_id=user_id,book_id=book_id)
    db.add(db_excerpt)
    db.commit()
    db.refresh(db_excerpt)
    return {"msg":"创建成功","data":db_excerpt}

@app.delete("/book/excerpt/{excerpt_id}/delete")
def delete_book_excerpt(excerpt_id:int,user_id:int,book_id:int,db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=400, detail="用户不存在")
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=400, detail="书籍不存在")
    if book.user_id != user_id:
        raise HTTPException(status_code=403, detail="无权操作")
    excerpt = db.query(Excerpt).filter(Excerpt.id == excerpt_id, Excerpt.user_id == user_id,Excerpt.book_id == book_id).first()
    if not excerpt:
        raise HTTPException(status_code=400, detail="摘抄不存在")
    db.delete(excerpt)
    db.commit()
    return {"msg":"删除成功"}

@app.put("/book/excerpt/{excerpt_id}/update")
def update_book_excerpt(excerpt_id:int,user_id:int,book_id:int,formData:BookExcerpt,db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=400, detail="用户不存在")
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=400, detail="书籍不存在")
    if book.user_id != user_id:
        raise HTTPException(status_code=403, detail="无权操作")
    excerpt = db.query(Excerpt).filter(Excerpt.id == excerpt_id,Excerpt.user_id == user_id,Excerpt.book_id == book_id).first()
    if not excerpt:
        raise HTTPException(status_code=400, detail="摘抄不存在")
    excerpt.content = formData.content
    db.commit()
    db.refresh(excerpt)
    return {"msg":"操作成功"}
@app.get("/book/excerpt")
def get_book_excerpt(user_id:int,book_id:int,db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=400, detail="用户不存在")
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=400, detail="书籍不存在")
    if book.user_id != user_id:
        raise HTTPException(status_code=403, detail="无权操作")
    excerpts = db.query(Excerpt).filter( Excerpt.book_id== book_id,Excerpt.user_id == user_id).all()
    return {"msg":"查询成功","data":excerpts}



if __name__ == '__main__':
    uvicorn.run(app,host="127.0.0.1",port=8000)