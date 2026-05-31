import sqlite3
import os
from datetime import datetime, timedelta

DB_PATH = 'go_academy.db'

VALID_RESULTS = ['黑胜', '白胜', '无效']
VALID_GAME_TYPES = ['正式', '练习', '让子']
RANK_ORDER = [
    '30K', '29K', '28K', '27K', '26K', '25K', '24K', '23K', '22K', '21K',
    '20K', '19K', '18K', '17K', '16K', '15K', '14K', '13K', '12K', '11K',
    '10K', '9K', '8K', '7K', '6K', '5K', '4K', '3K', '2K', '1K',
    '1D', '2D', '3D', '4D', '5D', '6D', '7D', '8D', '9D'
]

class ValidationError(Exception):
    pass

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nickname TEXT NOT NULL,
            age INTEGER NOT NULL,
            current_rank TEXT NOT NULL,
            parent_phone TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS games (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            black_id INTEGER NOT NULL,
            white_id INTEGER NOT NULL,
            game_date TEXT NOT NULL,
            result TEXT NOT NULL,
            moves INTEGER NOT NULL,
            game_type TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (black_id) REFERENCES students(id),
            FOREIGN KEY (white_id) REFERENCES students(id)
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS exams (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            exam_date TEXT NOT NULL,
            promoted_to TEXT NOT NULL,
            judge TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES students(id)
        )
    ''')
    
    conn.commit()
    conn.close()

def add_student(nickname, age, current_rank, parent_phone):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO students (nickname, age, current_rank, parent_phone)
        VALUES (?, ?, ?, ?)
    ''', (nickname, age, current_rank, parent_phone))
    conn.commit()
    student_id = cursor.lastrowid
    conn.close()
    return student_id

def get_all_students():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM students ORDER BY id DESC')
    students = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return students

def update_student(student_id, nickname, age, current_rank, parent_phone):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE students SET nickname=?, age=?, current_rank=?, parent_phone=?
        WHERE id=?
    ''', (nickname, age, current_rank, parent_phone, student_id))
    conn.commit()
    conn.close()

def delete_student(student_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM students WHERE id=?', (student_id,))
    conn.commit()
    conn.close()

def add_game(black_id, white_id, game_date, result, moves, game_type):
    if black_id == white_id:
        raise ValidationError('黑方和白方不能是同一人')
    if result not in VALID_RESULTS:
        raise ValidationError(f'对局结果无效，必须是: {", ".join(VALID_RESULTS)}')
    if game_type not in VALID_GAME_TYPES:
        raise ValidationError(f'对局类型无效，必须是: {", ".join(VALID_GAME_TYPES)}')
    
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO games (black_id, white_id, game_date, result, moves, game_type)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (black_id, white_id, game_date, result, moves, game_type))
    conn.commit()
    game_id = cursor.lastrowid
    conn.close()
    return game_id

def get_all_games():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT g.*, s1.nickname as black_name, s2.nickname as white_name
        FROM games g
        JOIN students s1 ON g.black_id = s1.id
        JOIN students s2 ON g.white_id = s2.id
        ORDER BY g.game_date DESC, g.id DESC
    ''')
    games = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return games

def delete_game(game_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM games WHERE id=?', (game_id,))
    conn.commit()
    conn.close()

def add_exam(student_id, exam_date, promoted_to, judge):
    if promoted_to not in RANK_ORDER:
        raise ValidationError(f'级位无效，必须是: {", ".join(RANK_ORDER)}')
    
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT current_rank FROM students WHERE id=?', (student_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        raise ValidationError('学员不存在')
    
    current_rank = row['current_rank']
    if current_rank not in RANK_ORDER:
        conn.close()
        raise ValidationError('学员当前级位无效')
    
    current_idx = RANK_ORDER.index(current_rank)
    promoted_idx = RANK_ORDER.index(promoted_to)
    if promoted_idx <= current_idx:
        conn.close()
        raise ValidationError(f'晋升级位必须高于当前级位。当前级位: {current_rank}')
    
    cursor.execute('''
        INSERT INTO exams (student_id, exam_date, promoted_to, judge)
        VALUES (?, ?, ?, ?)
    ''', (student_id, exam_date, promoted_to, judge))
    conn.commit()
    
    cursor.execute('UPDATE students SET current_rank=? WHERE id=?', (promoted_to, student_id))
    conn.commit()
    
    exam_id = cursor.lastrowid
    conn.close()
    return exam_id

def get_all_exams():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT e.*, s.nickname as student_name
        FROM exams e
        JOIN students s ON e.student_id = s.id
        ORDER BY e.exam_date DESC, e.id DESC
    ''')
    exams = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return exams

def delete_exam(exam_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM exams WHERE id=?', (exam_id,))
    conn.commit()
    conn.close()

def get_top5_games_this_month():
    conn = get_connection()
    cursor = conn.cursor()
    
    now = datetime.now()
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0).strftime('%Y-%m-%d')
    
    cursor.execute('''
        SELECT s.id, s.nickname, COUNT(*) as game_count
        FROM students s
        JOIN games g ON s.id = g.black_id OR s.id = g.white_id
        WHERE g.game_date >= ?
        GROUP BY s.id, s.nickname
        ORDER BY game_count DESC
        LIMIT 5
    ''', (month_start,))
    
    top5 = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return top5

def get_winning_streak(student_id):
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT black_id, white_id, result, game_date
        FROM games
        WHERE black_id = ? OR white_id = ?
        ORDER BY game_date DESC, id DESC
    ''', (student_id, student_id))
    
    games = cursor.fetchall()
    streak = 0
    
    for game in games:
        black_id, white_id, result, game_date = game
        if result == '黑胜' and black_id == student_id:
            streak += 1
        elif result == '白胜' and white_id == student_id:
            streak += 1
        elif result != '无效':
            break
    
    conn.close()
    return {'student_id': student_id, 'streak': streak}
