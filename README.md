# Task Management API

Python, FastAPI ve PostgreSQL ile geliştirilmiş bir proje ve görev yönetimi backend uygulaması.

Kullanıcılar hesap oluşturabilir, giriş yapabilir ve kendi projelerini ve görevlerini yönetebilir.

## Özellikler

- Kullanıcı kaydı ve Argon2 ile parola hashleme
- JWT tabanlı kimlik doğrulama
- Kullanıcıya özel proje ve görev erişimi
- Proje oluşturma, listeleme, güncelleme ve silme
- Projeye bağlı görev oluşturma, listeleme, güncelleme ve silme
- Görev durumuna göre filtreleme
- Limit ve offset ile sayfalama
- PostgreSQL üzerinde çalışan entegrasyon testleri

## Teknolojiler

Python, FastAPI, SQLAlchemy, PostgreSQL, Pydantic,
pwdlib, PyJWT ve pytest.

## Gereksinimler

- Python ve pip
- Çalışan bir PostgreSQL sunucusu
- SQL dosyalarını çalıştırmak için pgAdmin veya başka bir PostgreSQL istemcisi

## Kurulum

Aşağıdaki komutlar Windows PowerShell içindir.
Terminali projenin ana klasöründe açın.

### 1. Sanal ortam oluşturun

```powershell
py -m venv .venv
```

### 2. Bağımlılıkları kurun

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 3. Veritabanlarını oluşturun

PostgreSQL üzerinde iki ayrı veritabanı oluşturun:

- task_manager
- task_manager_test

Her boş veritabanında aşağıdaki SQL dosyalarını sırayla çalıştırın:

1. sql/001_create_tables.sql
2. sql/002_add_indexes.sql

Bu dosyalar sıfırdan kurulum içindir; mevcut tablolar üzerinde
tekrar çalıştırılmamalıdır.

### 4. Ortam ayarlarını hazırlayın

```powershell
Copy-Item .env.example .env
Copy-Item .env.test.example .env.test
```

Dosyalardaki örnek bağlantı bilgilerini kendi PostgreSQL
kullanıcı adınız ve parolanızla değiştirin.

Bağlantı URL'sindeki parola özel karakter içeriyorsa
URL kodlaması kullanın.

JWT anahtarı üretin:

```powershell
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
```

Üretilen değeri `.env` dosyasındaki `JWT_SECRET` alanına yazın.

Gerçek `.env` ve `.env.test` dosyalarını GitHub'a yüklemeyin.

### 5. Uygulamayı başlatın

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --reload
```

API dokümantasyonu: http://127.0.0.1:8000/docs

## Kullanım

1. POST /auth/register ile kullanıcı oluşturun.
2. POST /auth/login ile giriş yapın.
3. Dönen access_token değerini Swagger'daki Authorize kutusuna girin.
   HTTPBearer alanına yalnızca token'ı yapıştırın.
4. Proje oluşturun ve projeye görev ekleyin.

Örnek görev oluşturma gövdesi:

```json
{
  "title": "SQL çalış",
  "description": "JOIN sorgularını tekrar et",
  "status": "todo"
}
```

İzin verilen görev durumları:

- todo
- in_progress
- done

Filtreleme ve sayfalama örneği:

```http
GET /projects/1/tasks?status=done&limit=5&offset=0
```

Buradaki proje ID'si, giriş yapan kullanıcıya ait olmalıdır.

## API Endpoint'leri

| Metot | Yol | Açıklama |
|---|---|---|
| POST | /auth/register | Kullanıcı kaydı |
| POST | /auth/login | Giriş ve token alma |
| GET | /users/me | Giriş yapan kullanıcının bilgileri |
| POST | /projects | Proje oluşturma |
| GET | /projects | Kullanıcının projelerini listeleme |
| GET | /projects/{project_id} | Proje detayı |
| PATCH | /projects/{project_id} | Proje güncelleme |
| DELETE | /projects/{project_id} | Proje silme |
| POST | /projects/{project_id}/tasks | Görev oluşturma |
| GET | /projects/{project_id}/tasks | Görev listeleme |
| PATCH | /tasks/{task_id} | Görev güncelleme |
| DELETE | /tasks/{task_id} | Görev silme |

## Veritabanı İlişkileri

- Bir kullanıcı birden fazla projenin sahibi olabilir.
- Bir proje birden fazla görev içerebilir.
- Görevlere erişim, bağlı oldukları projenin sahibi üzerinden kontrol edilir.
- Bir proje silindiğinde bağlı görevler de silinir.
- Projesi bulunan kullanıcının silinmesi veritabanı tarafından engellenir.

## Testler

PostgreSQL çalışıyor olmalı ve ayrı test veritabanı hazırlanmalıdır.

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

Test kapsamındaki başlıca senaryolar:

- Kimlik doğrulaması gerektiren endpoint'lere tokensız erişim
- Geçersiz kayıt verilerinin reddedilmesi
- Kullanıcı kaydı, giriş ve profil bilgileri
- Başka kullanıcının projesine ve görevlerine erişimin engellenmesi
- Görev filtreleme ve sayfalama

Veritabanı testlerinde oluşturulan kayıtlar test sonunda
transaction rollback ile geri alınır.

## Mevcut Sınırlamalar

- Frontend bulunmuyor; Swagger üzerinden kullanılabilir.
- Refresh token ve token iptal mekanizması bulunmuyor.
- Projeler tek bir kullanıcıya aittir; ekip üyeliği bulunmuyor.
- E-posta doğrulama ve parola sıfırlama bulunmuyor.

## Öğrenme Kazanımları

Bu projede REST API tasarımı, ilişkisel veritabanları,
foreign key, veri doğrulama, transaction yönetimi,
kimlik doğrulama, yetkilendirme ve otomatik testler uygulandı.