# ROADMAP

Trạng thái: ĐANG THỰC HIỆN (Giai đoạn 0, 1, 2, 3, 4 đã hoàn tất; đang hướng tới Giai đoạn 5)

## Nguyên tắc xuyên suốt

- Chuẩn hóa 100% tiếng Việt có dấu ở phần hiển thị và tài liệu.
- Duy trì kiến trúc mở rộng cho đa chi nhánh, truy vết dữ liệu và kiểm soát quyền.
- Thiết kế giao diện theo hướng "clinic SaaS" hiện đại, nhất quán toàn hệ thống.

## Giai đoạn 0 - Nền tảng (hoàn tất)

- [x] Cấu trúc dự án + Docker stack (`web` + `postgres`)
- [x] Khởi tạo FastAPI app
- [x] Mô hình dữ liệu và seed bootstrap
- [x] Đăng nhập session + mô hình quyền vai trò
- [x] Trang web khởi đầu (dashboard + CRUD lõi)

## Giai đoạn 1 - Nghiệp vụ khám bệnh cốt lõi (hoàn tất)

- [x] Quản lý khách hàng và chó/mèo
- [x] Hồ sơ khám bệnh theo luồng SOAP-lite
- [x] Tải tệp đính kèm (10MB, ghi chú theo từng tệp)
- [x] Lọc dữ liệu theo chi nhánh

## Giai đoạn 2 - Kho + Thuốc + Y lệnh (hoàn tất)

- [x] Danh mục kho + lô hàng + giao dịch nhập/xuất
- [x] Dòng kê đơn và kế hoạch chích theo hồ sơ khám
- [x] Liên kết sử dụng thuốc với hồ sơ khám
- [x] Hoàn thiện vòng đời đơn thuốc (`OPEN`/`CLOSED`) và lịch sử thao tác
- [x] Hoàn thiện nghiệp vụ xác nhận đã chích (người thực hiện, thời điểm)
- [x] Tối ưu quy tắc xuất kho theo lô gần hết hạn (FEFO)

## Giai đoạn 3 - SPA/Grooming (hoàn tất)

- [x] Danh mục dịch vụ SPA/Grooming
- [x] Lệnh dịch vụ và bảng trạng thái vận hành
- [x] Dashboard vận hành SPA theo chi nhánh

## Giai đoạn 4 - Thanh toán (hoàn tất)

- [x] Quy trình thanh toán tiền mặt
- [x] Hóa đơn từ dịch vụ khám và dịch vụ SPA
- [x] Điểm mở rộng cho nhà cung cấp QR/POS

## Giai đoạn 5 - Củng cố hệ thống

- [ ] Nhật ký audit và chính sách kiểm soát
- [ ] Tối ưu hiệu năng và chỉ mục truy vấn
- [ ] Quy trình sao lưu/khôi phục
- [x] Hoàn thiện CRUD + tìm kiếm theo trường + phân trang 20 dòng cho các module chính

## Chuyển đổi kiến trúc mới (API-first)

- [x] Phase 1: Dựng nền API v1 với JWT + phân quyền theo chi nhánh
- [x] Phase 2: Hoàn thiện API CRUD/search/pagination cho modules cốt lõi (branches/customers/pets/inventory-items)
- [x] Phase 3: Dựng Web Admin V2 dùng API (không full reload cho bảng dữ liệu)
- [x] Phase 4.1: Mở rộng API v1 cho encounters đầy đủ
- [x] Phase 4.2: Mở rộng API v1 cho grooming/billing đầy đủ
- [ ] Phase 5: Cắt dần khỏi SSR cũ và chuyển toàn bộ sang Web Admin V2
  - [x] 5.1: CRUD cơ bản customers/encounters trên V2
  - [x] 5.2: Màn grooming/billing cơ bản trên V2 (list + thao tác chính)
  - [x] 5.2b: Tạo hóa đơn trên V2 (manual / từ encounter / từ grooming)
  - [x] 5.2c: Điều trị trên V2 (đơn thuốc, y lệnh chích, tệp đính kèm)
  - [x] 5.2d: Kho trên V2 (lô hàng, giao dịch nhập/xuất)
  - [x] 5.2e: Guard theo vai trò trên V2 (UI disable theo quyền API)
  - [x] 5.2f: Cờ cấu hình chuyển hướng SSR -> V2 theo module
  - [ ] 5.3: Hoàn thiện đầy đủ toàn bộ form nghiệp vụ và loại bỏ phụ thuộc SSR

## Lộ trình giao diện (song song)

- [x] Chuẩn hóa design tokens (màu, bo góc, đổ bóng, spacing)
- [x] Nâng cấp `base.html`, `dashboard.html`, `encounters.html`, `inventory.html` theo style trong thư mục `Resourse`
- [x] Đảm bảo responsive tốt trên desktop và mobile
- [x] Tinh chỉnh phong cách theo hướng Digitail (inspired, không sao chép trực tiếp)
- [x] Phân trang danh sách kho theo từng khối 20 dòng với nút `Back/Next`
- [x] Thiết kế lại điều hướng theo sidebar trái để tránh rớt dòng menu ngang
- [x] Sửa lỗi phân trang với tham số lọc rỗng (`q_branch_id=`) cho các màn danh sách chính
- [x] Tạo trang `Report` và `Chatlog đầy đủ` có thể truy cập trực tiếp từ menu
- [x] Neo phân trang theo section cho các màn danh sách chính để tránh văng về đầu trang
- [x] Bổ sung hệ theme toàn cục (Default cũ + Darkblue + Aster + Pinky + Light Green)

## Lộ trình theme hệ thống (mới)

- [x] Giữ nguyên theme mặc định hiện hữu của VetManagement
- [x] Bổ sung theme `Darkblue` (mapping từ theme Default của Boktoshi)
- [x] Bổ sung theme `Aster` theo phong cách ASTER dark
- [x] Bổ sung theme `Pinky` và `Light Green` từ bộ Boktoshi
- [x] Tích hợp theme switcher vào `base.html` để áp dụng toàn bộ màn hình
- [x] Tinh chỉnh thứ tự hiển thị theme dock theo chuẩn Boktoshi (Default, Aster, Pinky, Light Green, Darkblue)
- [x] Khử hard-code nền sáng và tăng tương phản chữ cho 2 theme tối (`Aster`, `Darkblue`)
- [x] Rollback riêng textbox của `Pinky`/`Light Green` về trạng thái đã duyệt, không ảnh hưởng fix theme tối

## Hạng mục hoãn

- Import Excel (để giai đoạn sau)
