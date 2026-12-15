from fastapi import FastAPI, Depends, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session
from sqlalchemy import or_
from database import Author, Book, Genre, book_genre, get_db
import html
import os

app = FastAPI(title="Библиотека", description="Управление библиотекой", version="2.0")

HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Библиотека</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; background: #f5f5f5; }
        .container { max-width: 1200px; margin: 0 auto; }
        h1 { color: #333; text-align: center; }
        .card { background: white; padding: 20px; border-radius: 8px; margin-bottom: 20px; box-shadow: 0 2px 5px rgba(0,0,0,0.1); }
        .card h3 { margin-top: 0; color: #2c3e50; }
        input, select, textarea { padding: 8px; margin: 5px; border: 1px solid #ddd; border-radius: 4px; }
        button { padding: 8px 15px; margin: 5px; cursor: pointer; background: #4CAF50; color: white; border: none; border-radius: 4px; }
        button:hover { background: #45a049; }
        .delete-btn { background: #ff4444; color: white; padding: 5px 10px; text-decoration: none; border-radius: 4px; font-size: 12px; }
        .delete-btn:hover { background: #cc0000; }
        .edit-btn { background: #ffc107; color: black; padding: 5px 10px; text-decoration: none; border-radius: 4px; font-size: 12px; }
        .edit-btn:hover { background: #e0a800; }
        table { width: 100%; border-collapse: collapse; margin-top: 10px; background: white; }
        th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
        th { background: #f2f2f2; }
        .search-box { display: flex; gap: 10px; margin-bottom: 20px; align-items: center; }
        .search-box input { flex: 1; padding: 10px; }
        .search-box button { padding: 10px 20px; }
        .form-row { display: flex; gap: 10px; flex-wrap: wrap; margin-bottom: 10px; }
        .form-group { flex: 1; min-width: 150px; }
        .form-group label { display: block; font-size: 12px; color: #666; margin-bottom: 5px; }
        .form-group input, .form-group select { width: 100%; margin: 0; }
        .stats { display: flex; gap: 20px; margin-bottom: 20px; }
        .stat-card { background: white; padding: 15px; border-radius: 8px; text-align: center; flex: 1; box-shadow: 0 2px 5px rgba(0,0,0,0.1); }
        .stat-number { font-size: 28px; font-weight: bold; color: #4CAF50; }
        .badge-genre { background: #667eea; margin: 2px; padding: 3px 8px; border-radius: 12px; color: white; font-size: 11px; display: inline-block; }
        hr { margin: 20px 0; }
    </style>
</head>
<body>
<div class="container">
    <h1>📚 Библиотека</h1>
    
    <!-- Статистика -->
    <div class="stats">
        <div class="stat-card"><div class="stat-number">{stats_books}</div><div>Книг</div></div>
        <div class="stat-card"><div class="stat-number">{stats_authors}</div><div>Авторов</div></div>
        <div class="stat-card"><div class="stat-number">{stats_genres}</div><div>Жанров</div></div>
    </div>
    
    <!-- Поиск -->
    <div class="card">
        <h3>🔍 Поиск</h3>
        <form action="/search" method="get" class="search-box">
            <input type="text" name="q" placeholder="Поиск книг, авторов, жанров..." value="{search_query}">
            <button type="submit">Искать</button>
            {search_reset_button}
        </form>
    </div>
    
    <!-- Добавить книгу -->
    <div class="card">
        <h3>📖 Добавить книгу</h3>
        <form action="/add_book" method="post">
            <div class="form-row">
                <div class="form-group">
                    <label>Название</label>
                    <input type="text" name="title" placeholder="Название книги" required>
                </div>
                <div class="form-group">
                    <label>Автор</label>
                    <select name="author_id" required>
                        <option value="">Выберите автора</option>
                        {authors_options}
                    </select>
                </div>
                <div class="form-group">
                    <label>Год</label>
                    <input type="number" name="year" placeholder="Год">
                </div>
            </div>
            <div class="form-row">
                <div class="form-group">
                    <label>Жанры (Ctrl+выбор)</label>
                    <select name="genre_ids" multiple size="3" style="height: 80px;">
                        {genres_options}
                    </select>
                </div>
            </div>
            <button type="submit">Добавить книгу</button>
        </form>
    </div>
    
    <!-- Добавить автора -->
    <div class="card">
        <h3>✍️ Добавить автора</h3>
        <form action="/add_author" method="post">
            <div class="form-row">
                <div class="form-group">
                    <input type="text" name="name" placeholder="Имя автора" required>
                </div>
                <div class="form-group">
                    <input type="number" name="birth_year" placeholder="Год рождения">
                </div>
            </div>
            <button type="submit">Добавить автора</button>
        </form>
    </div>
    
    <!-- Добавить жанр -->
    <div class="card">
        <h3>🎭 Добавить жанр</h3>
        <form action="/add_genre" method="post">
            <div class="form-row">
                <div class="form-group">
                    <input type="text" name="name" placeholder="Название жанра" required>
                </div>
                <div class="form-group">
                    <input type="text" name="description" placeholder="Описание">
                </div>
            </div>
            <button type="submit">Добавить жанр</button>
        </form>
    </div>
    
    <!-- Таблица книг -->
    <div class="card">
        <h3>📖 Книги</h3>
        <table>
            <thead>
                <tr><th>ID</th><th>Название</th><th>Год</th><th>Автор</th><th>Жанры</th><th>Действия</th></tr>
            </thead>
            <tbody>
                {books_table}
            </tbody>
        </table>
    </div>
    
    <!-- Таблица авторов -->
    <div class="card">
        <h3>✍️ Авторы</h3>
        <table>
            <thead>
                <tr><th>ID</th><th>Имя</th><th>Год рождения</th><th>Книг</th><th>Действия</th></tr>
            </thead>
            <tbody>
                {authors_table}
            </tbody>
        </table>
    </div>
    
    <!-- Таблица жанров -->
    <div class="card">
        <h3>🎭 Жанры</h3>
        <table>
            <thead>
                <tr><th>ID</th><th>Название</th><th>Книг</th><th>Действия</th></tr>
            </thead>
            <tbody>
                {genres_table}
            </tbody>
        </table>
    </div>
</div>
</body>
</html>
'''

@app.get("/", response_class=HTMLResponse)
def home(request: Request, db: Session = Depends(get_db), search: str = None):
    # Получаем всех авторов и жанры для форм
    all_authors = db.query(Author).all()
    all_genres = db.query(Genre).all()
    
    # ===== КНИГИ =====
    books_query = db.query(Book)
    if search:
        books_query = books_query.join(Author).filter(
            or_(
                Book.title.contains(search),
                Author.name.contains(search)
            )
        )
    books = books_query.all()
    
    books_table = ""
    for book in books:
        # Собираем жанры книги
        genres_list = book.genres
        genres_html = " ".join([f'<span class="badge-genre">{html.escape(g.name)}</span>' for g in genres_list])
        if not genres_html:
            genres_html = "-"
        
        books_table += f"""
        <tr>
            <td>{book.id}</td>
            <td><strong>{html.escape(book.title)}</strong></td>
            <td>{book.year or "-"}</td>
            <td>{html.escape(book.author.name) if book.author else "-"}</td>
            <td>{genres_html}</td>
            <td>
                <a href="/edit_book/{book.id}" class="edit-btn">✏️</a>
                <a href="/delete_book/{book.id}" class="delete-btn" onclick="return confirm('Удалить книгу?')">🗑️</a>
            </td>
        </tr>
        """
    if not books_table:
        books_table = '<tr><td colspan="6" style="text-align: center">Нет книг</td></tr>'
    
    # ===== АВТОРЫ (без биографии) =====
    authors_query = db.query(Author)
    if search:
        authors_query = authors_query.filter(Author.name.contains(search))
    authors = authors_query.all()
    
    authors_table = ""
    for author in authors:
        book_count = len(author.books)
        authors_table += f"""
        <tr>
            <td>{author.id}</td>
            <td><strong>{html.escape(author.name)}</strong></td>
            <td>{author.birth_year or "-"}</td>
            <td>{book_count}</td>
            <td>
                <a href="/edit_author/{author.id}" class="edit-btn">✏️</a>
                <a href="/delete_author/{author.id}" class="delete-btn" onclick="return confirm('Удалить автора и все его книги?')">🗑️</a>
            </td>
        </tr>
        """
    if not authors_table:
        authors_table = '<tr><td colspan="5" style="text-align: center">Нет авторов</td></tr>'
    
    # ===== ЖАНРЫ =====
    genres_query = db.query(Genre)
    if search:
        genres_query = genres_query.filter(Genre.name.contains(search))
    genres = genres_query.all()
    
    genres_table = ""
    for genre in genres:
        book_count = len(genre.books)
        genres_table += f"""
        <tr>
            <td>{genre.id}</td>
            <td><strong>{html.escape(genre.name)}</strong></td>
            <td>{book_count}</td>
            <td>
                <a href="/edit_genre/{genre.id}" class="edit-btn">✏️</a>
                <a href="/delete_genre/{genre.id}" class="delete-btn" onclick="return confirm('Удалить жанр?')">🗑️</a>
            </td>
        </tr>
        """
    if not genres_table:
        genres_table = '<tr><td colspan="4" style="text-align: center">Нет жанров</td></tr>'
    
    # Опции для форм
    authors_options = ""
    for author in all_authors:
        authors_options += f'<option value="{author.id}">{html.escape(author.name)}</option>'
    
    genres_options = ""
    for genre in all_genres:
        genres_options += f'<option value="{genre.id}">{html.escape(genre.name)}</option>'
    
    # Кнопка сброса
    search_reset_button = ""
    if search:
        search_reset_button = '<a href="/"><button type="button">Сбросить</button></a>'
    
    # Статистика
    stats_books = db.query(Book).count()
    stats_authors = db.query(Author).count()
    stats_genres = db.query(Genre).count()
    
    # Подготовка HTML
    html_content = HTML_TEMPLATE
    html_content = html_content.replace("{books_table}", books_table)
    html_content = html_content.replace("{authors_table}", authors_table)
    html_content = html_content.replace("{genres_table}", genres_table)
    html_content = html_content.replace("{authors_options}", authors_options)
    html_content = html_content.replace("{genres_options}", genres_options)
    html_content = html_content.replace("{search_query}", html.escape(search or ""))
    html_content = html_content.replace("{search_reset_button}", search_reset_button)
    html_content = html_content.replace("{stats_books}", str(stats_books))
    html_content = html_content.replace("{stats_authors}", str(stats_authors))
    html_content = html_content.replace("{stats_genres}", str(stats_genres))
    
    return HTMLResponse(content=html_content)

@app.get("/search", response_class=RedirectResponse)
def search_redirect(q: str = ""):
    if q:
        return RedirectResponse(url=f"/?search={q}", status_code=303)
    return RedirectResponse(url="/", status_code=303)

# ========== CRUD ДЛЯ КНИГ ==========
@app.post("/add_book")
def add_book_post(title: str = Form(...), author_id: int = Form(...), year: int = Form(None), genre_ids: list[int] = Form([]), db: Session = Depends(get_db)):
    book = Book(title=title, year=year, pages=None, author_id=author_id)
    db.add(book)
    db.flush()
    if genre_ids:
        genres = db.query(Genre).filter(Genre.id.in_(genre_ids)).all()
        book.genres = genres
    db.commit()
    return RedirectResponse(url="/", status_code=303)

@app.get("/edit_book/{book_id}", response_class=HTMLResponse)
def edit_book_form(book_id: int, db: Session = Depends(get_db)):
    book = db.query(Book).filter(Book.id == book_id).first()
    authors = db.query(Author).all()
    genres = db.query(Genre).all()
    
    authors_options = ""
    for author in authors:
        selected = "selected" if author.id == book.author_id else ""
        authors_options += f'<option value="{author.id}" {selected}>{html.escape(author.name)}</option>'
    
    genres_checkboxes = ""
    for genre in genres:
        checked = "checked" if genre in book.genres else ""
        genres_checkboxes += f'<label><input type="checkbox" name="genre_ids" value="{genre.id}" {checked}> {html.escape(genre.name)}</label><br>'
    
    return f'''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Редактировать книгу</title>
        <style>
            body {{ font-family: Arial; margin: 50px; }}
            input, select {{ padding: 8px; margin: 5px; }}
            button {{ padding: 8px 15px; background: #4CAF50; color: white; border: none; cursor: pointer; }}
        </style>
    </head>
    <body>
        <h1>✏️ Редактировать книгу</h1>
        <form action="/update_book/{book_id}" method="post">
            <div><label>Название:</label><br><input type="text" name="title" value="{html.escape(book.title)}" required></div>
            <div><label>Автор:</label><br><select name="author_id">{authors_options}</select></div>
            <div><label>Год:</label><br><input type="number" name="year" value="{book.year or ''}"></div>
            <div><label>Жанры:</label><br>{genres_checkboxes}</div>
            <button type="submit">Сохранить</button>
            <a href="/"><button type="button">Отмена</button></a>
        </form>
    </body>
    </html>
    '''

@app.post("/update_book/{book_id}")
def update_book(book_id: int, title: str = Form(...), author_id: int = Form(...), year: int = Form(None), genre_ids: list[int] = Form([]), db: Session = Depends(get_db)):
    book = db.query(Book).filter(Book.id == book_id).first()
    if book:
        book.title = title
        book.author_id = author_id
        book.year = year
        book.genres = db.query(Genre).filter(Genre.id.in_(genre_ids)).all()
        db.commit()
    return RedirectResponse(url="/", status_code=303)

@app.get("/delete_book/{book_id}")
def delete_book(book_id: int, db: Session = Depends(get_db)):
    book = db.query(Book).filter(Book.id == book_id).first()
    if book:
        db.delete(book)
        db.commit()
    return RedirectResponse(url="/", status_code=303)

# ========== CRUD ДЛЯ АВТОРОВ (без биографии) ==========
@app.post("/add_author")
def add_author_post(name: str = Form(...), birth_year: int = Form(None), db: Session = Depends(get_db)):
    author = Author(name=name, bio=None, birth_year=birth_year)
    db.add(author)
    db.commit()
    return RedirectResponse(url="/", status_code=303)

@app.get("/edit_author/{author_id}", response_class=HTMLResponse)
def edit_author_form(author_id: int, db: Session = Depends(get_db)):
    author = db.query(Author).filter(Author.id == author_id).first()
    return f'''
    <!DOCTYPE html>
    <html>
    <head><title>Редактировать автора</title>
    <style>
        body {{ font-family: Arial; margin: 50px; }}
        input {{ padding: 8px; margin: 5px; width: 300px; }}
        button {{ padding: 8px 15px; background: #4CAF50; color: white; border: none; cursor: pointer; }}
    </style>
    </head>
    <body>
        <h1>✏️ Редактировать автора</h1>
        <form action="/update_author/{author_id}" method="post">
            <div><label>Имя:</label><br><input type="text" name="name" value="{html.escape(author.name)}" required></div>
            <div><label>Год рождения:</label><br><input type="number" name="birth_year" value="{author.birth_year or ''}"></div>
            <button type="submit">Сохранить</button>
            <a href="/"><button type="button">Отмена</button></a>
        </form>
    </body>
    </html>
    '''

@app.post("/update_author/{author_id}")
def update_author(author_id: int, name: str = Form(...), birth_year: int = Form(None), db: Session = Depends(get_db)):
    author = db.query(Author).filter(Author.id == author_id).first()
    if author:
        author.name = name
        author.birth_year = birth_year
        db.commit()
    return RedirectResponse(url="/", status_code=303)

@app.get("/delete_author/{author_id}")
def delete_author(author_id: int, db: Session = Depends(get_db)):
    author = db.query(Author).filter(Author.id == author_id).first()
    if author:
        db.delete(author)
        db.commit()
    return RedirectResponse(url="/", status_code=303)

# ========== CRUD ДЛЯ ЖАНРОВ ==========
@app.post("/add_genre")
def add_genre_post(name: str = Form(...), description: str = Form(None), db: Session = Depends(get_db)):
    genre = Genre(name=name, description=description)
    db.add(genre)
    db.commit()
    return RedirectResponse(url="/", status_code=303)

@app.get("/edit_genre/{genre_id}", response_class=HTMLResponse)
def edit_genre_form(genre_id: int, db: Session = Depends(get_db)):
    genre = db.query(Genre).filter(Genre.id == genre_id).first()
    return f'''
    <!DOCTYPE html>
    <html>
    <head><title>Редактировать жанр</title>
    <style>
        body {{ font-family: Arial; margin: 50px; }}
        input {{ padding: 8px; margin: 5px; width: 300px; }}
        button {{ padding: 8px 15px; background: #4CAF50; color: white; border: none; cursor: pointer; }}
    </style>
    </head>
    <body>
        <h1>✏️ Редактировать жанр</h1>
        <form action="/update_genre/{genre_id}" method="post">
            <div><label>Название:</label><br><input type="text" name="name" value="{html.escape(genre.name)}" required></div>
            <div><label>Описание:</label><br><input type="text" name="description" value="{html.escape(genre.description or '')}"></div>
            <button type="submit">Сохранить</button>
            <a href="/"><button type="button">Отмена</button></a>
        </form>
    </body>
    </html>
    '''

@app.post("/update_genre/{genre_id}")
def update_genre(genre_id: int, name: str = Form(...), description: str = Form(None), db: Session = Depends(get_db)):
    genre = db.query(Genre).filter(Genre.id == genre_id).first()
    if genre:
        genre.name = name
        genre.description = description
        db.commit()
    return RedirectResponse(url="/", status_code=303)

@app.get("/delete_genre/{genre_id}")
def delete_genre(genre_id: int, db: Session = Depends(get_db)):
    genre = db.query(Genre).filter(Genre.id == genre_id).first()
    if genre:
        db.delete(genre)
        db.commit()
    return RedirectResponse(url="/", status_code=303)
