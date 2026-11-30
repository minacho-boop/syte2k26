from app import app, db, Character

def update_audio():
    with app.app_context():
        # Находим персонажей по имени и добавляем им звуки
        characters = Character.query.all()
        for char in characters:
            if char.name == 'Феникс Райт':
                char.audio_file = 'phoenix_voice.mp3'
            elif char.name == 'Майа Фей':
                char.audio_file = 'maya_voice.mp3'
            elif char.name == 'Майлз Эджворт':
                char.audio_file = 'edgeworth_voice.mp3'
        
        db.session.commit()
        print("Звуки успешно добавлены в базу данных!")

if __name__ == '__main__':
    update_audio()
