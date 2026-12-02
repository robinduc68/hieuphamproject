"""
Migration 0016 – 4 trang chính sách ở chân trang + câu "Chính sách đổi trả" trong FAQ

- site_settings key 'policy_pages' = {slug: {title, content(HTML)}} cho
  /chinh-sach-bao-mat, -doi-tra, -thanh-toan, -van-chuyen. Admin sửa trong
  "Nội dung web" → "Trang chính sách". Nội dung ban đầu ở 0016_policy_pages.json
  (bản sao của frontend/src/data/policyPages.json — dự phòng phía frontend).
- FAQ: câu trả lời "Chính sách đổi trả như thế nào?" cho khớp tab "Giao hàng &
  Đổi trả" ở trang sản phẩm. Chỉ thay khi câu trả lời vẫn đúng như bản cũ —
  admin đã sửa khác thì giữ nguyên bản của admin.
"""
import json
from pathlib import Path

POLICY_PAGES = json.loads(Path(__file__).with_suffix(".json").read_text(encoding="utf-8"))

FAQ_QUESTION = "Chính sách đổi trả như thế nào?"
FAQ_OLD_ANSWERS = {
    "Hà Hoạt Silk hỗ trợ đổi trả trong vòng 3 ngày kể từ ngày nhận hàng với điều kiện sản phẩm chưa qua sử dụng, còn nguyên tag và bao bì. Riêng sản phẩm may theo số đo cá nhân sẽ không áp dụng đổi trả, ngoại trừ trường hợp lỗi từ phía nhà sản xuất.",
    "Hà Hoạt Silk hỗ trợ đổi trả trong vòng 7 ngày kể từ ngày nhận hàng với điều kiện sản phẩm chưa qua sử dụng, còn nguyên tag và bao bì. Riêng sản phẩm may theo số đo cá nhân sẽ không áp dụng đổi trả, ngoại trừ trường hợp lỗi từ phía nhà sản xuất.",
}
FAQ_NEW_ANSWER = (
    "Hà Hoạt Silk hỗ trợ đổi trả trong vòng 3 ngày kể từ khi nhận hàng đối với sản phẩm giao sai màu "
    "so với đơn đặt hàng, bị lỗi dệt hoặc lỗi màu từ nhà sản xuất. Sản phẩm cần còn nguyên vẹn, chưa giặt, "
    "chưa qua sử dụng, còn đầy đủ tem mác và bao bì; phí vận chuyển đổi trả do shop chịu. Riêng sản phẩm "
    "may theo số đo cá nhân không áp dụng đổi trả, ngoại trừ trường hợp lỗi từ phía nhà sản xuất. "
    "Chi tiết xem tại trang Chính sách đổi trả."
)


def upgrade(db):
    db.execute_sql(
        "INSERT INTO site_settings (key, value) VALUES (%s, %s) ON CONFLICT (key) DO NOTHING",
        ("policy_pages", json.dumps(POLICY_PAGES, ensure_ascii=False)),
    )

    row = db.execute_sql("SELECT value FROM site_settings WHERE key = %s", ("faq_page",)).fetchone()
    if not row:
        return
    try:
        faq = json.loads(row[0])
    except (TypeError, json.JSONDecodeError):
        return
    changed = False
    for item in faq.get("items", []):
        if item.get("question", "").strip() == FAQ_QUESTION and item.get("answer", "").strip() in FAQ_OLD_ANSWERS:
            item["answer"] = FAQ_NEW_ANSWER
            changed = True
    if changed:
        db.execute_sql(
            "UPDATE site_settings SET value = %s WHERE key = %s",
            (json.dumps(faq, ensure_ascii=False), "faq_page"),
        )


def downgrade(db):
    db.execute_sql("DELETE FROM site_settings WHERE key = %s", ("policy_pages",))
