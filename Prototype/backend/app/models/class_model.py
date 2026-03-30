# app/models/class_model.py
from sqlalchemy import Column, Integer, String, UniqueConstraint
from .base import Base

class Class(Base):
    __tablename__ = 'classes'
    
    class_id = Column(Integer, primary_key=True, autoincrement=True)
    batch_year = Column(Integer, nullable=False)
    department = Column(String(50), nullable=False)
    year = Column(Integer, nullable=False)
    section = Column(String(10), nullable=False)
    
    __table_args__ = (
        UniqueConstraint('batch_year', 'department', 'year', 'section', name='unique_class'),
    )
