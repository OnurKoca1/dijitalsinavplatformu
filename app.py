from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_mysqldb import MySQL
import hashlib
import secrets
import string
from datetime import datetime
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = os.urandom(24)
app.config['JSON_AS_ASCII'] = False  # Türkçe karakter desteği
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max dosya boyutu
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

# MySQL yapılandırması
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = '123admin'
app.config['MYSQL_DB'] = 'dijital_sinav'
app.config['MYSQL_CURSORCLASS'] = 'DictCursor'
app.config['MYSQL_CHARSET'] = 'utf8mb4'

mysql = MySQL(app)

# MySQL bağlantısı için charset ayarı
@app.before_request
def before_request():
    try:
        cur = mysql.connection.cursor()
        cur.execute("SET NAMES utf8mb4 COLLATE utf8mb4_unicode_ci")
        cur.close()
    except:
        pass  # Bağlantı zaten kurulmuşsa hata vermez

# Şifre hashleme fonksiyonu
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# Dosya uzantısı kontrolü
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Sınav kodu üretme fonksiyonu
def generate_exam_code():
    return ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(6))

# Ana sayfa
@app.route('/')
def index():
    # Eğer kullanıcı giriş yapmışsa kendi dashboard'ına yönlendir
    if 'user_type' in session:
        if session['user_type'] == 'teacher':
            return redirect(url_for('teacher_dashboard'))
        elif session['user_type'] == 'student':
            # Öğrenci için dashboard'a yönlendir
            if 'student_id' in session:
                return redirect(url_for('student_dashboard'))
            else:
                return redirect(url_for('student_login'))
    return render_template('index.html')

# Öğretmen girişi
@app.route('/teacher/login', methods=['GET', 'POST'])
def teacher_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        hashed_password = hash_password(password)
        
        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM teachers WHERE username = %s AND password = %s", (username, hashed_password))
        teacher = cur.fetchone()
        cur.close()
        
        if teacher:
            session['teacher_id'] = teacher['id']
            session['teacher_username'] = teacher['username']
            session['user_type'] = 'teacher'
            return redirect(url_for('teacher_dashboard'))
        else:
            flash('Kullanıcı adı veya şifre hatalı!', 'error')
    
    return render_template('teacher_login.html')

# Öğrenci girişi
@app.route('/student/login', methods=['GET', 'POST'])
def student_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        hashed_password = hash_password(password)
        
        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM students WHERE username = %s AND password = %s", (username, hashed_password))
        student = cur.fetchone()
        cur.close()
        
        if student:
            session['student_id'] = student['id']
            session['student_username'] = student['username']
            session['user_type'] = 'student'
            return redirect(url_for('student_dashboard'))
        else:
            flash('Kullanıcı adı veya şifre hatalı!', 'error')
    
    return render_template('student_login.html')

# Öğretmen paneli
@app.route('/teacher/dashboard')
def teacher_dashboard():
    if 'teacher_id' not in session:
        return redirect(url_for('teacher_login'))
    
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM exams WHERE teacher_id = %s ORDER BY created_at DESC", (session['teacher_id'],))
    exams = cur.fetchall()
    cur.close()
    
    return render_template('teacher_dashboard.html', exams=exams)

# Sınav oluşturma
@app.route('/teacher/exam/create', methods=['GET', 'POST'])
def create_exam():
    if 'teacher_id' not in session:
        return redirect(url_for('teacher_login'))
    
    if request.method == 'POST':
        exam_title = request.form['exam_title']
        exam_code = generate_exam_code()
        teacher_id = session['teacher_id']
        
        # Tarih/saat bilgilerini al
        start_time = request.form['start_time']
        end_time = request.form.get('end_time') or None
        
        # Sınavı oluştur
        cur = mysql.connection.cursor()
        cur.execute("INSERT INTO exams (title, code, teacher_id, start_time, end_time) VALUES (%s, %s, %s, %s, %s)", 
                   (exam_title, exam_code, teacher_id, start_time, end_time))
        exam_id = cur.lastrowid
        
        # Soruları ekle
        questions = request.form.getlist('question_text')
        options_a = request.form.getlist('option_a')
        options_b = request.form.getlist('option_b')
        options_c = request.form.getlist('option_c')
        options_d = request.form.getlist('option_d')
        correct_answers = request.form.getlist('correct_answer')
        
        # Dosya yükleme işlemi
        uploaded_files = request.files.getlist('question_image')
        
        for i in range(len(questions)):
            if questions[i].strip():
                image_path = None
                
                # Dosya yükleme kontrolü
                if i < len(uploaded_files) and uploaded_files[i].filename:
                    file = uploaded_files[i]
                    if file and allowed_file(file.filename):
                        filename = secure_filename(file.filename)
                        # Benzersiz dosya adı oluştur
                        unique_filename = f"{exam_id}_{i}_{secrets.token_hex(8)}_{filename}"
                        filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
                        file.save(filepath)
                        image_path = f"uploads/{unique_filename}"
                
                cur.execute("""
                    INSERT INTO questions (exam_id, question_text, image_path, option_a, option_b, option_c, option_d, correct_answer)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """, (exam_id, questions[i], image_path, options_a[i], options_b[i], options_c[i], options_d[i], correct_answers[i]))
        
        mysql.connection.commit()
        cur.close()
        
        flash(f'Sınav başarıyla oluşturuldu! Sınav Kodu: {exam_code}', 'success')
        return redirect(url_for('teacher_dashboard'))
    
    return render_template('create_exam.html')

# Öğrenci profil sayfası
@app.route('/student/profile')
def student_profile():
    if 'student_id' not in session:
        return redirect(url_for('student_login'))
    
    cur = mysql.connection.cursor()
    
    # Tüm sınavları ve sonuçları getir
    cur.execute("""
        SELECT e.*, r.score, r.completed_at, r.id as result_id
        FROM exams e
        LEFT JOIN results r ON e.id = r.exam_id AND r.student_id = %s
        WHERE e.id IN (SELECT exam_id FROM registrations WHERE student_id = %s)
        ORDER BY r.completed_at DESC, e.created_at DESC
    """, (session['student_id'], session['student_id']))
    all_exams = cur.fetchall()
    
    # İstatistikler
    cur.execute("""
        SELECT 
            COUNT(DISTINCT r.exam_id) as total_completed,
            AVG(r.score) as average_score,
            MAX(r.score) as highest_score,
            MIN(r.score) as lowest_score
        FROM results r
        WHERE r.student_id = %s
    """, (session['student_id'],))
    stats = cur.fetchone()
    
    # Öğrenci bilgileri
    cur.execute("SELECT * FROM students WHERE id = %s", (session['student_id'],))
    student = cur.fetchone()
    
    cur.close()
    
    return render_template('student_profile.html', 
                         exams=all_exams, 
                         stats=stats or {},
                         student=student)

# Öğrenci paneli
@app.route('/student/dashboard')
def student_dashboard():
    if 'student_id' not in session:
        return redirect(url_for('student_login'))
    
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT e.*, r.score, r.completed_at 
        FROM exams e
        LEFT JOIN results r ON e.id = r.exam_id AND r.student_id = %s
        WHERE e.id IN (SELECT exam_id FROM registrations WHERE student_id = %s)
        ORDER BY e.created_at DESC
    """, (session['student_id'], session['student_id']))
    registered_exams = cur.fetchall()
    cur.close()
    
    # Sınav durumlarını kontrol et
    now = datetime.now()
    for exam in registered_exams:
        if exam['start_time']:
            start_time = exam['start_time']
            if isinstance(start_time, str):
                start_time = datetime.strptime(start_time, '%Y-%m-%d %H:%M:%S')
            elif hasattr(start_time, 'replace'):
                start_time = start_time.replace(tzinfo=None)
            
            exam['can_start'] = now >= start_time
            
            if exam['end_time']:
                end_time = exam['end_time']
                if isinstance(end_time, str):
                    end_time = datetime.strptime(end_time, '%Y-%m-%d %H:%M:%S')
                elif hasattr(end_time, 'replace'):
                    end_time = end_time.replace(tzinfo=None)
                exam['can_start'] = exam['can_start'] and now <= end_time
                exam['is_ended'] = now > end_time
            else:
                exam['is_ended'] = False
        else:
            exam['can_start'] = True
            exam['is_ended'] = False
    
    return render_template('student_dashboard.html', exams=registered_exams)

# Sınav kayıt (kod ile)
@app.route('/student/exam/register', methods=['GET', 'POST'])
def register_exam():
    if 'student_id' not in session:
        return redirect(url_for('student_login'))
    
    if request.method == 'POST':
        exam_code = request.form['exam_code'].strip().upper()
        
        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM exams WHERE code = %s", (exam_code,))
        exam = cur.fetchone()
        
        if exam:
            # Daha önce kayıt olmuş mu kontrol et
            cur.execute("SELECT * FROM registrations WHERE student_id = %s AND exam_id = %s", 
                       (session['student_id'], exam['id']))
            existing = cur.fetchone()
            
            if not existing:
                cur.execute("INSERT INTO registrations (student_id, exam_id) VALUES (%s, %s)", 
                           (session['student_id'], exam['id']))
                mysql.connection.commit()
                flash('Sınava başarıyla kayıt oldunuz!', 'success')
            else:
                flash('Bu sınava zaten kayıtlısınız!', 'info')
            cur.close()
            return redirect(url_for('student_dashboard'))
        else:
            cur.close()
            flash('Geçersiz sınav kodu!', 'error')
    
    return render_template('register_exam.html')

# Sınav çözme
@app.route('/student/exam/<int:exam_id>/take')
def take_exam(exam_id):
    if 'student_id' not in session:
        return redirect(url_for('student_login'))
    
    # Kayıt kontrolü
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM registrations WHERE student_id = %s AND exam_id = %s", 
               (session['student_id'], exam_id))
    registration = cur.fetchone()
    
    if not registration:
        cur.close()
        flash('Bu sınava kayıtlı değilsiniz!', 'error')
        return redirect(url_for('student_dashboard'))
    
    # Daha önce çözmüş mü kontrol et
    cur.execute("SELECT * FROM results WHERE student_id = %s AND exam_id = %s", 
               (session['student_id'], exam_id))
    result = cur.fetchone()
    
    if result:
        cur.close()
        flash('Bu sınavı daha önce çözdünüz!', 'info')
        return redirect(url_for('view_result', exam_id=exam_id))
    
    # Sınav bilgilerini ve soruları getir
    cur.execute("SELECT * FROM exams WHERE id = %s", (exam_id,))
    exam = cur.fetchone()
    
    # Sınav başlama saati kontrolü
    now = datetime.now()
    start_time = exam['start_time']
    
    if isinstance(start_time, str):
        start_time = datetime.strptime(start_time, '%Y-%m-%d %H:%M:%S')
    elif hasattr(start_time, 'replace'):
        start_time = start_time.replace(tzinfo=None)
    
    if now < start_time:
        cur.close()
        flash(f'Sınav henüz başlamadı! Başlama saati: {start_time.strftime("%d.%m.%Y %H:%M")}', 'error')
        return redirect(url_for('student_dashboard'))
    
    # Sınav bitiş saati kontrolü (varsa)
    if exam['end_time']:
        end_time = exam['end_time']
        if isinstance(end_time, str):
            end_time = datetime.strptime(end_time, '%Y-%m-%d %H:%M:%S')
        elif hasattr(end_time, 'replace'):
            end_time = end_time.replace(tzinfo=None)
        
        if now > end_time:
            cur.close()
            flash(f'Sınav süresi dolmuş! Bitiş saati: {end_time.strftime("%d.%m.%Y %H:%M")}', 'error')
            return redirect(url_for('student_dashboard'))
    
    cur.execute("SELECT * FROM questions WHERE exam_id = %s ORDER BY id", (exam_id,))
    questions = cur.fetchall()
    cur.close()
    
    return render_template('take_exam.html', exam=exam, questions=questions)

# Sınav cevaplarını kaydet ve değerlendir
@app.route('/student/exam/<int:exam_id>/submit', methods=['POST'])
def submit_exam(exam_id):
    if 'student_id' not in session:
        return redirect(url_for('student_login'))
    
    cur = mysql.connection.cursor()
    
    # Soruları getir
    cur.execute("SELECT * FROM questions WHERE exam_id = %s", (exam_id,))
    questions = cur.fetchall()
    
    total_questions = len(questions)
    correct_answers = 0
    
    # Cevapları kontrol et ve kaydet
    for question in questions:
        question_id = question['id']
        student_answer = request.form.get(f'answer_{question_id}', '')
        correct_answer = question['correct_answer']
        
        # Cevabı kaydet
        cur.execute("""
            INSERT INTO answers (student_id, question_id, answer) 
            VALUES (%s, %s, %s)
        """, (session['student_id'], question_id, student_answer))
        
        # Doğru cevap kontrolü
        if student_answer == correct_answer:
            correct_answers += 1
    
    # Puan hesapla (100 üzerinden)
    score = (correct_answers / total_questions * 100) if total_questions > 0 else 0
    
    # Sonucu kaydet
    cur.execute("""
        INSERT INTO results (student_id, exam_id, score, completed_at) 
        VALUES (%s, %s, %s, %s)
    """, (session['student_id'], exam_id, score, datetime.now()))
    
    mysql.connection.commit()
    cur.close()
    
    return redirect(url_for('view_result', exam_id=exam_id))

# Sonuç görüntüleme
@app.route('/student/exam/<int:exam_id>/result')
def view_result(exam_id):
    if 'student_id' not in session:
        return redirect(url_for('student_login'))
    
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM results WHERE student_id = %s AND exam_id = %s", 
               (session['student_id'], exam_id))
    result = cur.fetchone()
    
    if not result:
        cur.close()
        flash('Sonuç bulunamadı!', 'error')
        return redirect(url_for('student_dashboard'))
    
    cur.execute("SELECT * FROM exams WHERE id = %s", (exam_id,))
    exam = cur.fetchone()
    
    cur.execute("SELECT * FROM questions WHERE exam_id = %s", (exam_id,))
    questions = cur.fetchall()
    
    # Öğrencinin cevaplarını getir
    cur.execute("SELECT * FROM answers WHERE student_id = %s AND question_id IN (SELECT id FROM questions WHERE exam_id = %s)", 
               (session['student_id'], exam_id))
    student_answers = {ans['question_id']: ans['answer'] for ans in cur.fetchall()}
    cur.close()
    
    return render_template('view_result.html', exam=exam, result=result, questions=questions, student_answers=student_answers)

# Sınav detayları (öğretmen)
@app.route('/teacher/exam/<int:exam_id>/results')
def exam_results(exam_id):
    if 'teacher_id' not in session:
        return redirect(url_for('teacher_login'))
    
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM exams WHERE id = %s AND teacher_id = %s", 
               (exam_id, session['teacher_id']))
    exam = cur.fetchone()
    
    if not exam:
        cur.close()
        flash('Sınav bulunamadı!', 'error')
        return redirect(url_for('teacher_dashboard'))
    
    cur.execute("""
        SELECT r.*, s.username, s.name 
        FROM results r
        JOIN students s ON r.student_id = s.id
        WHERE r.exam_id = %s
        ORDER BY r.score DESC, r.completed_at DESC
    """, (exam_id,))
    results = cur.fetchall()
    
    # İstatistikleri hesapla
    stats = {}
    if results:
        scores = [float(r['score']) for r in results]
        stats['total'] = len(results)
        stats['average'] = sum(scores) / len(scores) if scores else 0
        stats['max'] = max(scores) if scores else 0
        stats['min'] = min(scores) if scores else 0
    else:
        stats = {'total': 0, 'average': 0, 'max': 0, 'min': 0}
    
    cur.close()
    
    return render_template('exam_results.html', exam=exam, results=results, stats=stats)

# Sınav silme
@app.route('/teacher/exam/<int:exam_id>/delete', methods=['POST', 'GET'])
def delete_exam(exam_id):
    if 'teacher_id' not in session:
        return redirect(url_for('teacher_login'))
    
    cur = mysql.connection.cursor()
    
    # Sınavın öğretmene ait olduğunu kontrol et
    cur.execute("SELECT * FROM exams WHERE id = %s AND teacher_id = %s", 
               (exam_id, session['teacher_id']))
    exam = cur.fetchone()
    
    if not exam:
        cur.close()
        flash('Sınav bulunamadı veya bu sınavı silme yetkiniz yok!', 'error')
        return redirect(url_for('teacher_dashboard'))
    
    # Sınavı sil (CASCADE sayesinde sorular, kayıtlar, cevaplar ve sonuçlar da silinecek)
    cur.execute("DELETE FROM exams WHERE id = %s", (exam_id,))
    mysql.connection.commit()
    cur.close()
    
    flash('Sınav başarıyla silindi!', 'success')
    return redirect(url_for('teacher_dashboard'))

# Çıkış
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.config['JSON_AS_ASCII'] = False
    app.run(debug=True, threaded=True)

