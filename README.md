# Đố Biển Sâu — Cuộc đua tiến hóa

Game phòng riêng 2–16 người bằng Django, Channels, SQLite và JavaScript. Mỗi người có một vị trí trên bản đồ. Trả lời đúng tiến một bước; hết giờ lùi một bước và mất một máu. Chế độ Tiến hóa kết thúc khi có người lên bờ hoặc chỉ còn một người sống; chế độ Endless không có đích và kéo dài tới khi còn một người sống. Nhân vật chuyển từ cá, sang ếch, rồi người khi đến đích. Các hình ảnh mang tính vui nhộn, không nhằm mô tả tiến hóa sinh học.

## Chạy thử trên máy

Yêu cầu Python 3.10 trở lên:

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_topics
python manage.py runserver 127.0.0.1:8000
```

Mở http://127.0.0.1:8000. Để bạn bè chơi qua Internet có thể dùng Cloudflare Tunnel như bên dưới.

## Chia sẻ qua Cloudflare Tunnel

Giữ game chạy trên `127.0.0.1:8000`, sau đó trong một cửa sổ Terminal khác chạy:

```sh
cloudflared tunnel --url http://127.0.0.1:8000
```

Mở địa chỉ HTTPS `trycloudflare.com` mà lệnh in ra để tạo phòng, rồi gửi link mời từ trang đó. Quick Tunnel có địa chỉ thay đổi khi chạy lại và chỉ hoạt động khi cả game lẫn `cloudflared` còn chạy. Django đang cho phép mọi hostname theo cấu hình hiện tại; máy chủ chỉ nên lắng nghe trên loopback vì ứng dụng tin header HTTPS do proxy chuyển tiếp. Với hostname riêng, cấu hình Cloudflare Tunnel trỏ tới cùng địa chỉ loopback.

## Luật và nội dung

Chủ phòng chọn chủ đề, số bước tới đích, thời gian mỗi lượt, số máu, tỉ lệ gợi ý và phân biệt dấu. Người chơi có thể soạn trước đáp án trong lúc chờ; khi đến lượt, ô nhập tự nhận focus và chỉ khi đó mới có thể gửi. Đáp án đã soạn sẽ xóa khi đổi chủ đề hoặc kết thúc lượt. Các nút biểu cảm nhanh gửi lời khen, cổ vũ và khiêu khích vui tới cả phòng, giới hạn một lần mỗi hai giây. Trả lời sai hoặc trùng không đổi lượt, không đổi chủ đề và đồng hồ tiếp tục chạy. Chủ đề đổi khi có người hết giờ hoặc sau 10 đáp án đúng trong lượt chủ đề hiện tại; bộ đếm 10 được đặt lại sau mỗi lần đổi. Đáp án đúng đã dùng được lưu riêng theo từng chủ đề trong suốt ván, kể cả khi quay lại chủ đề; khi chơi lại, lịch sử được làm mới. Với phòng chỉ có một chủ đề, game vẫn giữ chủ đề và lịch sử đáp án. Nếu một chủ đề đã hết đáp án chưa dùng, người chơi chờ hết giờ để chuyển chủ đề. Gợi ý chỉ được thử sau khi ngừng gõ, không đảm bảo xuất hiện, và không tiết lộ kết quả mơ hồ.

Khi không phân biệt dấu, nếu một chuỗi không dấu khớp nhiều đáp án khác nhau (ví dụ `dua`: dứa/dừa), cần nhập đủ dấu để phân biệt. Chữ hoa/thường và dấu câu không ảnh hưởng kết quả.

Có 29 chủ đề mẫu tại `game/management/commands/seed_topics.py`. Mỗi đáp án là danh sách các tên tương đương ngăn cách bằng `|`. Chỉnh dữ liệu rồi chạy `python manage.py seed_topics` để cập nhật; nên kiểm duyệt thủ công nội dung trước khi công bố.

## Kiểm thử

```sh
python manage.py test game
```

## Chuẩn bị triển khai

Có Dockerfile cho một tiến trình ASGI, SQLite trong `/data/db.sqlite3` và static files qua WhiteNoise. Dùng volume bền vững cho `/data`, tạo khóa bí mật ngẫu nhiên và thiết lập `DJANGO_DEBUG=0`, `DJANGO_SECRET_KEY`. Nếu trang và API dùng các nguồn khác nhau, có thể cấu hình `DJANGO_CSRF_TRUSTED_ORIGINS` (danh sách nguồn HTTPS). Ví dụ tạo khóa:

```sh
python -c 'import secrets; print(secrets.token_urlsafe(64))'
```

Chạy sau một reverse proxy HTTPS hỗ trợ WebSocket và tự đặt `X-Forwarded-Proto` đáng tin cậy; chặn truy cập trực tiếp tới cổng Daphne từ Internet để người ngoài không giả mạo header này. Có thể đặt `DJANGO_HSTS_SECONDS` sau khi đã xác minh HTTPS hoạt động chính xác. Trước khi mở công khai, kiểm tra `python manage.py check --deploy`, backup và phục hồi volume, chính sách rate limiting tại proxy, giới hạn phòng, giám sát lỗi, kiểm thử tải, và chính sách lưu dữ liệu phù hợp.

**Giới hạn bắt buộc:** channel layer và khóa phòng vẫn ở bộ nhớ; chỉ chạy **một tiến trình ASGI, một instance**, không scale ngang. Khi tiến trình khởi động lại, phòng vẫn lưu trong SQLite nhưng đồng hồ chỉ được lập lịch lại khi có người kết nối lại, và hạn cũ tiếp tục trôi. Người chơi không có tài khoản; token vào lại lưu trong trình duyệt. Chủ phòng cần quay lại để khởi động ván sau; người mất kết nối vẫn bị tính thời gian khi đến lượt. Chưa có bảo vệ chống spam ở tầng ứng dụng hay cơ chế tự loại người rời phòng chờ. Vì vậy cấu hình này là cơ sở cho triển khai thử có kiểm soát, chưa được chứng nhận để phát hành công khai quy mô lớn.

## Tài nguyên

Fish Pack, Platformer Characters và Animal Pack Redux của Kenney đều theo CC0. Nguồn, tên file và giấy phép được lưu tại `game/static/game/assets/kenney/`. Chuyển động do dự án tạo bằng CSS; thiết lập giảm chuyển động của thiết bị được tôn trọng.
