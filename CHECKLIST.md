# CHECKLIST

## Giai đoạn 0 - Nền tảng

- [x] Tạo bộ tài liệu quản trị và quy tắc dự án
- [x] Dựng Docker stack và chạy container
- [x] Triển khai FastAPI app + DB bootstrap
- [x] Thêm đăng nhập session + phân quyền vai trò
- [x] Tạo dashboard khởi đầu

## Giai đoạn 1 - Nghiệp vụ khám cốt lõi

- [x] CRUD khách hàng
- [x] CRUD chó/mèo
- [x] CRUD hồ sơ khám
- [x] Đính kèm nhiều tệp + ghi chú
- [x] Giới hạn dữ liệu theo chi nhánh

## Giai đoạn 2 - Kho + Thuốc + Y lệnh

- [x] Danh mục mặt hàng + lô tồn kho
- [x] Giao dịch nhập/xuất kho
- [x] Kê đơn thuốc theo hồ sơ khám
- [x] Lên lịch y lệnh chích
- [x] Đóng/mở đơn thuốc theo vòng đời nghiệp vụ
- [x] Xác nhận đã chích (người thực hiện, thời điểm)
- [x] Tối ưu xuất kho theo lô gần hết hạn (FEFO)

## Giai đoạn 3 - SPA/Grooming

- [x] Danh mục dịch vụ
- [x] Lệnh grooming và bảng trạng thái
- [x] Dashboard SPA/Grooming theo chi nhánh

## Giai đoạn 4 - Thanh toán

- [x] Hóa đơn và thanh toán tiền mặt
- [x] Giao diện mở rộng cho QR/POS

## Kiểm thử vòng lặp

- [x] Viết bộ kiểm thử tích hợp end-to-end cho Giai đoạn 2, 3, 4
- [x] Chạy lặp bộ test 3 vòng liên tiếp và xác nhận ổn định

## Tối ưu trải nghiệm danh sách dài

- [x] Phân trang kho theo lô: 20 dòng/trang, có `Back/Next`
- [x] Phân trang lịch sử giao dịch kho: 20 dòng/trang, có `Back/Next`
- [x] Phân trang danh sách chi nhánh: 20 dòng/trang, có `Back/Next`
- [x] Phân trang danh sách khách hàng: 20 dòng/trang, có `Back/Next`
- [x] Phân trang danh sách thú cưng: 20 dòng/trang, có `Back/Next`
- [x] Phân trang danh sách hồ sơ khám: 20 dòng/trang, có `Back/Next`
- [x] Phân trang danh mục dịch vụ grooming: 20 dòng/trang, có `Back/Next`
- [x] Phân trang danh sách phiếu grooming: 20 dòng/trang, có `Back/Next`
- [x] Phân trang danh sách hóa đơn: 20 dòng/trang, có `Back/Next`

## CRUD + tìm kiếm theo trường

- [x] Chi nhánh: thêm/sửa/xóa + tìm theo tên/mã/SĐT/địa chỉ
- [x] Khách hàng: thêm/sửa/xóa + tìm theo tên/SĐT/email/địa chỉ/chi nhánh
- [x] Chó mèo: thêm/sửa/xóa + tìm theo tên/loài/giống/chủ nuôi/SĐT chủ nuôi
- [x] Hồ sơ khám: thêm/sửa/xóa + tìm theo mã hồ sơ/tên thú/chủ nuôi/SĐT/bác sĩ/trạng thái
- [x] Kho thuốc: thêm/sửa/xóa mặt hàng + tìm theo tên/SKU/lô/loại giao dịch/ghi chú
- [x] Grooming: thêm/sửa/xóa dịch vụ + tìm theo dịch vụ/trạng thái/tên thú/tên khách
- [x] Hóa đơn: tìm theo mã hóa đơn/tên khách/tên thú/trạng thái + hủy hóa đơn chưa thu tiền

## Hotfix ổn định phân trang

- [x] Sửa lỗi `int_parsing` khi `q_branch_id` rỗng ở khách hàng
- [x] Sửa lỗi `int_parsing` khi `q_branch_id` rỗng ở thú cưng
- [x] Sửa lỗi `int_parsing` khi `q_branch_id` rỗng ở hồ sơ khám
- [x] Neo phân trang `#section` ở kho (mặt hàng/lô/giao dịch) để không văng về đầu trang
- [x] Neo phân trang `#section` ở branches/customers/pets/encounters/grooming/billing

## Báo cáo và nhật ký đầy đủ

- [x] Tạo trang `/report` hiển thị báo cáo đầy đủ từ `REPORT_FULL.md`
- [x] Tạo trang `/chatlog-full` hiển thị chatlog đầy đủ từ `CHATLOG_FULL.md`
- [x] Cập nhật quy tắc trong `AGENTS.md` bắt buộc duy trì hai tệp đầy đủ sau mỗi đợt code

## Rewrite kiến trúc API-first (đợt lớn)

- [x] Tạo package `backend_api/` theo hướng module hóa
- [x] Tạo JWT auth cho API v1
- [x] Dựng API v1 cho branches/customers/pets/inventory-items
- [x] Mở rộng API v1 cho encounters (CRUD + search + pagination)
- [x] Mở rộng API v1 cho grooming services/orders (CRUD + search + pagination)
- [x] Mở rộng API v1 cho billing invoices/payments (list + tạo hóa đơn + thu tiền + hủy)
- [x] Viết test cho API v1 (`tests/test_api_v1.py`)
- [x] Dựng trang `Web Admin V2` dùng fetch API không full reload
- [x] Mở rộng API v1 cho grooming/billing đầy đủ
- [x] Mở rộng Web Admin V2 CRUD cơ bản cho customers/encounters
- [x] Mở rộng Web Admin V2 cho grooming services/orders và billing invoices (list + thao tác chính)
- [x] Bổ sung test API manual invoice + cancel
- [x] Mở rộng Web Admin V2 tạo hóa đơn (manual / từ encounter / từ grooming)
- [x] Bổ sung test API chặn thu vượt (`overpay`) cho billing invoice
- [x] Mở rộng API v1 cho treatment (prescription items + injections + attachments)
- [x] Mở rộng Web Admin V2 điều trị (đơn thuốc/y lệnh/tệp đính kèm) không reload
- [x] Bổ sung test API luồng treatment + attachment upload/delete
- [x] Mở rộng API v1 cho kho lô hàng/giao dịch nhập xuất (batches + txns)
- [x] Mở rộng Web Admin V2 kho (nhập lô/xuất kho + phân trang danh sách)
- [x] Bổ sung test API luồng nhập lô/xuất kho
- [x] Bổ sung endpoint `/api/v1/auth/me` cho V2 nhận diện vai trò
- [x] Áp dụng role guard trên Web Admin V2 (disable thao tác theo quyền)
- [x] Bổ sung test API endpoint `auth/me`
- [x] Bổ sung cờ cấu hình điều hướng V2/SSR theo module
- [x] Cập nhật sidebar ưu tiên V2 theo cờ cấu hình
- [x] Cập nhật route SSR legacy có thể redirect sang V2 theo cờ
- [ ] Migrate toàn bộ màn nghiệp vụ sang Web Admin V2

## Giai đoạn 5 - Củng cố

- [ ] Nhật ký audit
- [ ] Chỉ mục và tối ưu hiệu năng
- [ ] Tài liệu sao lưu/khôi phục

## Chuẩn hóa ngôn ngữ và giao diện

- [x] Thiết lập quy tắc "100% tiếng Việt có dấu" trong `AGENTS.md`
- [x] Chuẩn hóa tài liệu chính sang tiếng Việt có dấu

## Theme toàn hệ thống (đợt mới)

- [x] Tạo `app/static/theme.js` cho VetManagement
- [x] Giữ `Default` là theme cũ hiện tại của VetManagement
- [x] Thêm `Darkblue` (bản đổi tên từ Boktoshi Default)
- [x] Thêm `Aster` theme
- [x] Thêm `Pinky` và `Light Green`
- [x] Gắn script theme vào `app/templates/base.html` để áp dụng toàn app
- [x] Chỉnh thứ tự dropdown theme theo chuẩn Boktoshi (`Default`, `Aster`, `Pinky`, `Light Green`, `Darkblue`)
- [x] Sửa tương phản cho `Aster`/`Darkblue` (loại bỏ nền trắng hard-code, tăng độ rõ chữ)
- [x] Rollback nền textbox `Pinky`/`Light Green` về trạng thái ban đầu đã duyệt
- [x] Chạy lại Docker và xác nhận `GET /healthz` trả 200
- [x] Chuẩn hóa toàn bộ thông điệp hiển thị trong ứng dụng sang tiếng Việt có dấu
- [x] Nâng cấp layout theo bộ tham chiếu trong thư mục `Resourse`
- [x] Tinh chỉnh giao diện theo hướng Digitail (inspired)

## Vận hành sau mỗi phiên code

- [x] Thiết lập quy tắc tự chạy lại Docker sau mỗi lần code trong `AGENTS.md`
- [x] Build lại Docker và kiểm tra `/healthz` sau khi hoàn tất phiên
