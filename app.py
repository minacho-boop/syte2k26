from flask import Flask, render_template, request, redirect, url_for, flash, abort
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from collections import defaultdict
import random
from flask import Flask, render_template, request, redirect, url_for, flash, abort, session
from flask_migrate import Migrate
from datetime import datetime

app = Flask(
    __name__,
    template_folder='templatesfull',
    static_folder='staticdesign',
    static_url_path='/static'
)
app.config['SECRET_KEY'] = 'dev-secret-key-change-in-production'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///games.db'  # для PostgreSQL: 'postgresql://...'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)
migrate = Migrate(app, db)

login_manager = LoginManager(app)
login_manager.login_view = 'login'

# ---------- Ассоциативные таблицы (many-to-many) ----------
game_genre = db.Table('game_genre',
    db.Column('game_id', db.Integer, db.ForeignKey('game.id'), primary_key=True),
    db.Column('genre_id', db.Integer, db.ForeignKey('genre.id'), primary_key=True)
)

game_author = db.Table('game_author',
    db.Column('game_id', db.Integer, db.ForeignKey('game.id'), primary_key=True),
    db.Column('author_id', db.Integer, db.ForeignKey('author.id'), primary_key=True)
)

# ---------- Модели ----------
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), default='reader')  # admin, editor, reader

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Game(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    status = db.Column(db.String(20), default='in_development')  # completed / in_development
    download_url = db.Column(db.String(500))
    donate_url = db.Column(db.String(500))
    genres = db.relationship('Genre', secondary=game_genre, backref='games')
    authors = db.relationship('Author', secondary=game_author, backref='games')
    characters = db.relationship('Character', backref='game', cascade='all, delete-orphan')
    questions = db.relationship('Question', backref='game', cascade='all, delete-orphan')
    interesting_facts = db.Column(db.Text, nullable=True) 
    image_file = db.Column(db.String(200), nullable=True)
    is_approved = db.Column(db.Boolean, default=False) 

class Genre(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    is_approved = db.Column(db.Boolean, default=False)

class Author(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    bio = db.Column(db.Text)
    is_approved = db.Column(db.Boolean, default=False)

class Character(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    game_id = db.Column(db.Integer, db.ForeignKey('game.id'), nullable=False)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text)
    image_file = db.Column(db.String(200), nullable=True, default='default.png')
    audio_file = db.Column(db.String(200), nullable=True) 

class Question(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    game_id = db.Column(db.Integer, db.ForeignKey('game.id'), nullable=False)
    text = db.Column(db.String(500), nullable=False)
    image_file = db.Column(db.String(200), nullable=True) 
    options = db.relationship('AnswerOption', backref='question', cascade='all, delete-orphan')

class AnswerOption(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    question_id = db.Column(db.Integer, db.ForeignKey('question.id'), nullable=False)
    text = db.Column(db.String(300), nullable=False)
    character_id = db.Column(db.Integer, db.ForeignKey('character.id'), nullable=False)
    character = db.relationship('Character')

class Comment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    text = db.Column(db.Text, nullable=False)
    game_id = db.Column(db.Integer, db.ForeignKey('game.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', backref='comments')
    game = db.relationship('Game', backref=db.backref('comments', cascade='all, delete-orphan'))

# ---------- Загрузка пользователя для Flask-Login ----------
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ---------- Декоратор для проверки ролей ----------
def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated or current_user.role not in roles:
                abort(403)
            return f(*args, **kwargs)
        return wrapper
    return decorator

def parse_new_questions(raw_text, characters):
    if not raw_text or not raw_text.strip():
        return []

    char_by_name = {c.name.strip().lower(): c for c in characters}
    questions = []
    current_q = None

    for line in raw_text.splitlines():
        line = line.strip()
        if not line:
            continue

        if line.startswith('-'):
            if not current_q:
                continue
            parts = [p.strip() for p in line[1:].strip().split('|')]
            opt_text = parts[0] if parts else ''
            char_name = parts[1] if len(parts) > 1 else ''
            char_obj = char_by_name.get(char_name.lower())

            if opt_text and char_obj:
                current_q.options.append(AnswerOption(text=opt_text, character=char_obj))
        else:
            parts = [p.strip() for p in line.split('|')]
            q_text = parts[0] if parts else ''
            q_image = parts[1] if len(parts) > 1 and parts[1] else None

            if q_text:
                current_q = Question(text=q_text, image_file=q_image)
                questions.append(current_q)

    return questions

# ---------- Создание таблиц и тестовых данных (при первом запуске) ----------
with app.app_context():
    db.create_all()
    # Раскомментируйте, если нужно заполнить демо-данными:
    # from seed import seed_data
    # seed_data()

# ---------- Маршруты ----------
@app.route('/')
def index():
    if current_user.is_authenticated and current_user.role == 'admin':
        # Админ видит все игры (и одобренные, и нет)
        games = Game.query.all()
    else:
        # Читатели и редакторы видят только одобренные игры
        games = Game.query.filter_by(is_approved=True).all()
        
    return render_template('index.html', games=games)

@app.route('/game/<int:game_id>')
def game_detail(game_id):
    game = Game.query.get_or_404(game_id)
    similar = []
    if game.genres:
        genre_ids = [g.id for g in game.genres]
        similar = Game.query.filter(
            Game.id != game.id,
            Game.genres.any(Genre.id.in_(genre_ids))
        ).limit(4).all()

    comments = Comment.query.filter_by(game_id=game.id).order_by(Comment.created_at.desc()).all()
    return render_template('game.html', game=game, similar=similar, comments=comments)

@app.route('/game/<int:game_id>/comment', methods=['POST'])
@login_required
def add_comment(game_id):
    game = Game.query.get_or_404(game_id)
    text = request.form.get('text', '').strip()
    if not text:
        flash('Комментарий не может быть пустым.')
    else:
        comment = Comment(text=text, game_id=game.id, user_id=current_user.id)
        db.session.add(comment)
        db.session.commit()
        flash('Комментарий добавлен.')
    return redirect(url_for('game_detail', game_id=game.id))

@app.route('/comment/<int:comment_id>/delete', methods=['POST'])
@login_required
def delete_comment(comment_id):
    comment = Comment.query.get_or_404(comment_id)
    if current_user.id == comment.user_id or current_user.role == 'admin':
        game_id = comment.game_id
        db.session.delete(comment)
        db.session.commit()
        flash('Комментарий удалён.')
        return redirect(url_for('game_detail', game_id=game_id))
    abort(403)

@app.route('/admin/add_game', methods=['GET', 'POST'])
@login_required
@role_required('admin', 'editor')
def add_game():
    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        status = request.form['status']
        download_url = request.form.get('download_url', '')
        donate_url = request.form.get('donate_url', '')
        image_file = request.form.get('image_file', '')
        interesting_facts = request.form.get('interesting_facts', '')
        
        
        # Если добавляет админ — игра публикуется сразу. Если редактор — уходит на модерацию.
        is_approved = True if current_user.role == 'admin' else False
        
        new_game = Game(title=title, description=description, status=status, 
                        download_url=download_url, donate_url=donate_url, image_file=image_file, interesting_facts=interesting_facts, is_approved=is_approved)
        
        # 1. Сначала обрабатываем галочки (существующие жанры/авторы)
        selected_genres = request.form.getlist('genres')
        for genre_id in selected_genres:
            genre = Genre.query.get(int(genre_id))
            if genre:
                new_game.genres.append(genre)
                
        selected_authors = request.form.getlist('authors')
        for author_id in selected_authors:
            author = Author.query.get(int(author_id))
            if author:
                new_game.authors.append(author)

        # 2. Теперь обрабатываем НОВЫЕ жанры из текстового поля
        new_genres_str = request.form.get('new_genres', '')
        if new_genres_str:
            # Разбиваем строку по запятым и убираем лишние пробелы
            genre_names = [g.strip() for g in new_genres_str.split(',') if g.strip()]
            for g_name in genre_names:
                # Проверяем, есть ли уже такой жанр в базе
                existing_genre = Genre.query.filter_by(name=g_name).first()
                if existing_genre:
                    # Если есть — просто привязываем к игре
                    new_game.genres.append(existing_genre)
                else:
                    # Если нет — создаем новый (сразу одобренный, т.к. это делает админ)
                    new_genre = Genre(name=g_name, is_approved=True)
                    db.session.add(new_genre)
                    new_game.genres.append(new_genre)

        # 3. Теперь обрабатываем НОВЫХ авторов
        new_authors_str = request.form.get('new_authors', '')
        if new_authors_str:
            author_names = [a.strip() for a in new_authors_str.split(',') if a.strip()]
            for a_name in author_names:
                existing_author = Author.query.filter_by(name=a_name).first()
                if existing_author:
                    new_game.authors.append(existing_author)
                else:
                    new_author = Author(name=a_name, is_approved=True)
                    db.session.add(new_author)
                    new_game.authors.append(new_author)

                    # 4. Обрабатываем персонажей
        new_chars_str = request.form.get('new_characters', '')
        if new_chars_str:
            for line in new_chars_str.splitlines():
                line = line.strip()
                if not line:
                    continue
                parts = [p.strip() for p in line.split('|')]
                name = parts[0]
                if not name:
                    continue
                description = parts[1] if len(parts) > 1 else ''
                image_file = parts[2] if len(parts) > 2 and parts[2] else 'default.png'
                audio_file = parts[3] if len(parts) > 3 else ''
                new_game.characters.append(Character(
                    name=name,
                    description=description,
                    image_file=image_file,
                    audio_file=audio_file
                ))

                # 5. Обрабатываем вопросы теста
        new_questions_str = request.form.get('new_questions', '')
        if new_questions_str:
            for q in parse_new_questions(new_questions_str, new_game.characters):
                new_game.questions.append(q)

        db.session.add(new_game)
        db.session.commit()
        
        flash('Игра успешно добавлена!')
        return redirect(url_for('index'))
        
    # Если мы просто открываем страницу (GET), передаем в HTML списки жанров и авторов
    all_genres = Genre.query.all()
    all_authors = Author.query.all()
    return render_template('add_game.html', all_genres=all_genres, all_authors=all_authors)

@app.route('/admin/edit_game/<int:game_id>', methods=['GET', 'POST'])
@login_required
@role_required('admin', 'editor')
def edit_game(game_id):
    game = Game.query.get_or_404(game_id)
    
    if request.method == 'POST':
        # Обновляем текстовые поля
        game.title = request.form['title']
        game.description = request.form['description']
        game.status = request.form['status']
        game.download_url = request.form.get('download_url', '')
        game.donate_url = request.form.get('donate_url', '')
        game.image_file = request.form.get('image_file', '')
        game.interesting_facts = request.form.get('interesting_facts', '')

        # Модерация: если правит редактор, игра снова скрывается до проверки
        if current_user.role == 'editor':
            game.is_approved = False
            flash('Изменения отправлены на модерацию.')
        else:
            flash('Изменения сохранены.')
            
        # Очищаем старые связи и добавляем новые
        game.genres.clear()
        for genre_id in request.form.getlist('genres'):
            genre = Genre.query.get(int(genre_id))
            if genre:
                game.genres.append(genre)
            
        game.authors.clear()
        for author_id in request.form.getlist('authors'):
            author = Author.query.get(int(author_id))
            if author:
                game.authors.append(author)

        # ---------- ВСТАВКА: ОБРАБОТКА ПЕРСОНАЖЕЙ ----------
        # 1. Удаление отмеченных персонажей
        deleted_char_ids = set()
        for cid in request.form.getlist('delete_char'):
            deleted_char_ids.add(int(cid))
            char = Character.query.get(int(cid))
            if char and char.game_id == game.id:
                # Сначала удаляем варианты, ссылающиеся на этого персонажа
                for opt in AnswerOption.query.filter_by(character_id=char.id).all():
                    db.session.delete(opt)
                db.session.delete(char)

        # 2. Обновление существующих персонажей
        char_ids = request.form.getlist('char_id')
        char_names = request.form.getlist('char_name')
        char_descriptions = request.form.getlist('char_description')
        char_images = request.form.getlist('char_image')
        char_audios = request.form.getlist('char_audio')

        for i in range(len(char_ids)):
            cid = int(char_ids[i])
            if cid in deleted_char_ids:
                continue

            char = Character.query.get(cid)
            if not char or char.game_id != game.id:
                continue

            char.name = char_names[i].strip() if i < len(char_names) else char.name
            char.description = char_descriptions[i].strip() if i < len(char_descriptions) else ''
            image_val = char_images[i].strip() if i < len(char_images) else ''
            char.image_file = image_val if image_val else 'default.png'
            char.audio_file = char_audios[i].strip() if i < len(char_audios) else ''

        # 3. Добавление новых персонажей через текстовое поле
        new_chars_str = request.form.get('new_characters', '')
        if new_chars_str:
            for line in new_chars_str.splitlines():
                line = line.strip()
                if not line:
                    continue
                parts = [p.strip() for p in line.split('|')]
                name = parts[0]
                if not name:
                    continue

                description = parts[1] if len(parts) > 1 else ''
                image_file = parts[2] if len(parts) > 2 and parts[2] else 'default.png'
                audio_file = parts[3] if len(parts) > 3 else ''

                game.characters.append(Character(
                    name=name,
                    description=description,
                    image_file=image_file,
                    audio_file=audio_file
                ))

                # Удаление отмеченных вопросов и вариантов
        deleted_q_ids = set(int(x) for x in request.form.getlist('delete_question'))
        for qid in deleted_q_ids:
            q = Question.query.get(qid)
            if q and q.game_id == game.id:
                db.session.delete(q)

        deleted_opt_ids = set(int(x) for x in request.form.getlist('delete_option'))
        for oid in deleted_opt_ids:
            opt = AnswerOption.query.get(oid)
            if opt:
                db.session.delete(opt)

        # Обновление существующих вопросов
        q_ids = request.form.getlist('question_id')
        q_texts = request.form.getlist('question_text')
        q_images = request.form.getlist('question_image')

        for i in range(len(q_ids)):
            qid = int(q_ids[i])
            if qid in deleted_q_ids:
                continue
            q = Question.query.get(qid)
            if not q or q.game_id != game.id:
                continue
            q.text = q_texts[i].strip() if i < len(q_texts) else q.text
            q.image_file = q_images[i].strip() if i < len(q_images) else ''

        # Обновление существующих вариантов
        opt_ids = request.form.getlist('option_id')
        opt_texts = request.form.getlist('option_text')
        opt_chars = request.form.getlist('option_character_id')

        for i in range(len(opt_ids)):
            oid = int(opt_ids[i])
            if oid in deleted_opt_ids:
                continue
            opt = AnswerOption.query.get(oid)
            if not opt:
                continue

            opt.text = opt_texts[i].strip() if i < len(opt_texts) else opt.text

            if i < len(opt_chars) and opt_chars[i]:
                cid = int(opt_chars[i])
                char = Character.query.get(cid)
                if char and char.game_id == game.id and cid not in deleted_char_ids:
                    opt.character_id = cid

        # Добавление новых вопросов (используем уже обновлённый список персонажей игры)
        new_questions_str = request.form.get('new_questions', '')
        if new_questions_str:
            # db.session.flush() нужен, чтобы новые персонажи из этой же формы уже были в game.characters
            db.session.flush()
            for q in parse_new_questions(new_questions_str, game.characters):
                game.questions.append(q)
        # ---------- КОНЕЦ ВСТАВКИ ----------
            
        db.session.commit()
        return redirect(url_for('game_detail', game_id=game.id))
        
    # Передаем игру, а также списки для галочек
    all_genres = Genre.query.all()
    all_authors = Author.query.all()
    return render_template('edit_game.html', game=game, all_genres=all_genres, all_authors=all_authors)

@app.route('/admin/add_genre', methods=['GET', 'POST'])
@login_required
@role_required('admin', 'editor')
def add_genre():
    if request.method == 'POST':
        name = request.form['name']
        # Если добавляет админ — сразу одобрено, если редактор — нет
        is_approved = True if current_user.role == 'admin' else False
        
        new_genre = Genre(name=name, is_approved=is_approved)
        db.session.add(new_genre)
        db.session.commit()
        flash('Жанр добавлен!')
        return redirect(url_for('index'))
    return render_template('add_genre.html')

@app.route('/admin/add_author', methods=['GET', 'POST'])
@login_required
@role_required('admin', 'editor')
def add_author():
    if request.method == 'POST':
        name = request.form['name']
        bio = request.form.get('bio', '')
        is_approved = True if current_user.role == 'admin' else False
        
        new_author = Author(name=name, bio=bio, is_approved=is_approved)
        db.session.add(new_author)
        db.session.commit()
        flash('Автор добавлен!')
        return redirect(url_for('index'))
    return render_template('add_author.html')

@app.route('/game/<int:game_id>/quiz/<int:step>', methods=['GET', 'POST'])
def quiz(game_id, step):
    game = Game.query.get_or_404(game_id)
    questions = game.questions
    total_questions = len(questions)
    
    if total_questions == 0:
        flash('У этой игры пока нет теста.')
        return redirect(url_for('game_detail', game_id=game.id))

    # Если это первый шаг, очищаем старые результаты в сессии
    if step == 1:
        session['quiz_scores'] = {}

    # Если пользователь нажал "Ответить"
    if request.method == 'POST':
        option_id = request.form.get('option_id')
        if not option_id:
            flash('Пожалуйста, выберите вариант ответа.')
            return redirect(url_for('quiz', game_id=game.id, step=step))
        
        # Сохраняем голос за персонажа
        option = AnswerOption.query.get(int(option_id))
        if option:
            scores = session.get('quiz_scores', {})
            char_id_str = str(option.character_id) # JSON требует строковые ключи
            scores[char_id_str] = scores.get(char_id_str, 0) + 1
            session['quiz_scores'] = scores

        # Если это был последний вопрос — считаем результат
        if step >= total_questions:
            scores = session.get('quiz_scores', {})
            # Преобразуем ключи обратно в числа для поиска в БД
            scores_int = {int(k): v for k, v in scores.items()}
            
            max_score = max(scores_int.values())
            winners = [cid for cid, score in scores_int.items() if score == max_score]
            
            import random
            winner_id = random.choice(winners)
            winner = Character.query.get(winner_id)
            
            # Очищаем сессию после завершения
            session.pop('quiz_scores', None)
            
            return render_template('quiz_result.html', game=game, character=winner)
        
        # Если вопросы еще есть — переходим к следующему
        return redirect(url_for('quiz', game_id=game.id, step=step + 1))

    # Если это GET-запрос — показываем текущий вопрос (индексация с 0)
    current_question = questions[step - 1]
    return render_template('quiz.html', game=game, question=current_question, step=step, total=total_questions)

# ---------- Аутентификация ----------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        role = request.form.get('role', 'reader')  # в реальном проекте роль назначает админ
        if User.query.filter((User.username == username) | (User.email == email)).first():
            flash('Пользователь с таким именем или email уже существует.')
            return redirect(url_for('register'))
        user = User(username=username, email=email, role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        flash('Регистрация успешна. Войдите.')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form['username']).first()
        if user and user.check_password(request.form['password']):
            login_user(user)
            return redirect(url_for('index'))
        flash('Неверные учётные данные.')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

# ---------- Админ-панель (пример защиты по ролям) ----------
@app.route('/admin/users')
@login_required
@role_required('admin')
def admin_users():
    users = User.query.all()
    return render_template('admin_users.html', users=users)

@app.route('/admin/dashboard')
@login_required
@role_required('admin')
def admin_dashboard():
    pending_games = Game.query.filter_by(is_approved=False).all()
    pending_genres = Genre.query.filter_by(is_approved=False).all() # Новое
    pending_authors = Author.query.filter_by(is_approved=False).all() # Новое
    return render_template('admin_dashboard.html', 
                           pending_games=pending_games, 
                           pending_genres=pending_genres,
                           pending_authors=pending_authors)

@app.route('/admin/approve_game/<int:game_id>')
@login_required
@role_required('admin')
def approve_game(game_id):
    game = Game.query.get_or_404(game_id)
    game.is_approved = True
    db.session.commit()
    flash(f'Игра "{game.title}" одобрена и опубликована!')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/approve_genre/<int:genre_id>')
@login_required
@role_required('admin')
def approve_genre(genre_id):
    genre = Genre.query.get_or_404(genre_id)
    genre.is_approved = True
    db.session.commit()
    flash(f'Жанр "{genre.name}" одобрен!')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/approve_author/<int:author_id>')
@login_required
@role_required('admin')
def approve_author(author_id):
    author = Author.query.get_or_404(author_id)
    author.is_approved = True
    db.session.commit()
    flash(f'Автор "{author.name}" одобрен!')
    return redirect(url_for('admin_dashboard'))
    
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
