# Dijital Sınav Platformu

Flask tabanlı dijital sınav platformu. Öğretmenler sınav oluşturabilir, öğrenciler sınav kodları ile sınavlara katılabilir ve sonuçlar otomatik olarak değerlendirilir.

## Özellikler

- **Öğretmen Özellikleri:**
  - Sisteme giriş yapma
  - Sınav oluşturma (çoktan seçmeli sorular)
  - Oluşturulan sınavları görüntüleme
  - Sınav sonuçlarını görüntüleme

- **Öğrenci Özellikleri:**
  - Sisteme giriş yapma
  - Sınav kodunu girerek sınava kayıt olma
  - Sınav çözme
  - Sonuçları görüntüleme

- **Sistem Özellikleri:**
  - Otomatik sınav kodu üretimi
  - Otomatik değerlendirme ve puan hesaplama
  - Güvenli şifre saklama (SHA-256 hash)

## Kurulum

### 1. Gereksinimler

- Python 3.7+
- MySQL 5.7+ veya MariaDB
- pip

### 2. Veritabanı Kurulumu

```bash
# MySQL'e bağlanın
mysql -u root -p

# SQL dosyasını çalıştırın
source database.sql
```

Veya MySQL Workbench veya phpMyAdmin üzerinden `database.sql` dosyasını çalıştırabilirsiniz.

### 3. Python Paketlerini Yükleyin

```bash
pip install -r requirements.txt
```

**Not:** Windows'ta `mysqlclient` kurulumu için gerekirse:
- [MySQL Connector/C](https://dev.mysql.com/downloads/connector/c/) yükleyin
- veya alternatif olarak `pip install pymysql` kullanıp `app.py`'de `pymysql` kullanabilirsiniz

### 4. Veritabanı Bağlantı Ayarları

`app.py` dosyasındaki MySQL yapılandırmasını kendi ayarlarınıza göre düzenleyin:

```python
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = ''  # Şifrenizi buraya yazın
app.config['MYSQL_DB'] = 'dijital_sinav'
```

### 5. Uygulamayı Çalıştırın

```bash
python app.py
```

Uygulama `http://localhost:5000` adresinde çalışacaktır.

## Test Hesapları

### Öğretmen
- **Kullanıcı Adı:** teacher1
- **Şifre:** teacher123

### Öğrenci
- **Kullanıcı Adı:** student1
- **Şifre:** student123

**Not:** Şifreler SHA-256 ile hashlenmiştir. Yeni kullanıcı oluşturmak için veritabanına manuel olarak ekleme yapabilirsiniz veya kayıt sayfası ekleyebilirsiniz.

## Kullanım

1. Ana sayfadan öğretmen veya öğrenci girişi seçin
2. **Öğretmen için:**
   - Giriş yapın
   - "Yeni Sınav Oluştur" butonuna tıklayın
   - Sınav başlığı ve soruları ekleyin
   - Sınav kodu otomatik oluşturulacaktır
   - Öğrencilere bu kodu verin
3. **Öğrenci için:**
   - Giriş yapın
   - "Sınava Kayıt Ol" butonuna tıklayın
   - Sınav kodunu girin
   - Sınavı çözün
   - Sonuçları görüntüleyin

## Proje Yapısı

```
testkaliteARArapor/
├── app.py                 # Ana Flask uygulaması
├── database.sql          # Veritabanı şeması
├── requirements.txt      # Python bağımlılıkları
├── README.md            # Bu dosya
└── templates/           # HTML şablonları
    ├── index.html
    ├── teacher_login.html
    ├── student_login.html
    ├── teacher_dashboard.html
    ├── create_exam.html
    ├── student_dashboard.html
    ├── register_exam.html
    ├── take_exam.html
    ├── view_result.html
    └── exam_results.html
└── static/              # CSS ve statik dosyalar
    └── style.css
```

## Teknolojiler

- **Backend:** Python Flask
- **Frontend:** HTML, CSS
- **Veritabanı:** MySQL
- **Güvenlik:** SHA-256 şifre hashleme

## Lisans

Bu proje eğitim amaçlı geliştirilmiştir.




