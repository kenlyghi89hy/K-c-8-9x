# HƯỚNG DẪN TẠO BOT FACEBOOK MESSENGER

Bot gồm 3 phần: Fanpage (nơi khách nhắn) → code bot `bot.py` (máy chủ nhận/gửi tin) → AI API (bộ não trả lời).
Anh làm các bước lấy mã, mình hỗ trợ kiểm tra từng bước. Không gửi bất kỳ mã/khóa nào qua chat.

## Bước 1 — Fanpage
Có sẵn Fanpage của shop thì dùng luôn. Chưa có: vào facebook.com/pages/create tạo trang mới.

## Bước 2 — Lấy khóa AI API (bộ não)
Chọn 1 trong 3 (đều trả theo lượng dùng, shop nhỏ vài đô/tháng):
- Gemini (rẻ, có hạn mức miễn phí): aistudio.google.com → Get API key
- OpenAI: platform.openai.com → API keys
- Claude: console.anthropic.com → API keys
Tạo khóa xong giữ riêng, bước 4 sẽ dán vào trang deploy.

## Bước 3 — Đưa bot lên mạng (deploy)
Webhook của Facebook cần địa chỉ HTTPS công khai. Cách dễ nhất, miễn phí:
1. Tạo tài khoản render.com (đăng nhập bằng GitHub/Google).
2. New → Web Service → kết nối kho chứa code chứa thư mục `bot-messenger` này
   (hoặc chọn "Deploy an existing image"/upload tùy giao diện hiện tại).
3. Start Command: `python3 bot.py` (file `render.yaml` đã khai sẵn; nếu Render hỏi thì điền đúng dòng này, Build Command để trống hoặc `pip install -r requirements.txt`)
4. Environment Variables: điền theo `.env.example`
   (PAGE_ACCESS_TOKEN lấy ở bước 4, VERIFY_TOKEN tự đặt một chuỗi bất kỳ).
5. Deploy xong Render cấp địa chỉ dạng `https://ten-bot.onrender.com` — đây là URL webhook.
Lưu ý gói miễn phí của Render có thể "ngủ" khi lâu không có tin, tin đầu tiên trả lời chậm vài chục giây.

## Bước 4 — Tạo ứng dụng Meta và lấy mã Fanpage
1. Vào developers.facebook.com → My Apps → Create App → chọn loại "Other" → "Business".
2. Trong ứng dụng: Add Product → Messenger → Set Up.
3. Mục Access Tokens: chọn Fanpage của anh → Generate Token → sao chép mã,
   dán vào biến PAGE_ACCESS_TOKEN trên Render (bước 3.4) rồi deploy lại.
4. Mục Webhooks → Add Callback URL:
   - Callback URL: `https://ten-bot.onrender.com/` (địa chỉ ở bước 3.5)
   - Verify Token: đúng chuỗi VERIFY_TOKEN đã đặt ở bước 3.4
   - Verify and Save.
5. Webhook Fields: tích `messages` và `messaging_postbacks`.
6. Mục Access Tokens → Add or Remove Pages / Subscribe: đăng ký Fanpage vào webhook.

## Bước 5 — Kiểm tra
Nhắn thử vào Fanpage bằng tài khoản Facebook của anh (chủ trang/admin).
Bot trả lời được là xong phần kỹ thuật. Ở chế độ phát triển, chỉ admin/tester của
ứng dụng mới chat được với bot; muốn mọi khách dùng được thì gửi ứng dụng cho Meta
xét duyệt quyền `pages_messaging` (App Review) — mình soạn nội dung mô tả giúp anh.

## Dạy bot kiến thức shop
Sửa file `knowledge.md`: tên shop, sản phẩm, giá, chính sách giao hàng/đổi trả.
Bot chỉ trả lời theo nội dung này. Sửa xong deploy lại là bot cập nhật.

## Bảo mật
- PAGE_ACCESS_TOKEN và AI_API_KEY là mật khẩu của shop: chỉ dán vào trang deploy,
  không gửi qua chat, không chụp màn hình chia sẻ.
- Nếu lộ khóa: vào Meta/Google/OpenAI thu hồi và tạo khóa mới ngay.

## Lưu ý model Gemini (cập nhật 11/12/2026)
Model mặc định trong code là `gemini-3.5-flash-lite` (còn hạn mức miễn phí, nhanh, rẻ — hợp tư vấn bán hàng). Model cũ `gemini-2.0-flash` đã bị Google tắt từ 01/06/2026, không dùng nữa. Muốn đổi model thì thêm biến `AI_MODEL` trên Render, ví dụ `gemini-3.6-flash`.
