# -*- coding:utf-8 -*-
""" 
@Project  :fastapi_shuji
@File     :models.py
@Author   :zhangyk
@Date     :2026/10/28 08:51
"""
from sqlalchemy import Column,Integer,String

from database import Base


class User(Base):
    __tablename__ = "user"
    id = Column(Integer,primary_key=True,index=True)
    username = Column(String(20))
    password = Column(String(20))


class Book(Base):
    __tablename__ = "book"

    id = Column(Integer,primary_key=True,index=True)
    poster = Column(String(60))
    title = Column(String(120))
    author = Column(String(30))
    user_id = Column(Integer)

class Excerpt(Base):
    __tablename__ = "excerpt"
    id = Column(Integer,primary_key=True,index=True)
    content  = Column(String(200))
    user_id = Column(Integer)
    book_id = Column(Integer)