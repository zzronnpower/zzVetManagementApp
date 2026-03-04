# CHIẾN LƯỢC TEST

## Mục tiêu chất lượng

- Đảm bảo nghiệp vụ cũ không regress.
- Đảm bảo API v1 mới hoạt động ổn định.

## Nhóm test

1. Live flow test cũ: `tests/test_live_flows.py`
2. API v1 mới: `tests/test_api_v1.py`
3. Smoke route UI:
   - `/report`
   - `/chatlog-full`
   - `/v2`

## Quy trình

1. Compile: `python3 -m compileall app backend_api tests`
2. Run: `pytest tests/test_live_flows.py tests/test_api_v1.py`
3. Loop regression: chạy lại nhiều vòng.
4. Rebuild Docker + health check.
