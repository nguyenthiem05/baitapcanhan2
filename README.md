# Sổ chi tiêu cá nhân – Bài cá nhân 2 (Flask + MariaDB)

Ứng dụng web ghi chi tiêu: đăng ký, đăng nhập (mật khẩu băm), thêm – xem – sửa – xóa khoản chi.
Kiến trúc: Trình duyệt → Nginx (:80) → Gunicorn/Flask (127.0.0.1:8000) → MariaDB (127.0.0.1:3306).

## Cài lại từ đầu (Ubuntu Server)

```bash
# 1. Gói cần thiết
sudo apt update
sudo apt install -y python3-venv python3-pip git nginx mariadb-server

# 2. Cơ sở dữ liệu và người dùng riêng (đổi tên/mật khẩu cho khớp .env)
sudo mariadb -e "CREATE DATABASE todo_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'todo_user'@'127.0.0.1' IDENTIFIED BY 'MAT_KHAU_CUA_BAN';
GRANT ALL PRIVILEGES ON todo_db.* TO 'todo_user'@'127.0.0.1'; FLUSH PRIVILEGES;"

# 3. Mã nguồn
sudo git clone <URL_GITHUB> /var/www/webapp
cd /var/www/webapp
sudo python3 -m venv venv
sudo venv/bin/pip install -r requirements.txt

# 4. Tệp .env (không có trên GitHub)
sudo cp .env.example .env
sudo nano .env
sudo chown -R www-data:www-data /var/www/webapp
sudo chmod 600 /var/www/webapp/.env

# 5. Dịch vụ systemd
sudo cp deploy/webapp.service /etc/systemd/system/webapp.service
sudo systemctl daemon-reload
sudo systemctl enable --now webapp

# 6. Nginx reverse proxy
sudo cp deploy/nginx-webapp.conf /etc/nginx/sites-available/webapp
sudo ln -sf /etc/nginx/sites-available/webapp /etc/nginx/sites-enabled/webapp
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl reload nginx

# 7. Tường lửa (tham số là dải mạng ảo của VPS)
bash deploy/ufw.sh 10.10.10.0/24
```

Mở `http://<IP VPS>` từ máy cùng mạng ảo.

## Kiểm tra
```bash
systemctl status webapp
sudo ss -tlnp
sudo ufw status verbose
```
