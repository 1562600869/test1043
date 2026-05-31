import json
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import db

class GoAcademyHandler(BaseHTTPRequestHandler):
    def _set_headers(self, status=200, content_type='application/json'):
        self.send_response(status)
        self.send_header('Content-type', content_type)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def do_OPTIONS(self):
        self._set_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == '/':
            self._set_headers(content_type='text/html')
            with open('index.html', 'r', encoding='utf-8') as f:
                self.wfile.write(f.read().encode('utf-8'))
            return

        if path == '/api/students':
            students = db.get_all_students()
            self._set_headers()
            self.wfile.write(json.dumps(students, ensure_ascii=False).encode())
            return

        if path == '/api/games':
            games = db.get_all_games()
            self._set_headers()
            self.wfile.write(json.dumps(games, ensure_ascii=False).encode())
            return

        if path == '/api/exams':
            exams = db.get_all_exams()
            self._set_headers()
            self.wfile.write(json.dumps(exams, ensure_ascii=False).encode())
            return

        if path == '/api/top5':
            top5 = db.get_top5_games_this_month()
            self._set_headers()
            self.wfile.write(json.dumps(top5, ensure_ascii=False).encode())
            return

        if path.startswith('/api/streak/'):
            student_id = int(path.split('/')[-1])
            streak = db.get_winning_streak(student_id)
            self._set_headers()
            self.wfile.write(json.dumps(streak, ensure_ascii=False).encode())
            return

        self._set_headers(404)
        self.wfile.write(json.dumps({'error': 'Not found'}).encode())

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)
        data = json.loads(post_data.decode('utf-8'))

        if path == '/api/students':
            db.add_student(
                data['nickname'],
                data['age'],
                data['current_rank'],
                data['parent_phone']
            )
            self._set_headers(201)
            self.wfile.write(json.dumps({'success': True}).encode())
            return

        if path == '/api/games':
            try:
                db.add_game(
                    data['black_id'],
                    data['white_id'],
                    data['game_date'],
                    data['result'],
                    data['moves'],
                    data['game_type']
                )
                self._set_headers(201)
                self.wfile.write(json.dumps({'success': True}).encode())
            except db.ValidationError as e:
                self._set_headers(400)
                self.wfile.write(json.dumps({'success': False, 'error': str(e)}, ensure_ascii=False).encode())
            return

        if path == '/api/exams':
            try:
                db.add_exam(
                    data['student_id'],
                    data['exam_date'],
                    data['promoted_to'],
                    data['judge']
                )
                self._set_headers(201)
                self.wfile.write(json.dumps({'success': True}).encode())
            except db.ValidationError as e:
                self._set_headers(400)
                self.wfile.write(json.dumps({'success': False, 'error': str(e)}, ensure_ascii=False).encode())
            return

        self._set_headers(404)
        self.wfile.write(json.dumps({'error': 'Not found'}).encode())

    def do_PUT(self):
        parsed = urlparse(self.path)
        path = parsed.path
        content_length = int(self.headers['Content-Length'])
        put_data = self.rfile.read(content_length)
        data = json.loads(put_data.decode('utf-8'))

        if path.startswith('/api/students/'):
            student_id = int(path.split('/')[-1])
            db.update_student(
                student_id,
                data['nickname'],
                data['age'],
                data['current_rank'],
                data['parent_phone']
            )
            self._set_headers()
            self.wfile.write(json.dumps({'success': True}).encode())
            return

        self._set_headers(404)
        self.wfile.write(json.dumps({'error': 'Not found'}).encode())

    def do_DELETE(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path.startswith('/api/students/'):
            student_id = int(path.split('/')[-1])
            db.delete_student(student_id)
            self._set_headers()
            self.wfile.write(json.dumps({'success': True}).encode())
            return

        if path.startswith('/api/games/'):
            game_id = int(path.split('/')[-1])
            db.delete_game(game_id)
            self._set_headers()
            self.wfile.write(json.dumps({'success': True}).encode())
            return

        if path.startswith('/api/exams/'):
            exam_id = int(path.split('/')[-1])
            db.delete_exam(exam_id)
            self._set_headers()
            self.wfile.write(json.dumps({'success': True}).encode())
            return

        self._set_headers(404)
        self.wfile.write(json.dumps({'error': 'Not found'}).encode())

    def log_message(self, format, *args):
        pass

if __name__ == '__main__':
    db.init_db()
    server = HTTPServer(('localhost', 5926), GoAcademyHandler)
    print('少儿围棋管理系统启动')
    print('访问地址: http://localhost:5926')
    server.serve_forever()
