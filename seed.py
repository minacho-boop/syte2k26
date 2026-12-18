from app import app, db, Game, Genre, Author, Character, Question, AnswerOption, User

def seed_data():
    with app.app_context():
        # Очищаем старые данные (если есть)
        db.drop_all()
        db.create_all()

        # Создаем пользователей (Админ, Редактор, Читатель)
        admin = User(username='admin', email='admin@example.com', role='admin')
        admin.set_password('admin123')
        
        editor = User(username='editor', email='editor@example.com', role='editor')
        editor.set_password('editor123')

        db.session.add_all([admin, editor])
        db.session.commit()

        # Создаем жанры
        rpg = Genre(name='RPG', is_approved=True)
        adventure = Genre(name='Приключения', is_approved=True)
        action = Genre(name='Экшн', is_approved=True)
        strategy = Genre(name='Стратегия', is_approved=True)
        simulator = Genre(name='Симулятор', is_approved=True)
        horror = Genre(name='Хоррор', is_approved=True)
        sandbox = Genre(name='Песочница', is_approved=True)
        puzzle = Genre(name='Головоломка', is_approved=True)
        stealth = Genre(name='Стелс', is_approved=True)
        quest = Genre(name='Квест', is_approved=True)
        
        db.session.add_all([rpg, adventure, action, strategy, simulator, horror, sandbox, puzzle, stealth, quest])

        # Создаем авторов
        author1 = Author(name='Capcom', is_approved=True)
        author2 = Author(name='Сю Такуми', is_approved=True)
        db.session.add_all([author1, author2])
        db.session.commit()

        # Создаем игру
        game1 = Game(
            title='Ace Attorney',
            description='Серия компьютерных игр в жанре квеста, созданная Сю Такуми и изданная Capcom, в которой игроки примеряют на себя роль адвоката в вымышленном судебном сеттинге, основанном на японской системе расследований уголовных дел, чтобы добиться для своих клиентов вердикта «невиновен», при этом проводя расследования, изучая доказательства и устраивая перекрёстный допрос свидетелям.',
            status='completed',
            download_url='https://store.steampowered.com/curator/44969618-Ace-Attorney-Franchise/',
            donate_url='',
            interesting_facts='')
            
        # Привязываем жанры и авторов
        game1.genres.extend([rpg, quest])
        game1.authors.extend([author1])
        db.session.add(game1)
        db.session.commit()

        # Создаем персонажей для игры
        char1 = Character(game_id=game1.id, name='Феникс Райт', description='Адвокат-ветеран, руководящий юридическим бюро «Агентство Райта по любым делам». В основном специализируется на уголовном судопроизводстве, и известен благодаря своему таланту «обзора дела под другим углом», что помогает ему выиграть те дела, которые многим казались заведомо проигрышными.', image_file = 'phoenix.gif', audio_file='phoenix_voice.mp3')
        char2 = Character(game_id=game1.id, name='Майа Фей', description='Майя энергичная, задорная, возбудимая и общительная девушка. Она излучает детскую индивидуальность, будучи одновременно импульсивно любопытной и легко сбиваемой с толку. Она часто действует не задумываясь, пытается без коснуться до любых предметов, что часто не имеет смысла. Мастер техники призыва духов деревни Курайн и, впоследствии, глава клана Фей. Близкий друг адвоката Феникса Райта, а также его главный помощник в течение большей части карьеры.', image_file = 'maya.gif', audio_file='maya_voice.mp3')
        char3 = Character(game_id=game1.id, name='Майлз Эджворт', description='Эджворт обычно спокоен и уравновешен, но считается снобом из-за своей холодной, безжалостной и в целом отчуждённой натуры. У него определённая нехватка социальных навыков и такта, что делает его очень неуверенным и неловким в окружении. Генеральный прокурор. В течение первых четырёх лет карьеры он добился идеального рекорда в судебных процессах, будучи готовыми сделать практически всё для получения обвинительного приговора. ', image_file = 'edgeworth.gif', audio_file='edgeworth_voice.mp3')
        db.session.add_all([char1, char2, char3])
        db.session.commit()

        # Создаем тест
        q1 = Question(game_id=game1.id, text='Как вы обычно решаете проблемы?', image_file='question1.gif')
        db.session.add(q1)
        db.session.commit()

        # Варианты ответов (привязка к персонажам)
        opt1 = AnswerOption(question_id=q1.id, text='Мыслю логически, пытаюсь найти практическое решение проблемы.', character_id=char3.id)
        opt2 = AnswerOption(question_id=q1.id, text='Ищу обходные пути, часто нахожу решение самым неожиданным  и нестандартным способом.', character_id=char1.id)
        opt3 = AnswerOption(question_id=q1.id, text='Надеюсь, что всё решится само собой.', character_id=char2.id)
        db.session.add_all([opt1, opt2, opt3])
        db.session.commit()

        q2 = Question(game_id=game1.id, text='Как вы проводите свободное время?', image_file='question2.gif')
        db.session.add(q2)
        db.session.commit()

        opt4 = AnswerOption(question_id=q2.id, text='Читаю книги, играю в шахматы и пью чай.', character_id=char3.id)
        opt5 = AnswerOption(question_id=q2.id, text='Провожу время с друзьями', character_id=char1.id)
        opt6 = AnswerOption(question_id=q2.id, text='Наслаждаюсь вкусной едой', character_id=char2.id)
        db.session.add_all([opt4, opt5, opt6])
        db.session.commit()

        q3 = Question(game_id=game1.id, text='Выберите понравившуюся цитату.', image_file='question3.gif')
        db.session.add(q3)
        db.session.commit()

        opt7 = AnswerOption(question_id=q3.id, text='Да, можно пользоваться любыми грязными методами, можно идти на любые меры, но... Правда неизбежно восторжествует. В своей борьбе мы должны пользоваться только тем, что имеем в своём распоряжении.', character_id=char3.id)
        opt8 = AnswerOption(question_id=q3.id, text='Доверять людям и полагаться на них — это единственный способ добиться истины.', character_id=char1.id)
        opt9 = AnswerOption(question_id=q3.id, text='Тебе нужно перестать судить обо всем, основываясь на узколобых культурных предположениях!', character_id=char2.id)
        opt10 = AnswerOption(question_id=q3.id, text='Я надеялся придумать вопрос, пока протестовал, Ваша честь... Не вышло', character_id=char1.id)
        db.session.add_all([opt7, opt8, opt9, opt10])
        db.session.commit()

        print("База данных успешно заполнена!")

if __name__ == '__main__':
    seed_data()
