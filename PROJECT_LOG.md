# PROJECT_LOG

## 1) Khởi tạo dự án (2026-03-02)

- Đã tạo bộ tài liệu quản trị dự án:
  - `AGENTS.md`
  - `PROJECT_LOG.md`
  - `CHAT_LOG.md`
  - `ROADMAP.md`
  - `CHECKLIST.md`
- Đã xác nhận các ràng buộc nghiệp vụ từ chủ dự án:
  - sẵn sàng đa chi nhánh
  - có hỗ trợ SPA/Grooming
  - tiếng Việt + múi giờ Việt Nam
  - tệp đính kèm tối đa 10MB/tệp
  - vai trò: bác sĩ / quản lý kho / admin
  - hiện tại chỉ tiền mặt, mở rộng QR/POS sau
  - import Excel hoãn giai đoạn sau

## 2) Nền tảng Giai đoạn 0 + triển khai ban đầu Giai đoạn 1 (2026-03-02)

- Đã dựng stack runtime:
  - `Dockerfile`
  - `docker-compose.yml` (services: `web`, `db`)
  - `requirements.txt`
  - `.env.example`
- Đã triển khai khung backend:
  - `app/main.py` (FastAPI app, session auth, HTML routes)
  - `app/database.py`
  - `app/models.py`
  - `app/security.py`
  - `app/seed.py`
- Đã triển khai các mô hình nghiệp vụ ban đầu:
  - chi nhánh, người dùng, khách hàng, thú cưng, hồ sơ khám, tệp đính kèm
- Đã bootstrap seed khi khởi động:
  - chi nhánh mặc định: `CN 326 Tùng Thiện Vương`
  - người dùng: `admin`, `doctor`, `warehouse`
- Đã triển khai các trang web v1:
  - `app/templates/base.html`
  - `app/templates/login.html`
  - `app/templates/dashboard.html`
  - `app/templates/branches.html`
  - `app/templates/customers.html`
  - `app/templates/pets.html`
  - `app/templates/encounters.html`
  - `app/static/app.css`
- Đã triển khai xử lý tệp đính kèm:
  - nhiều tệp theo từng hồ sơ khám
  - kiểm tra dung lượng tối đa theo env (`MAX_UPLOAD_MB`, mặc định 10MB)
  - ghi chú theo từng tệp
  - lưu local tại `/app/uploads` qua Docker volume

### Sửa lỗi runtime trong quá trình bootstrap

- Đã sửa lỗi crash do thiếu dependency session:
  - thêm `itsdangerous` vào `requirements.txt`.
- Đã sửa lỗi tương thích `passlib` + `bcrypt`:
  - chuyển cơ chế băm mật khẩu sang `pbkdf2_sha256`.

### Kết quả kiểm tra

- `python3 -m compileall app` chạy thành công.
- `docker compose up -d --build` chạy thành công.
- Kiểm tra HTTP smoke:
  - `GET /healthz` -> `200`
  - `GET /login` -> `200`
  - `POST /login` bằng tài khoản seed admin -> redirect `/dashboard`
  - `GET /dashboard` khi đã đăng nhập -> `200`

## 3) Đổi cổng + chuyển pha (2026-03-02)

- Đã đổi cổng runtime để tránh xung đột dịch vụ local:
  - đổi mapping cổng từ `8080` sang `8002` trong `docker-compose.yml`.
  - ứng dụng truy cập tại `http://localhost:8002`.
- Đã hoàn tất hạng mục còn lại của Giai đoạn 1:
  - triển khai giới hạn dữ liệu theo chi nhánh trong `app/main.py`.
  - người dùng không phải admin chỉ xem/tạo dữ liệu trong chi nhánh được gán.
  - admin giữ quyền nhìn toàn cục.
- Đã bắt đầu Giai đoạn 2 (Kho):
  - thêm model trong `app/models.py`:
    - `InventoryItem`
    - `InventoryBatch`
    - `InventoryTxn`
  - thêm route kho trong `app/main.py`:
    - `GET /inventory`
    - `POST /inventory/items`
    - `POST /inventory/batches`
    - `POST /inventory/txns/issue`
  - thêm template kho:
    - `app/templates/inventory.html`
  - thêm liên kết điều hướng tới kho trong `app/templates/base.html`.

### Kết quả kiểm tra

- `python3 -m compileall app` chạy thành công.
- `docker compose up -d --build` chạy thành công.
- Smoke test trên cổng `8002`:
  - `/healthz` -> `200`
  - `/login` -> `200`
  - đăng nhập admin -> `302 /dashboard`
  - `/dashboard` (đã đăng nhập) -> `200`
  - `/inventory` (admin) -> `200`

## 4) Chuẩn hóa tiếng Việt có dấu + cập nhật kế hoạch style (2026-03-02)

- Đã cập nhật quy tắc bắt buộc trong `AGENTS.md`:
  - chuẩn hóa 100% tiếng Việt có dấu cho giao diện hiển thị, thông báo nghiệp vụ và tài liệu.
  - cho phép giữ key kỹ thuật nội bộ bằng tiếng Anh để đảm bảo ổn định hệ thống.
- Đã chuẩn hóa tài liệu chính sang tiếng Việt có dấu:
  - `README.md`
  - `ROADMAP.md`
  - `CHECKLIST.md`
  - `PROJECT_LOG.md`
  - `CHAT_LOG.md`
- Đã cập nhật roadmap/checklist theo hướng triển khai tiếp:
  - hoàn thiện vòng đời đơn thuốc và xác nhận y lệnh chích.
  - nâng cấp layout theo bộ tham chiếu trong thư mục `Resourse`.

## 16) Đồng bộ theme từ Boktoshi + bổ sung Aster (2026-03-04)

- Mục tiêu theo yêu cầu mới:
  - áp dụng bộ theme Boktoshi sang VetManagement,
  - giữ nguyên theme mặc định cũ của VetManagement,
  - đổi tên theme Boktoshi Default khi mang sang Vet thành `Darkblue`.
- Đã triển khai:
  - tạo mới `app/static/theme.js` với 5 lựa chọn:
    - `Default` (theme cũ Vet)
    - `Darkblue` (mang từ Boktoshi Default)
    - `Aster`
    - `Pinky`
    - `Light Green`
  - mở rộng `app/static/app.css` với token theo `html[data-theme=...]` cho 4 theme mới.
  - thêm style `theme-dock` để chọn theme trực tiếp trên giao diện.
  - cập nhật `app/templates/base.html` để nạp `/static/theme.js` và áp dụng cho toàn bộ màn hình trong app.
- Kết quả vận hành:
  - đã chạy lại stack theo quy tắc AGENTS: `docker compose up -d --build`.
  - `GET /healthz` trả `200`.

## 17) Tinh chỉnh thứ tự theme dock theo chuẩn Boktoshi (2026-03-04)

- Theo xác nhận mới của người dùng, đã sắp lại thứ tự hiển thị theme trong `app/static/theme.js` thành:
  - `Default` -> `Aster` -> `Pinky` -> `Light Green` -> `Darkblue`
- Giữ nguyên quy tắc quan trọng:
  - `Default` vẫn là mặc định của VetManagement.
  - `Darkblue` vẫn là theme port từ Boktoshi Default, chỉ thay đổi vị trí hiển thị trong dropdown.

## 18) Sửa tương phản Darkblue/Aster (2026-03-04)

- Người dùng phản hồi khi chọn `Aster`/`Darkblue` còn nhiều ô nền trắng và chữ bị mờ.
- Đã refactor `app/static/app.css` để loại bỏ hard-code màu sáng trong các block chính:
  - sidebar/topbar,
  - hero/panel/card/metric/workspace,
  - input/select/textarea,
  - label/table header/log text,
  - màu nút chính/phụ.
- Đã chuyển sang token theo theme (`--sidebar-grad-*`, `--topbar-*`, `--hero-*`, `--metric-*`, `--field-*`, `--table-*`, `--label-color`, `--log-text`, ...), giúp `Aster` và `Darkblue` hiển thị đúng độ tương phản.
- Vận hành sau code:
  - chạy `docker compose up -d --build` thành công.
  - `GET /healthz` trả `200`.

## 5) Triển khai trọn gói chuẩn hóa tiếng Việt + nâng cấp giao diện (2026-03-02)

- Đã chuẩn hóa tiếng Việt có dấu trên toàn bộ lớp hiển thị:
  - thông điệp lỗi nghiệp vụ trong `app/main.py`
  - nội dung hiển thị ở `app/templates/*.html`
  - nhãn vai trò/loài/trạng thái được map rõ ràng ở backend và render ra giao diện
- Đã đồng bộ mặc định thương hiệu và chi nhánh theo tiếng Việt có dấu:
  - `app/config.py`
  - `.env.example`
  - `docker-compose.yml`
  - `app/seed.py` (tên người dùng seed hiển thị)
- Đã tăng độ an toàn seed dữ liệu:
  - ưu tiên tìm chi nhánh seed theo mã `CN326TTV` để tránh tạo trùng do khác dấu.
  - tự đồng bộ tên hiển thị có dấu cho tài khoản `admin`, `doctor`, `warehouse` nếu đã tồn tại.
- Đã nâng cấp giao diện theo bộ tham chiếu trong `Resourse`:
  - thiết kế lại `app/static/app.css` với token màu teal sáng, bo góc lớn, card/shadow mềm
  - cải tiến cấu trúc hiển thị và bảng dữ liệu cho các trang:
    - `app/templates/base.html`
    - `app/templates/login.html`
    - `app/templates/dashboard.html`
    - `app/templates/branches.html`
    - `app/templates/customers.html`
    - `app/templates/pets.html`
    - `app/templates/inventory.html`
    - `app/templates/encounters.html`
- Đã kiểm tra cú pháp sau khi chỉnh sửa:
  - `python3 -m compileall app` chạy thành công.

## 6) Tinh chỉnh theo style Digitail + tự động vận hành Docker (2026-03-02)

- Đã tiếp tục tinh chỉnh giao diện theo hướng Digitail (inspired, không sao chép trực tiếp):
  - bổ sung khối "Không gian vận hành" cho dashboard để tăng cảm giác SaaS theo khu vực nghiệp vụ.
  - cập nhật style card/tương tác trong `app/static/app.css`.
- Đã bổ sung quy tắc vận hành bắt buộc trong `AGENTS.md`:
  - sau mỗi phiên code phải chạy `docker compose up -d --build`.
  - sau khi chạy phải kiểm tra nhanh `GET /healthz` trả `200`.
- Đã thực hiện lại Docker theo đúng quy tắc mới:
  - `docker compose up -d --build` thành công.
  - `curl http://localhost:8002/healthz` trả `200`.

## 7) Hoàn tất Giai đoạn 2, 3, 4 + kiểm thử vòng lặp (2026-03-02)

- Đã hoàn tất toàn bộ hạng mục còn thiếu của Giai đoạn 2:
  - đóng/mở đơn thuốc (`/prescriptions/{id}/close`, `/prescriptions/{id}/reopen`)
  - xác nhận/hủy y lệnh chích (`/injections/{id}/perform`, `/injections/{id}/cancel`)
  - xuất kho FEFO tự động khi kê đơn hoặc khi thực hiện y lệnh chích
- Đã triển khai đầy đủ Giai đoạn 3 (SPA/Grooming):
  - thêm model và route cho danh mục dịch vụ grooming
  - thêm model và route cho phiếu grooming, dòng dịch vụ, cập nhật trạng thái vận hành
  - thêm giao diện `app/templates/grooming.html`
- Đã triển khai đầy đủ Giai đoạn 4 (Hóa đơn/Thanh toán tiền mặt):
  - thêm model hóa đơn, dòng hóa đơn, thanh toán
  - lập hóa đơn từ hồ sơ khám, từ grooming, và thủ công
  - thu tiền nhiều đợt, tự tính lại trạng thái `OPEN/PARTIAL/PAID`
  - thêm giao diện `app/templates/billing.html`
- Đã mở rộng dữ liệu mẫu lớn trong `app/seed.py`:
  - seed thêm 3 chi nhánh hoạt động
  - seed bác sĩ theo danh sách người dùng cung cấp: Tấn Đạt, Trung Hiếu, Mai Thy, Đông Nhựt, Thu Hồng, Thanh Hà, Minh Đăng, Các Hữu, Thanh Phong, Thoại My, Mộng Thùy
  - seed nhiều khách hàng, thú cưng, kho thuốc/lô hàng, hồ sơ khám, đơn thuốc, y lệnh chích, grooming order, hóa đơn và thanh toán
  - cơ chế idempotent, tránh nhân bản dữ liệu không kiểm soát
- Đã bổ sung kiểm thử tích hợp:
  - `tests/test_live_flows.py` kiểm thử end-to-end luồng Giai đoạn 2, 3, 4
  - thêm `pytest`, `httpx`, `pytest.ini`, `tests/conftest.py`

### Kết quả kiểm thử

- `python3 -m compileall app tests` thành công
- `pytest tests/test_live_flows.py` thành công: `3 passed`
- chạy lặp 3 vòng liên tiếp cùng bộ test: cả 3 vòng đều `3 passed`
- sau hoàn tất thay đổi đã chạy lại Docker:
  - `docker compose up -d --build` thành công
  - `GET /healthz` trả `200`

## 8) Tối ưu hiển thị danh sách dài theo yêu cầu người dùng (2026-03-02)

- Đã bổ sung phân trang cho trang kho theo đúng yêu cầu "20 dòng mỗi phần":
  - khối `Tồn kho theo lô`: 20 dòng/trang
  - khối `Lịch sử giao dịch kho`: 20 dòng/trang
  - mỗi khối có điều hướng `Back/Next` độc lập
- Đã cập nhật backend cho phân trang:
  - thêm query params `batch_page`, `txn_page` ở route `GET /inventory`
  - thêm thông tin tổng số trang/tổng dòng để render điều hướng
- Đã cập nhật giao diện:
  - `app/templates/inventory.html` (hiển thị thông tin trang + nút Back/Next)
  - `app/static/app.css` (style cho cụm điều hướng phân trang)

### Kết quả kiểm tra

- `python3 -m compileall app tests` thành công
- `pytest tests/test_live_flows.py` thành công: `3 passed`
- `docker compose up -d --build` thành công
- `GET /healthz` trả `200`

## 19) Hotfix hồi quy textbox Pinky/Light Green sau sửa theme tối (2026-03-04)

- Người dùng phản hồi regression: sau khi tăng tương phản cho `Aster`/`Darkblue`, nền textbox của `Pinky` và `Light Green` bị đổi so với bản đã duyệt trước đó.
- Đã fix theo hướng isolate:
  - chỉ rollback nền field của 2 theme sáng về trắng:
    - `html[data-theme="pinky"] --field-bg: #ffffff`
    - `html[data-theme="light-green"] --field-bg: #ffffff`
  - giữ nguyên các cải tiến tương phản cho `Aster` và `Darkblue`.
- Vận hành sau code:
  - chạy `docker compose up -d --build` thành công.
  - `GET /healthz` trả `200`.

## 9) Hoàn thiện CRUD + tìm kiếm theo trường + phân trang đồng bộ (2026-03-02)

- Đã thiết kế lại bố cục điều hướng:
  - chuyển từ nav ngang sang sidebar trái để tránh rớt dòng menu
  - topbar gọn chỉ giữ trạng thái người dùng và đăng xuất
- Đã mở rộng CRUD cho các module chính:
  - `branches`: thêm/sửa/xóa (xóa mềm nếu có dữ liệu liên quan)
  - `customers`: thêm/sửa/xóa
  - `pets`: thêm/sửa/xóa
  - `encounters`: thêm/sửa/xóa + cập nhật thông tin khám
  - `inventory_items`: thêm/sửa/xóa (xóa mềm khi đã có lô)
  - `grooming_services`: thêm/sửa/xóa (xóa mềm khi đã phát sinh phiếu)
  - `billing`: thêm thao tác hủy hóa đơn chưa thu tiền
- Đã triển khai tìm kiếm theo trường cho các màn:
  - chi nhánh, khách hàng, thú cưng, hồ sơ khám, kho thuốc, grooming, hóa đơn
- Đã chuẩn hóa phân trang 20 dòng + `Back/Next` cho danh sách chính:
  - chi nhánh, khách hàng, thú cưng, hồ sơ khám
  - mặt hàng kho, tồn kho theo lô, lịch sử giao dịch kho
  - danh mục dịch vụ grooming, phiếu grooming
  - danh sách hóa đơn
- Đã cập nhật giao diện tương ứng trong templates:
  - `app/templates/base.html`
  - `app/templates/branches.html`
  - `app/templates/customers.html`
  - `app/templates/pets.html`
  - `app/templates/encounters.html`
  - `app/templates/inventory.html`
  - `app/templates/grooming.html`
  - `app/templates/billing.html`
  - `app/static/app.css`

### Kết quả kiểm tra

- `python3 -m compileall app tests` thành công
- `pytest tests/test_live_flows.py` thành công: `3 passed`
- `docker compose up -d --build` thành công
- `GET /healthz` trả `200`

## 10) Sửa lỗi parse tham số lọc rỗng khi bấm Next (2026-03-02)

- Đã sửa lỗi `int_parsing` khi URL có `q_branch_id=` rỗng ở các màn:
  - khách hàng (`/customers`)
  - thú cưng (`/pets`)
  - hồ sơ khám (`/encounters`)
- Cách xử lý:
  - đổi tham số `q_branch_id` sang kiểu chuỗi và parse an toàn bằng helper `_parse_optional_int`.
  - giữ hành vi cũ: khi rỗng thì hiểu là không lọc theo chi nhánh.

### Kết quả kiểm tra

- `python3 -m compileall app` thành công
- `pytest tests/test_live_flows.py` thành công: `3 passed`
- Smoke test URL thực tế:
  - `/customers?page=2&q_branch_id=` -> `200`
  - `/pets?page=2&q_branch_id=` -> `200`
  - `/encounters?page=2&q_branch_id=` -> `200`
- `docker compose up -d --build` thành công
- `GET /healthz` trả `200`

## 11) Tối ưu UX phân trang + trang Report/Chatlog đầy đủ (2026-03-02)

- Đã sửa trải nghiệm phân trang bị văng về đầu trang bằng cách neo theo section:
  - inventory: `#inventory-items`, `#inventory-batches`, `#inventory-txns`
  - các màn khác: branches/customers/pets/encounters/grooming/billing
- Đã tạo trang báo cáo và nhật ký đầy đủ trong ứng dụng:
  - route `/report` (Admin) đọc nội dung từ `REPORT_FULL.md`
  - route `/chatlog-full` (Admin) đọc nội dung từ `CHATLOG_FULL.md`
  - thêm link truy cập trực tiếp ở menu trái
- Đã thêm template hiển thị:
  - `app/templates/report.html`
  - `app/templates/chatlog_full.html`
- Đã thêm tệp dữ liệu đầy đủ:
  - `REPORT_FULL.md`
  - `CHATLOG_FULL.md`
- Đã cập nhật quy tắc tài liệu trong `AGENTS.md`:
  - bắt buộc duy trì `CHATLOG_FULL.md` và `REPORT_FULL.md` sau mỗi đợt code.

### Kết quả kiểm tra

- `python3 -m compileall app tests` thành công
- `pytest tests/test_live_flows.py` thành công: `3 passed`
- `docker compose up -d --build` thành công
- `GET /healthz` trả `200`

## 12) Triển khai lớn Phase 1, 2, 3 kiến trúc API-first (2026-03-02)

- Đã triển khai nền kiến trúc mới song song hệ thống hiện tại:
  - package `backend_api/` cho API v1.
  - JWT auth cho API (`POST /api/v1/auth/login`).
  - dependency phân quyền/branch scope cho API.
- Đã triển khai API v1 cốt lõi (CRUD + tìm kiếm + phân trang):
  - branches
  - customers
  - pets
  - inventory items
- Đã tích hợp API v1 vào app hiện tại qua `app.include_router(api_v1_router)`.
- Đã dựng Web Admin V2 mẫu:
  - route `/v2`
  - giao diện fetch API khách hàng không full reload
  - hỗ trợ đăng nhập API + tìm kiếm + Back/Next dữ liệu bảng
- Đã thêm tài liệu kiến trúc mới:
  - `docs/architecture.md`
  - `docs/blueprint.md`
  - `docs/testing-strategy.md`
- Đã thêm test API v1:
  - `tests/test_api_v1.py`
- Đã cập nhật báo cáo/chatlog đầy đủ:
  - cập nhật `REPORT_FULL.md`
  - cập nhật `CHATLOG_FULL.md`

### Kết quả kiểm tra

- `python3 -m compileall app backend_api tests` thành công
- `pytest tests/test_live_flows.py` thành công
- `pytest tests/test_api_v1.py` thành công
- chạy lặp 3 vòng liên tiếp (`live_flows + api_v1`) đều pass ổn định
- `docker compose up -d --build` thành công
- `GET /healthz` trả `200`

## 13) Mở rộng API v1 cho hồ sơ khám + mở rộng Web Admin V2 (2026-03-02)

- Đã mở rộng `backend_api` với module hồ sơ khám (`encounters`):
  - `GET /api/v1/encounters` (tìm kiếm theo trường + phân trang)
  - `POST /api/v1/encounters`
  - `PUT /api/v1/encounters/{id}`
  - `DELETE /api/v1/encounters/{id}`
- Đã chuẩn hóa xử lý query rỗng `q_branch_id=` cho API v1 ở các màn list:
  - customers
  - pets
  - encounters
  - inventory items
  - bằng helper parse an toàn `_query_int`.
- Đã cập nhật schema API mới trong `backend_api/schemas.py`:
  - `EncounterCreate`, `EncounterUpdate`, `EncounterOut`.
- Đã mở rộng Web Admin V2:
  - thêm bảng hồ sơ khám dùng fetch API (không reload toàn trang).
  - hỗ trợ tìm theo tên thú cưng, trạng thái, và phân trang `Back/Next`.
- Đã mở rộng test `tests/test_api_v1.py`:
  - CRUD hồ sơ khám API v1.
  - kiểm tra các endpoint xử lý ổn định với `q_branch_id=` rỗng.

### Kết quả kiểm tra

- `pytest tests/test_api_v1.py tests/test_live_flows.py` thành công: `6 passed`
- Chạy lặp 3 vòng liên tiếp cùng bộ test đều pass ổn định
- `docker compose up -d --build` thành công
- `GET /healthz` trả `200`

## 14) Hoàn thiện API v1 cho grooming/billing + CRUD V2 cơ bản (2026-03-02)

- Đã mở rộng API v1 cho grooming:
  - `GET/POST/PUT/DELETE /api/v1/grooming/services`
  - `GET/POST /api/v1/grooming/orders`
  - `POST /api/v1/grooming/orders/{id}/items`
  - `PUT /api/v1/grooming/orders/{id}/status`
- Đã mở rộng API v1 cho billing:
  - `GET /api/v1/billing/invoices`
  - `POST /api/v1/billing/invoices/manual`
  - `POST /api/v1/billing/invoices/from-encounter`
  - `POST /api/v1/billing/invoices/from-grooming`
  - `POST /api/v1/billing/invoices/{id}/payments`
  - `POST /api/v1/billing/invoices/{id}/cancel`
- Đã bổ sung schema API cho grooming/billing trong `backend_api/schemas.py`.
- Đã mở rộng trang `Web Admin V2` để thao tác CRUD cơ bản không reload cho:
  - khách hàng (thêm/sửa/xóa)
  - hồ sơ khám (thêm/sửa trạng thái/xóa)
  - hỗ trợ click trên bảng để nạp nhanh dữ liệu vào form.
- Đã mở rộng test API:
  - thêm luồng grooming + lập hóa đơn từ grooming + thu tiền đủ và xác nhận trạng thái `PAID`.

### Kết quả kiểm tra

- `python3 -m compileall backend_api app tests` thành công
- `pytest tests/test_api_v1.py tests/test_live_flows.py` thành công: `7 passed`
- chạy lặp 3 vòng liên tiếp cùng bộ test đều pass ổn định
- `docker compose up -d --build` thành công
- `GET /healthz` trả `200`

## 15) Đẩy Phase 5 V2: màn grooming/billing trên Web Admin mới (2026-03-02)

- Đã mở rộng Web Admin V2 trong `app/templates/v2.html`:
  - thêm khu vực vận hành grooming services (list + thêm/sửa/xóa).
  - thêm khu vực vận hành grooming orders (list + tạo phiếu + thêm dịch vụ + cập nhật trạng thái).
  - thêm khu vực billing invoices (list + thu tiền + hủy hóa đơn).
- Đã mở rộng `app/static/v2.js`:
  - thêm fetch + render + phân trang Back/Next cho grooming services, grooming orders, invoices.
  - thêm thao tác CRUD/transition cơ bản bằng API không reload trang.
  - thêm cơ chế click row để nạp dữ liệu vào form thao tác nhanh.
  - tự nạp branch mặc định sau login API để giảm thao tác nhập tay.
- Đã mở rộng test API `tests/test_api_v1.py`:
  - thêm case `manual invoice + cancel` để bao phủ endpoint hủy hóa đơn API v1.

### Kết quả kiểm tra

- `python3 -m compileall backend_api app tests` thành công
- `pytest tests/test_api_v1.py tests/test_live_flows.py` thành công: `8 passed`
- chạy lặp 3 vòng liên tiếp cùng bộ test đều pass ổn định
- `docker compose up -d --build` thành công
- `GET /healthz` trả `200`

## 16) Đẩy tiếp Phase 5 V2: tạo hóa đơn trực tiếp từ V2 (2026-03-02)

- Đã mở rộng màn `Billing API v1` trên `app/templates/v2.html`:
  - tạo hóa đơn manual ngay trên V2.
  - tạo hóa đơn từ hồ sơ khám (`Encounter ID`).
  - tạo hóa đơn từ phiếu grooming (`Grooming Order ID`).
  - giữ các thao tác đã có: tải danh sách, thu tiền, hủy hóa đơn.
- Đã mở rộng `app/static/v2.js`:
  - thêm handler `createManualInvoice`, `createInvoiceFromEncounter`, `createInvoiceFromGrooming`.
  - thêm auto-fill liên kết giữa bảng customers/encounters/grooming-orders với form billing.
  - thêm đồng bộ `branch_id` mặc định cho khối billing sau đăng nhập API.
- Đã mở rộng test API:
  - thêm case `invoice from encounter + block overpay`.
  - xác nhận chặn thu vượt tổng hóa đơn trả `400`.

### Kết quả kiểm tra

- `python3 -m compileall backend_api app tests` thành công
- `pytest tests/test_api_v1.py tests/test_live_flows.py` thành công: `9 passed`
- chạy lặp 3 vòng liên tiếp cùng bộ test đều pass ổn định
- `docker compose up -d --build` thành công
- `GET /healthz` trả `200`

## 17) Đẩy tiếp Phase 5 V2: điều trị + tệp đính kèm trên API-first (2026-03-02)

- Đã mở rộng API v1 trong `backend_api/router.py` cho nhóm điều trị:
  - `GET /api/v1/encounters/{id}/prescriptions/items`
  - `POST /api/v1/encounters/{id}/prescriptions/items`
  - `POST /api/v1/prescriptions/{id}/close`
  - `POST /api/v1/prescriptions/{id}/reopen`
  - `GET /api/v1/encounters/{id}/injections`
  - `POST /api/v1/encounters/{id}/injections`
  - `POST /api/v1/injections/{id}/perform`
  - `POST /api/v1/injections/{id}/cancel`
  - `GET /api/v1/encounters/{id}/attachments`
  - `POST /api/v1/encounters/{id}/attachments` (multipart upload)
  - `DELETE /api/v1/attachments/{id}`
- Đã bổ sung schema API điều trị/tệp trong `backend_api/schemas.py`.
- Đã mở rộng Web Admin V2 trong `app/templates/v2.html` + `app/static/v2.js`:
  - thêm khu điều trị để thao tác đơn thuốc, y lệnh chích, tệp đính kèm không reload trang.
  - hỗ trợ click dòng dữ liệu để auto-fill ID giữa encounter và module điều trị.
- Đã mở rộng test API:
  - thêm case end-to-end điều trị + attachment upload/delete.

### Kết quả kiểm tra

- `python3 -m compileall backend_api app tests` thành công
- `pytest tests/test_api_v1.py tests/test_live_flows.py` thành công: `10 passed`
- chạy lặp 3 vòng liên tiếp cùng bộ test đều pass ổn định
- `docker compose up -d --build` thành công
- `GET /healthz` trả `200`

## 18) Đẩy tiếp Phase 5 V2: kho lô hàng + giao dịch trên API-first (2026-03-02)

- Đã mở rộng API v1 cho kho trong `backend_api/router.py`:
  - `GET /api/v1/inventory/batches` (list/filter/pagination)
  - `POST /api/v1/inventory/batches` (nhập lô + tự ghi `txn_type=IN`)
  - `GET /api/v1/inventory/txns` (list/filter/pagination)
  - `POST /api/v1/inventory/txns/issue` (xuất kho theo batch)
- Đã bổ sung schema kho trong `backend_api/schemas.py`:
  - `InventoryBatchCreate`, `InventoryBatchOut`
  - `InventoryIssueCreate`, `InventoryTxnOut`
- Đã mở rộng Web Admin V2:
  - thêm khu kho trong `app/templates/v2.html`
  - thêm thao tác nhập lô/xuất kho + danh sách lô/giao dịch không reload trong `app/static/v2.js`
  - thêm phân trang Back/Next cho bảng lô hàng và giao dịch kho trên V2
  - click dòng lô hàng sẽ auto-fill `batch_id` cho thao tác xuất
- Đã mở rộng test API:
  - thêm case `inventory batches + issue flow` trong `tests/test_api_v1.py`.

### Kết quả kiểm tra

- `python3 -m compileall backend_api app tests` thành công
- `pytest tests/test_api_v1.py tests/test_live_flows.py` thành công: `11 passed`
- chạy lặp 3 vòng liên tiếp cùng bộ test đều pass ổn định
- `docker compose up -d --build` thành công
- `GET /healthz` trả `200`

## 19) Đẩy tiếp Phase 5 V2: guard theo vai trò + endpoint hồ sơ người dùng API (2026-03-02)

- Đã bổ sung endpoint xác định người dùng hiện tại:
  - `GET /api/v1/auth/me` trong `backend_api/router.py`.
- Đã bổ sung schema `MeResponse` trong `backend_api/schemas.py`.
- Đã mở rộng Web Admin V2:
  - hiển thị vai trò API hiện tại (`v2-role-badge`).
  - thêm guard thao tác theo vai trò ở client (`app/static/v2.js`) để hạn chế nút thao tác không phù hợp quyền:
    - Doctor/Admin: thao tác hồ sơ khám + treatment
    - Inventory/Admin: thao tác kho + dịch vụ grooming + thu/hủy hóa đơn tiền mặt
    - thao tác không phù hợp quyền sẽ bị disable phía UI
- Đã thêm test API:
  - `test_api_v1_auth_me` xác nhận endpoint `/api/v1/auth/me` hoạt động đúng.

### Kết quả kiểm tra

- `python3 -m compileall backend_api app tests` thành công
- `pytest tests/test_api_v1.py tests/test_live_flows.py` thành công: `12 passed`
- chạy lặp 3 vòng liên tiếp cùng bộ test đều pass ổn định
- `docker compose up -d --build` thành công
- `GET /healthz` trả `200`

## 20) Đẩy tiếp Phase 5: chuẩn bị tắt SSR theo module bằng cờ cấu hình (2026-03-02)

- Đã bổ sung cờ cấu hình trong `app/config.py`:
  - `V2_PREFERRED_NAV`
  - `LEGACY_INVENTORY_ENABLED`
  - `LEGACY_GROOMING_ENABLED`
  - `LEGACY_BILLING_ENABLED`
- Đã cập nhật `.env.example` với đầy đủ cờ chuyển đổi mới.
- Đã cập nhật context render để template nhận `v2_preferred_nav`.
- Đã cập nhật `app/templates/base.html`:
  - link sidebar các module kho/grooming/billing ưu tiên trỏ sang V2 theo cờ `V2_PREFERRED_NAV`.
- Đã cập nhật route SSR cũ trong `app/main.py`:
  - nếu tắt cờ legacy từng module thì route SSR sẽ redirect sang section tương ứng trong `/v2`.
  - giữ tương thích ngược vì mặc định các cờ legacy vẫn bật (`=1`).

### Kết quả kiểm tra

- `python3 -m compileall backend_api app tests` thành công
- `pytest tests/test_api_v1.py tests/test_live_flows.py` thành công: `12 passed`
- chạy lặp 3 vòng liên tiếp cùng bộ test đều pass ổn định
- `docker compose up -d --build` thành công
- `GET /healthz` trả `200`
