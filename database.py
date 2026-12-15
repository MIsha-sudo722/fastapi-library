from sqlalchemy import create_engine, Column, Integer, String, ForeignKey, Table
from sqlalchemy.orm import sessionmaker, declarative_base, relationship
from datetime import datetime

engine = create_engine("sqlite:///library.db", connect_args={"check_same_thread": False})
Base = declarative_base()
SessionLocal = sessionmaker(bind=engine)

# Таблица связи "многие ко многим" (книги и жанры)
book_genre = Table(
    'book_genre',
    Base.metadata,
    Column('book_id', Integer, ForeignKey('books.id', ondelete='CASCADE')),
    Column('genre_id', Integer, ForeignKey('genres.id', ondelete='CASCADE'))
)

class Author(Base):
    __tablename__ = "authors"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    bio = Column(String, nullable=True)
    birth_year = Column(Integer, nullable=True)
    
    # Связи
    books = relationship("Book", back_populates="author", cascade="all, delete-orphan")
    
    def to_dict(self):
        return {"id": self.id, "name": self.name, "bio": self.bio or "", "birth_year": self.birth_year}

class Genre(Base):
    __tablename__ = "genres"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, unique=True)
    description = Column(String, nullable=True)
    
    # Связи
    books = relationship("Book", secondary=book_genre, back_populates="genres")
    
    def to_dict(self):
        return {"id": self.id, "name": self.name, "description": self.description or ""}

class Book(Base):
    __tablename__ = "books"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    year = Column(Integer, nullable=True)
    pages = Column(Integer, nullable=True)
    created_at = Column(Integer, default=lambda: int(datetime.now().timestamp()))
    
    # Внешние ключи
    author_id = Column(Integer, ForeignKey("authors.id", ondelete="CASCADE"))
    
    # Связи
    author = relationship("Author", back_populates="books")
    genres = relationship("Genre", secondary=book_genre, back_populates="books")
    
    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "year": self.year,
            "pages": self.pages,
            "author": self.author.name if self.author else None,
            "author_id": self.author_id,
            "genres": [g.name for g in self.genres]
        }

Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_test_data():
    db = SessionLocal()
    if db.query(Author).count() == 0:
        # Авторы
        authors = [
            Author(name="Лев Толстой", bio="Великий русский писатель", birth_year=1828),
            Author(name="Фёдор Достоевский", bio="Классик русской литературы", birth_year=1821),
            Author(name="Антон Чехов", bio="Мастер короткого рассказа", birth_year=1860),
            Author(name="Михаил Булгаков", bio="Советский писатель и драматург", birth_year=1891)
        ]
        db.add_all(authors)
        db.flush()
        
        # Жанры
        genres = [
            Genre(name="Роман", description="Крупное эпическое произведение"),
            Genre(name="Повесть", description="Средняя литературная форма"),
            Genre(name="Рассказ", description="Малая литературная форма"),
            Genre(name="Драма", description="Пьесы и драматические произведения"),
            Genre(name="Сатира", description="Сатирические произведения")
        ]
        db.add_all(genres)
        db.flush()
        
        # Книги
        books = [
            Book(title="Война и мир", year=1869, pages=1300, author_id=1),
            Book(title="Анна Каренина", year=1877, pages=864, author_id=1),
            Book(title="Преступление и наказание", year=1866, pages=672, author_id=2),
            Book(title="Идиот", year=1869, pages=640, author_id=2),
            Book(title="Вишнёвый сад", year=1904, pages=96, author_id=3),
            Book(title="Чайка", year=1896, pages=112, author_id=3),
            Book(title="Мастер и Маргарита", year=1967, pages=480, author_id=4)
        ]
        db.add_all(books)
        db.flush()
        
        # Привязка жанров к книгам
        books[0].genres = [genres[0], genres[4]]  # Война и мир - Роман, Сатира
        books[2].genres = [genres[0], genres[2]]  # Преступление и наказание - Роман, Рассказ
        books[4].genres = [genres[3], genres[1]]  # Вишнёвый сад - Драма, Повесть
        books[6].genres = [genres[0], genres[4]]  # Мастер и Маргарита - Роман, Сатира
        
        db.commit()
        print("✅ Тестовые данные добавлены в БД")
    db.close()

init_test_data()
