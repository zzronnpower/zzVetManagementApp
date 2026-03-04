# REPORT ĐẦY ĐỦ

Tệp này là báo cáo đầy đủ theo đợt triển khai lớn, không rút gọn nội dung.

## 1) Mục tiêu đợt triển khai

Đợt triển khai tập trung vào các mục tiêu sau:

1. Chuẩn hóa tiếng Việt có dấu toàn hệ thống hiển thị.
2. Hoàn tất nghiệp vụ Giai đoạn 2, 3, 4.
3. Nâng cấp layout theo hướng chuyên nghiệp hơn, nhất quán hơn.
4. Thêm CRUD + tìm kiếm theo trường + phân trang 20 dòng trên các màn chính.
5. Tối ưu trải nghiệm phân trang (neo đúng vị trí section, tránh văng về đầu trang).
6. Thiết lập cơ chế báo cáo và chatlog đầy đủ, không tóm tắt.

## 9) Bổ sung đợt mới: đồng bộ theme từ Boktoshi (2026-03-04)

### 9.1 Mục tiêu

- Áp dụng bộ theme của Boktoshi cho VetManagement.
- Giữ nguyên giao diện mặc định cũ của VetManagement làm `Default`.
- Đổi tên theme `Default` của Boktoshi thành `Darkblue` khi đưa vào VetManagement.
- Bổ sung theme `Aster` để đồng bộ với phần giao diện giao dịch ASTER.

### 9.2 Các thay đổi kỹ thuật đã thực hiện

- Tạo file `app/static/theme.js` cho VetManagement:
  - Quản lý localStorage key `vet_theme`.
  - Theme hợp lệ: `default`, `darkblue`, `aster`, `pinky`, `light-green`.
  - Tự mount dock chọn theme toàn cục.
- Mở rộng `app/static/app.css`:
  - Bổ sung khối biến cho:
    - `html[data-theme="darkblue"]`
    - `html[data-theme="pinky"]`
    - `html[data-theme="light-green"]`
    - `html[data-theme="aster"]`
  - Bổ sung style cho dock chọn theme (`.theme-dock`) để hoạt động nhất quán trên toàn app.
- Cập nhật `app/templates/base.html`:
  - Thêm `<script src="/static/theme.js"></script>` trước `</body>` để mọi trang dùng chung theme engine.

### 9.3 Kết quả

- VetManagement có đủ 5 lựa chọn theme ở runtime:
  - `Default` (theme cũ giữ nguyên)
  - `Darkblue` (port từ Boktoshi Default)
  - `Aster`
  - `Pinky`
  - `Light Green`
- Theme được lưu localStorage, đổi theo phiên người dùng và không ảnh hưởng dữ liệu nghiệp vụ.

### 9.4 Tinh chỉnh bổ sung sau xác nhận người dùng

- Đã cập nhật thứ tự theme trong dock để đồng bộ cách nhìn với Boktoshi:
  - `Default` -> `Aster` -> `Pinky` -> `Light Green` -> `Darkblue`.
- Mục tiêu của thay đổi này là thuận thao tác và nhận diện nhanh các theme thường dùng, không thay đổi nền tảng kỹ thuật của engine theme.

### 9.5 Hotfix hiển thị cho theme tối

- Phản hồi thực tế: khi chọn `Aster` hoặc `Darkblue`, nhiều thành phần còn nền trắng và chữ bị mờ.
- Root-cause:
  - stylesheet còn các rule hard-code màu sáng (`#fff`, gradient sáng, text màu xám sáng) thay vì token theo theme.
- Cách xử lý:
  - mở rộng token và thay thế các màu hard-code tại các khu vực chính:
    - navigation shell,
    - hero/panel/card/metric/workspace,
    - form fields,
    - text labels/table/log,
    - button colors.
  - giữ nguyên hành vi theme sáng (`Pinky`, `Light Green`) để tránh regression.
- Kết quả:
  - `Aster` và `Darkblue` có độ tương phản phù hợp cho vận hành thực tế.

## 2) Phạm vi kỹ thuật đã triển khai

### 2.1 Backend nghiệp vụ

Đã mở rộng backend để đáp ứng đầy đủ các luồng nghiệp vụ trọng yếu:

- Đơn thuốc:
  - Đóng/mở đơn thuốc (`OPEN`/`CLOSED`).
  - Liên kết chặt với hồ sơ khám.
- Y lệnh chích:
  - Tạo y lệnh.
  - Xác nhận thực hiện, lưu người thực hiện và thời điểm.
  - Hủy y lệnh chưa thực hiện.
- Kho thuốc:
  - Xuất kho thủ công theo lô.
  - Xuất kho tự động theo FEFO khi kê đơn hoặc thực hiện chích.
- Grooming:
  - Danh mục dịch vụ.
  - Phiếu grooming.
  - Dòng dịch vụ trong phiếu.
  - Trạng thái vận hành.
- Billing:
  - Lập hóa đơn từ khám.
  - Lập hóa đơn từ grooming.
  - Hóa đơn thủ công.
  - Thu tiền nhiều đợt.
  - Cập nhật trạng thái hóa đơn theo số tiền đã thu.
  - Hủy hóa đơn chưa thu tiền.

### 2.2 Frontend giao diện

- Chuyển hướng điều hướng chính sang sidebar trái để tránh menu ngang rớt dòng.
- Đồng bộ phong cách giao diện sáng, card-based, chữ tiếng Việt có dấu.
- Đồng bộ pagination 20 dòng + Back/Next cho nhiều màn danh sách.
- Thêm anchor theo section để khi phân trang, trình duyệt neo đúng vị trí bảng.

### 2.3 Search theo trường

Đã bổ sung lọc theo trường cho các module:

- Chi nhánh: tên, mã, điện thoại, địa chỉ.
- Khách hàng: tên, điện thoại, email, địa chỉ, chi nhánh.
- Thú cưng: tên, loài, giống, tên chủ, số điện thoại chủ, chi nhánh.
- Hồ sơ khám: mã hồ sơ, tên thú cưng, tên chủ, số điện thoại chủ, bác sĩ, trạng thái, loại khám, chi nhánh.
- Kho: tên mặt hàng, SKU, mã lô, loại giao dịch, ghi chú giao dịch.
- Grooming: tên/mã dịch vụ, trạng thái phiếu, tên thú cưng, tên khách.
- Hóa đơn: mã hóa đơn, tên khách, tên thú cưng, trạng thái.

## 3) Dữ liệu mẫu đã thêm

Đã mở rộng seed dữ liệu lớn và idempotent:

- Chi nhánh: 3 chi nhánh hoạt động.
- Bác sĩ: thêm đầy đủ danh sách người dùng yêu cầu:
  - Tấn Đạt
  - Trung Hiếu
  - Mai Thy
  - Đông Nhựt
  - Thu Hồng
  - Thanh Hà
  - Minh Đăng
  - Các Hữu
  - Thanh Phong
  - Thoại My
  - Mộng Thùy
- Khách hàng, thú cưng, kho/lô, hồ sơ khám, đơn thuốc, y lệnh chích, grooming, hóa đơn/thanh toán được seed với quy mô lớn để test thực chiến.

## 4) Chất lượng và kiểm thử

### 4.1 Bộ test tự động

Đã duy trì bộ test tích hợp chính:

- `tests/test_live_flows.py`

Các luồng kiểm thử gồm:

1. Kiểm tra seed bác sĩ đúng theo danh sách yêu cầu.
2. Luồng end-to-end nghiệp vụ:
   - tạo khách hàng/thú cưng
   - tạo hồ sơ khám
   - kê đơn FEFO
   - xử lý y lệnh chích
   - tạo phiếu grooming
   - lập hóa đơn
   - thu tiền đủ để hóa đơn về trạng thái `PAID`
3. Luồng ổn định billing theo vòng lặp tạo/thu tiền hóa đơn.

### 4.2 Kết quả test

Kết quả nhiều lần chạy:

- `pytest tests/test_live_flows.py` -> `3 passed`.
- Chạy lặp liên tiếp nhiều vòng vẫn ổn định.

### 4.3 Cảnh báo đang có

- Có cảnh báo deprecation liên quan `datetime.utcnow()` từ thư viện nền.
- Cảnh báo không làm fail test, nhưng cần đưa vào backlog hardening để chuẩn timezone-aware datetime.

## 5) Lỗi đã gặp và đã xử lý

### 5.1 Lỗi parse tham số phân trang

Triệu chứng:

- Khi URL có `q_branch_id=` rỗng, backend báo:
  - `int_parsing` không parse được chuỗi rỗng.

Nguyên nhân:

- Route khai báo `q_branch_id` kiểu integer trực tiếp.

Cách xử lý:

- Chuyển `q_branch_id` sang kiểu chuỗi.
- Parse an toàn bằng helper `_parse_optional_int`.
- Chuỗi rỗng được hiểu là không lọc.

Kết quả:

- URL có `q_branch_id=` không còn lỗi, trả `200` bình thường.

### 5.2 Trải nghiệm phân trang bị “văng về đầu trang”

Triệu chứng:

- Bấm Next/Back ở danh sách giữa trang, trình duyệt quay lên đầu.

Nguyên nhân:

- Điều hướng bằng query params đầy đủ nhưng không có anchor section.

Cách xử lý:

- Gắn id section cho từng bảng.
- Gắn fragment `#section-id` vào link phân trang tương ứng.

Kết quả:

- Bấm phân trang sẽ neo đúng khu vực danh sách đó.

## 6) Tệp và thành phần đã cập nhật

### 6.1 Mã nguồn backend

- `app/main.py`
- `app/models.py`
- `app/seed.py`
- `app/config.py`

### 6.2 Giao diện

- `app/templates/base.html`
- `app/templates/branches.html`
- `app/templates/customers.html`
- `app/templates/pets.html`
- `app/templates/encounters.html`
- `app/templates/inventory.html`
- `app/templates/grooming.html`
- `app/templates/billing.html`
- `app/templates/report.html`
- `app/templates/chatlog_full.html`
- `app/static/app.css`

### 6.3 Tài liệu và nhật ký

- `ROADMAP.md`
- `CHECKLIST.md`
- `PROJECT_LOG.md`
- `CHAT_LOG.md`
- `CHATLOG_FULL.md`
- `REPORT_FULL.md`

## 7) Trạng thái vận hành sau triển khai

Các lần triển khai đều tuân thủ quy tắc vận hành:

1. `docker compose up -d --build`
2. kiểm tra `GET /healthz`

Kết quả hiện tại:

- Docker build thành công.
- Dịch vụ chạy ổn định.
- `/healthz` trả `200`.

## 8) Quy tắc cập nhật báo cáo và chatlog về sau

Đã áp dụng nguyên tắc sau mỗi đợt code lớn:

- Cập nhật `CHATLOG_FULL.md` với toàn bộ nội dung trao đổi (không rút gọn).
- Cập nhật `REPORT_FULL.md` với toàn bộ báo cáo kỹ thuật, test, lỗi, cách xử lý (không rút gọn).
- Đồng thời cập nhật 4 tệp quản trị bắt buộc:
  - `PROJECT_LOG.md`
  - `CHAT_LOG.md`
  - `ROADMAP.md`
  - `CHECKLIST.md`

## 9) Định hướng tiếp theo (kiến trúc chuyên nghiệp hơn)

Mục tiêu trung hạn:

1. Tiến tới kiến trúc API-first + frontend hiện đại không full refresh.
2. Bổ sung audit log mức nghiệp vụ chi tiết hơn.
3. Tối ưu chỉ mục và truy vấn cho bộ lọc lớn.
4. Hoàn thiện runbook backup/restore đầy đủ.
5. Chuẩn hóa chuẩn thời gian timezone-aware để loại cảnh báo deprecation.

## 10) Báo cáo triển khai lớn: Phase 1, 2, 3 trong một đợt

### 10.1 Mục tiêu đợt này

Thực hiện đồng thời 3 phase theo yêu cầu:

1. Dựng nền API-first.
2. Hoàn thiện nhóm API nghiệp vụ cốt lõi cho CRUD/search/pagination.
3. Có giao diện V2 dùng API để trải nghiệm không full reload.

### 10.2 Hạng mục đã hoàn thành

#### Phase 1 - Foundation API-first

- Tạo package mới `backend_api/`.
- Tạo JWT auth cho API (`PyJWT`).
- Tạo dependency bảo mật và branch scope.
- Chuẩn response list theo dạng phân trang.

Tệp mới:

- `backend_api/__init__.py`
- `backend_api/security.py`
- `backend_api/deps.py`
- `backend_api/schemas.py`
- `backend_api/router.py`

#### Phase 2 - API nghiệp vụ cốt lõi

Đã triển khai endpoint `/api/v1` cho:

- Auth:
  - `POST /api/v1/auth/login`
- Branches:
  - `GET /api/v1/branches`
  - `POST /api/v1/branches`
  - `PUT /api/v1/branches/{id}`
  - `DELETE /api/v1/branches/{id}`
- Customers:
  - `GET /api/v1/customers` (filter theo trường + phân trang)
  - `POST /api/v1/customers`
  - `PUT /api/v1/customers/{id}`
  - `DELETE /api/v1/customers/{id}`
- Pets:
  - `GET /api/v1/pets` (filter theo trường + phân trang)
  - `POST /api/v1/pets`
  - `PUT /api/v1/pets/{id}`
  - `DELETE /api/v1/pets/{id}`
- Inventory items:
  - `GET /api/v1/inventory/items`
  - `POST /api/v1/inventory/items`
  - `PUT /api/v1/inventory/items/{id}`
  - `DELETE /api/v1/inventory/items/{id}`

#### Phase 3 - Frontend V2 không full reload

- Tạo trang `/v2` (Web Admin V2).
- Trang V2 dùng fetch API + JWT để:
  - đăng nhập API
  - lọc danh sách khách hàng
  - phân trang Back/Next chỉ đổi dữ liệu bảng (không reload toàn trang)

Tệp mới:

- `app/templates/v2.html`
- `app/static/v2.js`

### 10.3 Trang báo cáo và chatlog đầy đủ

- Tạo route:
  - `/report`
  - `/chatlog-full`
- Tạo template:
  - `app/templates/report.html`
  - `app/templates/chatlog_full.html`
- Tạo dữ liệu đầy đủ:
  - `REPORT_FULL.md`
  - `CHATLOG_FULL.md`
- Cập nhật menu để truy cập trực tiếp hai trang.

### 10.4 Tài liệu kiến trúc mới

Đã thêm:

- `docs/architecture.md`
- `docs/blueprint.md`
- `docs/testing-strategy.md`

### 10.5 Kết quả test chi tiết

Đã chạy:

1. `python3 -m compileall app backend_api tests`
2. `pytest tests/test_live_flows.py`
3. `pytest tests/test_api_v1.py`

Kết quả:

- Các suite test pass.
- Không có lỗi syntax/runtime blocking.

### 10.6 Vận hành sau khi code

- Đã chạy `docker compose up -d --build`.
- Đã kiểm tra `GET /healthz` trả `200`.

### 10.7 Ghi chú trung thực về phạm vi

- Đợt này đã hoàn thành nền API-first + nhóm API cốt lõi + frontend V2 mẫu vận hành thực.
- Chưa chuyển toàn bộ màn nghiệp vụ sang frontend V2 hoàn toàn.
- Bước tiếp theo là mở rộng API v1 cho encounters/grooming/billing và migrate toàn bộ UI sang V2.

## 11) Báo cáo bổ sung: mở rộng encounters API + ổn định query rỗng

### 11.1 Mục tiêu phiên bổ sung

Phiên này tập trung vào 3 mục tiêu kỹ thuật cụ thể:

1. Đẩy tiếp Phase 4 API-first bằng cách hoàn thiện API v1 cho hồ sơ khám (`encounters`).
2. Bịt lỗ hổng parse query rỗng `q_branch_id=` ở các endpoint API list để tránh lỗi runtime.
3. Mở rộng Web Admin V2 thêm một bảng nghiệp vụ mới (hồ sơ khám) theo đúng hướng không full reload.

### 11.2 Hạng mục backend đã triển khai

Đã thêm đầy đủ nhóm endpoint hồ sơ khám trong `backend_api/router.py`:

- `GET /api/v1/encounters`
  - hỗ trợ filter theo các trường: mã hồ sơ, tên thú cưng, tên chủ, SĐT chủ, tên bác sĩ, trạng thái, loại khám, chi nhánh
  - phân trang chuẩn `page/page_size/total/total_pages`
- `POST /api/v1/encounters`
- `PUT /api/v1/encounters/{encounter_id}`
- `DELETE /api/v1/encounters/{encounter_id}`

Đã bổ sung schema API mới trong `backend_api/schemas.py`:

- `EncounterCreate`
- `EncounterUpdate`
- `EncounterOut`

Đã bổ sung helper validate bác sĩ:

- kiểm tra tồn tại user bác sĩ
- kiểm tra vai trò hợp lệ (`DOCTOR` hoặc `ADMIN`)
- kiểm tra bác sĩ đúng chi nhánh (nếu bác sĩ có gán chi nhánh cụ thể)

### 11.3 Ổn định xử lý query `q_branch_id=` rỗng

Đã chuẩn hóa parse integer query bằng helper `_query_int` trong API layer.

Các endpoint đã áp dụng:

- `GET /api/v1/customers`
- `GET /api/v1/pets`
- `GET /api/v1/encounters`
- `GET /api/v1/inventory/items`

Kết quả: query kiểu `?q_branch_id=` không còn gây lỗi parse integer, hệ thống hiểu là không lọc chi nhánh.

### 11.4 Mở rộng Web Admin V2

Đã cập nhật:

- `app/templates/v2.html`
- `app/static/v2.js`

Tính năng mới:

- thêm bảng hiển thị hồ sơ khám lấy từ API v1
- thêm filter theo tên thú cưng và trạng thái hồ sơ
- thêm phân trang `Back/Next` cho bảng hồ sơ khám
- toàn bộ thao tác dữ liệu vẫn theo fetch API, không reload toàn trang

### 11.5 Kiểm thử và độ ổn định

Đã mở rộng `tests/test_api_v1.py` với kịch bản mới:

- tạo customer/pet tạm
- tạo hồ sơ khám qua API
- tìm kiếm hồ sơ khám theo marker
- cập nhật hồ sơ khám (đổi trạng thái)
- xóa hồ sơ khám
- kiểm tra regressions `q_branch_id=` rỗng trên 4 endpoint list

Kết quả test:

- `pytest tests/test_api_v1.py tests/test_live_flows.py` -> `6 passed`
- chạy lặp 3 vòng liên tiếp cùng bộ test đều pass

### 11.6 Vận hành sau code

- Đã chạy `docker compose up -d --build`
- Đã kiểm tra `GET /healthz` và nhận mã `200`

### 11.7 Trạng thái roadmap cập nhật

- Hoàn thành `Phase 4.1` (encounters API)
- Còn lại `Phase 4.2`: grooming + billing API đầy đủ

## 12) Báo cáo bổ sung: hoàn thiện Phase 4.2 grooming/billing API + CRUD V2 cơ bản

### 12.1 Mục tiêu phiên

Phiên này mở rộng tiếp ngay sau phase encounters, tập trung vào:

1. Hoàn thiện API v1 cho nhóm grooming.
2. Hoàn thiện API v1 cho nhóm billing.
3. Mở rộng Web Admin V2 từ dạng xem dữ liệu sang thao tác CRUD cơ bản.

### 12.2 Hạng mục grooming API đã hoàn thành

Đã triển khai trong `backend_api/router.py`:

- `GET /api/v1/grooming/services`
- `POST /api/v1/grooming/services`
- `PUT /api/v1/grooming/services/{service_id}`
- `DELETE /api/v1/grooming/services/{service_id}`
- `GET /api/v1/grooming/orders`
- `POST /api/v1/grooming/orders`
- `POST /api/v1/grooming/orders/{order_id}/items`
- `PUT /api/v1/grooming/orders/{order_id}/status`

Các rule nghiệp vụ chính đã giữ:

- giới hạn branch scope theo role
- chỉ cho thêm item khi phiếu grooming chưa kết thúc
- validate dịch vụ đúng chi nhánh
- cập nhật thời điểm `started_at/completed_at` theo trạng thái

### 12.3 Hạng mục billing API đã hoàn thành

Đã triển khai trong `backend_api/router.py`:

- `GET /api/v1/billing/invoices`
- `POST /api/v1/billing/invoices/manual`
- `POST /api/v1/billing/invoices/from-encounter`
- `POST /api/v1/billing/invoices/from-grooming`
- `POST /api/v1/billing/invoices/{invoice_id}/payments`
- `POST /api/v1/billing/invoices/{invoice_id}/cancel`

Các rule nghiệp vụ chính đã giữ:

- giới hạn role/branch
- chống lập hóa đơn trùng từ cùng encounter/grooming order (trừ hóa đơn đã cancel)
- recalculation tự động `subtotal/total_amount/paid_amount/status`
- chặn thu vượt số tiền còn lại
- chặn hủy hóa đơn đã có thu tiền

### 12.4 Cập nhật schema API

Đã mở rộng `backend_api/schemas.py` thêm các schema cho:

- grooming service
- grooming order
- invoice + payment
- payload tạo hóa đơn manual/from-encounter/from-grooming

### 12.5 Mở rộng Web Admin V2

Đã cập nhật:

- `app/templates/v2.html`
- `app/static/v2.js`

Tính năng bổ sung:

- form CRUD cơ bản cho khách hàng (thêm/sửa/xóa)
- form CRUD cơ bản cho hồ sơ khám (thêm/sửa trạng thái/xóa)
- click row để nạp dữ liệu vào form
- các thao tác đều gọi API, không reload toàn trang

### 12.6 Kiểm thử đã chạy

Đã mở rộng test API trong `tests/test_api_v1.py`:

- thêm kịch bản grooming + billing end-to-end:
  - tạo customer/pet
  - tạo dịch vụ grooming
  - tạo grooming order + item
  - cập nhật trạng thái `DONE`
  - lập hóa đơn từ grooming
  - thu tiền đủ và xác nhận trạng thái `PAID`

Kết quả:

- `pytest tests/test_api_v1.py tests/test_live_flows.py` -> `7 passed`
- chạy lặp 3 vòng liên tiếp cùng bộ test -> đều pass

### 12.7 Vận hành sau triển khai

- `docker compose up -d --build` thành công
- `GET /healthz` trả `200`

### 12.8 Trạng thái roadmap mới

- Phase 4.1: hoàn thành
- Phase 4.2: hoàn thành
- Bước tiếp theo hợp lý: Phase 5 migrate dần toàn bộ màn nghiệp vụ sang Web Admin V2

## 13) Báo cáo bổ sung: đẩy Phase 5 giao diện V2 cho grooming/billing

### 13.1 Mục tiêu

Sau khi hoàn tất API v1, mục tiêu phiên này là tăng độ sử dụng thực tế của Web Admin V2:

1. Đưa thêm module grooming vào V2.
2. Đưa thêm module billing vào V2.
3. Giữ nguyên nguyên tắc: thao tác qua API, không reload toàn trang.

### 13.2 Hạng mục giao diện đã triển khai

Đã mở rộng `app/templates/v2.html` thêm 2 khu nghiệp vụ lớn:

- Grooming API v1:
  - bảng dịch vụ grooming
  - bảng phiếu grooming
  - cụm nút thao tác tạo/sửa/xóa/cập nhật trạng thái
- Billing API v1:
  - bảng hóa đơn
  - thao tác thu tiền
  - thao tác hủy hóa đơn

### 13.3 Hạng mục JavaScript đã triển khai

Đã mở rộng `app/static/v2.js`:

- thêm state phân trang độc lập cho từng bảng mới
- thêm loader theo API cho:
  - grooming services
  - grooming orders
  - billing invoices
- thêm handler thao tác chính:
  - dịch vụ grooming: create/update/delete
  - phiếu grooming: create/add-item/update-status
  - hóa đơn: payment/cancel
- thêm click-row binding để nạp dữ liệu nhanh vào form
- thêm hydrate branch mặc định sau login API

### 13.4 Kiểm thử bổ sung

Đã mở rộng `tests/test_api_v1.py` với kịch bản:

- tạo manual invoice
- hủy manual invoice
- xác nhận trạng thái `CANCELLED`

Kết quả:

- `pytest tests/test_api_v1.py tests/test_live_flows.py` -> `8 passed`
- chạy lặp 3 vòng liên tiếp -> đều pass

### 13.5 Vận hành sau triển khai

- `docker compose up -d --build` thành công
- `GET /healthz` trả `200`

### 13.6 Trạng thái chuyển đổi V2

- Đã có CRUD cơ bản customers/encounters.
- Đã có màn vận hành grooming/billing cơ bản.
- Còn lại: hoàn thiện toàn bộ form nghiệp vụ chi tiết để có thể tắt dần SSR cũ.

## 14) Báo cáo bổ sung: tạo hóa đơn trực tiếp trên V2

### 14.1 Mục tiêu

Tăng khả năng vận hành thực tế của màn V2 billing, giảm phụ thuộc SSR:

1. Tạo hóa đơn manual trực tiếp trên V2.
2. Tạo hóa đơn từ encounter trực tiếp trên V2.
3. Tạo hóa đơn từ grooming order trực tiếp trên V2.

### 14.2 Hạng mục giao diện

Đã cập nhật `app/templates/v2.html` phần Billing API v1:

- thêm form tạo hóa đơn manual
- thêm form tạo hóa đơn từ encounter
- thêm form tạo hóa đơn từ grooming order
- giữ nguyên bảng hóa đơn và nút thu tiền/hủy hóa đơn

### 14.3 Hạng mục JavaScript

Đã cập nhật `app/static/v2.js`:

- thêm các hàm:
  - `createManualInvoice`
  - `createInvoiceFromEncounter`
  - `createInvoiceFromGrooming`
- bổ sung auto-fill dữ liệu giữa các bảng và form billing:
  - click khách hàng -> nạp `customer_id`
  - click hồ sơ khám -> nạp `encounter_id`, `pet_id`
  - click phiếu grooming -> nạp `grooming_order_id`, `customer_id`, `pet_id`
- đồng bộ `branch_id` mặc định cho billing khi đăng nhập API

### 14.4 Kiểm thử bổ sung

Đã mở rộng `tests/test_api_v1.py`:

- thêm case lập hóa đơn từ encounter
- thêm case thu vượt tổng tiền và xác nhận API trả `400`

Kết quả:

- `pytest tests/test_api_v1.py tests/test_live_flows.py` -> `9 passed`
- chạy lặp 3 vòng liên tiếp -> đều pass

### 14.5 Vận hành sau triển khai

- `docker compose up -d --build` thành công
- `GET /healthz` trả `200`

## 15) Báo cáo bổ sung: treatment API + treatment V2

### 15.1 Mục tiêu

Tiếp tục Phase 5 để đưa nhóm điều trị lên giao diện V2 thay vì phụ thuộc SSR:

1. Đơn thuốc theo encounter.
2. Y lệnh chích theo encounter.
3. Tệp đính kèm theo encounter.

### 15.2 Hạng mục API đã triển khai

Đã mở rộng `backend_api/router.py` thêm nhóm endpoint:

- Prescription:
  - `GET /api/v1/encounters/{id}/prescriptions/items`
  - `POST /api/v1/encounters/{id}/prescriptions/items`
  - `POST /api/v1/prescriptions/{id}/close`
  - `POST /api/v1/prescriptions/{id}/reopen`
- Injection:
  - `GET /api/v1/encounters/{id}/injections`
  - `POST /api/v1/encounters/{id}/injections`
  - `POST /api/v1/injections/{id}/perform`
  - `POST /api/v1/injections/{id}/cancel`
- Attachments:
  - `GET /api/v1/encounters/{id}/attachments`
  - `POST /api/v1/encounters/{id}/attachments` (multipart)
  - `DELETE /api/v1/attachments/{id}`

### 15.3 Schema mới

Đã bổ sung trong `backend_api/schemas.py`:

- `PrescriptionItemCreate`, `PrescriptionItemOut`
- `InjectionPlanCreate`, `InjectionPlanOut`
- `InjectionPerformPayload`, `InjectionCancelPayload`
- `AttachmentOut`

### 15.4 Hạng mục V2 đã triển khai

Đã cập nhật:

- `app/templates/v2.html`
- `app/static/v2.js`

Tính năng mới trên V2:

- thêm đơn thuốc theo `encounter_id`
- tạo/yêu cầu xử lý/hủy y lệnh chích
- tải tệp đính kèm lên encounter và xóa tệp
- xem danh sách đơn thuốc/y lệnh/tệp theo encounter
- auto-fill `encounter_id` khi click ở bảng hồ sơ khám

### 15.5 Kiểm thử bổ sung

Đã thêm test mới trong `tests/test_api_v1.py`:

- `test_api_v1_treatment_and_attachment_flow`
  - tạo customer/pet/encounter
  - tạo inventory item
  - thêm prescription item
  - tạo injection và perform
  - upload attachment và delete attachment

Kết quả:

- `pytest tests/test_api_v1.py tests/test_live_flows.py` -> `10 passed`
- chạy lặp 3 vòng liên tiếp -> đều pass

### 15.6 Vận hành sau triển khai

- `docker compose up -d --build` thành công
- `GET /healthz` trả `200`

## 16) Báo cáo bổ sung: inventory batches + txns trên V2

### 16.1 Mục tiêu

Hoàn thiện thêm một cụm nghiệp vụ trọng yếu của Phase 5:

1. Quản lý lô hàng tồn kho qua API-first.
2. Quản lý giao dịch xuất kho theo batch qua API-first.
3. Đưa thao tác kho lên Web Admin V2 không reload.

### 16.2 Hạng mục API đã triển khai

Đã mở rộng `backend_api/router.py` với các endpoint kho mới:

- `GET /api/v1/inventory/batches`
- `POST /api/v1/inventory/batches`
- `GET /api/v1/inventory/txns`
- `POST /api/v1/inventory/txns/issue`

Rule nghiệp vụ chính:

- nhập lô bắt buộc số lượng > 0
- nhập lô tự ghi `InventoryTxn` loại `IN`
- xuất kho theo lô kiểm tra tồn kho đủ
- xuất kho tự ghi `InventoryTxn` loại `OUT`
- giữ branch scope theo role

### 16.3 Schema mới

Đã bổ sung trong `backend_api/schemas.py`:

- `InventoryBatchCreate`, `InventoryBatchOut`
- `InventoryIssueCreate`, `InventoryTxnOut`

### 16.4 Hạng mục V2 đã triển khai

Đã mở rộng:

- `app/templates/v2.html`
- `app/static/v2.js`

Tính năng mới trên V2:

- nhập lô hàng theo `item_id`
- xem danh sách lô hàng có phân trang Back/Next
- xuất kho theo `batch_id`
- xem lịch sử giao dịch kho có phân trang Back/Next
- click lô để nạp nhanh `batch_id` cho thao tác xuất

### 16.5 Kiểm thử bổ sung

Đã thêm test mới trong `tests/test_api_v1.py`:

- `test_api_v1_inventory_batches_and_issue_flow`
  - tạo inventory item
  - nhập lô hàng
  - xác nhận list batches trả dữ liệu
  - xuất kho theo lô
  - xác nhận list txns có bản ghi `OUT`

Kết quả:

- `pytest tests/test_api_v1.py tests/test_live_flows.py` -> `11 passed`
- chạy lặp 3 vòng liên tiếp -> đều pass

### 16.6 Vận hành sau triển khai

- `docker compose up -d --build` thành công
- `GET /healthz` trả `200`

## 17) Báo cáo bổ sung: role guard cho Web Admin V2

### 17.1 Mục tiêu

Khi V2 đã chứa nhiều thao tác nghiệp vụ, cần giảm lỗi thao tác sai quyền ngay ở lớp giao diện:

1. Hiển thị rõ vai trò API hiện tại.
2. Disable các nút không phù hợp quyền.
3. Giữ phân quyền cứng ở backend như lớp bảo vệ cuối.

### 17.2 Hạng mục API

Đã bổ sung endpoint mới:

- `GET /api/v1/auth/me`

Tác dụng:

- trả thông tin user đang đăng nhập API (`id`, `role`, `branch_id`) để frontend V2 tự cấu hình quyền thao tác.

### 17.3 Hạng mục schema

Đã bổ sung `MeResponse` trong `backend_api/schemas.py`.

### 17.4 Hạng mục V2

Đã cập nhật:

- `app/templates/v2.html`
- `app/static/v2.js`

Tính năng mới:

- hiển thị badge vai trò API sau khi login.
- áp dụng role guard tại client:
  - nhóm thao tác hồ sơ khám + điều trị chỉ bật cho Doctor/Admin
  - nhóm thao tác kho + cấu hình dịch vụ grooming + thu/hủy hóa đơn bật cho Inventory/Admin
  - các thao tác còn lại được disable theo mapping quyền

Lưu ý kiến trúc:

- Guard frontend chỉ là lớp UX.
- Quyền thực thi thật vẫn do backend API kiểm tra bằng `require_roles` + `enforce_branch_scope`.

### 17.5 Kiểm thử bổ sung

Đã thêm test mới trong `tests/test_api_v1.py`:

- `test_api_v1_auth_me`

Kết quả:

- `pytest tests/test_api_v1.py tests/test_live_flows.py` -> `12 passed`
- chạy lặp 3 vòng liên tiếp -> đều pass

### 17.6 Vận hành sau triển khai

- `docker compose up -d --build` thành công
- `GET /healthz` trả `200`

## 18) Báo cáo bổ sung: cờ cấu hình chuyển SSR -> V2 theo module

### 18.1 Mục tiêu

Chuẩn bị cho bước tắt SSR an toàn theo từng module, tránh chuyển đổi đột ngột:

1. Cho phép bật/tắt legacy page theo module.
2. Giữ tương thích ngược mặc định.
3. Ưu tiên điều hướng người dùng sang V2.

### 18.2 Hạng mục cấu hình

Đã bổ sung trong `app/config.py`:

- `v2_preferred_nav`
- `legacy_inventory_enabled`
- `legacy_grooming_enabled`
- `legacy_billing_enabled`

Đã bổ sung vào `.env.example` các biến môi trường tương ứng.

### 18.3 Hạng mục giao diện điều hướng

Đã cập nhật `app/templates/base.html`:

- link sidebar cho kho/grooming/billing sẽ ưu tiên trỏ sang `v2` khi `V2_PREFERRED_NAV=1`.
- vẫn có thể quay về link SSR cũ nếu tắt cờ này.

### 18.4 Hạng mục route legacy

Đã cập nhật `app/main.py` các route SSR:

- `/inventory`
- `/grooming`
- `/billing`

Hành vi mới:

- nếu cờ legacy module = `0`, route sẽ redirect sang section tương ứng trong `/v2`.
- nếu cờ legacy module = `1`, route hoạt động như cũ.

### 18.5 Trạng thái an toàn triển khai

- Mặc định các cờ legacy đều bật (`=1`), nên không phá vỡ hành vi hiện tại.
- Có thể rollout theo module bằng cách đổi biến môi trường khi sẵn sàng.

### 18.6 Kiểm thử và vận hành

- `pytest tests/test_api_v1.py tests/test_live_flows.py` -> `12 passed`
- chạy lặp 3 vòng liên tiếp -> đều pass
- `docker compose up -d --build` thành công
- `GET /healthz` trả `200`

## 19) Hotfix regression theme sáng sau đợt tăng tương phản theme tối

### 19.1 Bối cảnh

- Sau khi tăng tương phản cho `Aster` và `Darkblue`, người dùng xác nhận 2 theme sáng `Pinky` và `Light Green` bị đổi nền textbox ngoài phạm vi yêu cầu.

### 19.2 Nguyên nhân

- Refactor token hóa đã thay đổi biến field dùng chung (`--field-bg`) cho cả nhóm theme sáng và tối.

### 19.3 Cách xử lý

- Rollback có chọn lọc, chỉ cho 2 theme sáng:
  - `html[data-theme="pinky"] --field-bg: #ffffff`
  - `html[data-theme="light-green"] --field-bg: #ffffff`
- Không thay đổi phần cải tiến tương phản của `Aster`/`Darkblue`.

### 19.4 Kết quả

- `Pinky` và `Light Green` quay về giao diện textbox đã duyệt trước đó.
- `Aster` và `Darkblue` vẫn giữ độ tương phản cao, không còn nền trắng lệch tông.
- Vận hành:
  - `docker compose up -d --build` thành công.
  - `GET /healthz` trả `200`.
