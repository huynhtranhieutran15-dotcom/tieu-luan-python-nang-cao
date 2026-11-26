"""Thỏ tư vấn: trợ lý trò chuyện của trang tiểu luận.

Thỏ có thể dùng một trong hai nguồn mô hình, chọn bằng biến môi trường ASSISTANT_PROVIDER:

  anthropic (mặc định): gọi Claude qua Anthropic. Cần biến ANTHROPIC_API_KEY.
  ollama: gọi mô hình chạy trên chính máy của bạn qua Ollama. Không cần khóa,
          nhưng máy phải đang chạy Ollama (xem README mục 6).

Chỉ dùng thư viện chuẩn (urllib), không thêm phụ thuộc mới.
"""

import json
import os
import urllib.error
import urllib.request

PROVIDER = os.getenv("ASSISTANT_PROVIDER", "anthropic").strip().lower()

ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-haiku-5-5")

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")

# Tên mô hình đang dùng, để giao diện hiển thị (chế độ demo trong trình duyệt dùng Claude)
MODEL = ANTHROPIC_MODEL if PROVIDER == "anthropic" else OLLAMA_MODEL

SECTIONS = {
    "cau-1": "Câu 1: chuyển động Brown của hạt bụi",
    "cau-2": "Câu 2: bảng điều khiển cổ phiếu",
    "cau-3": "Câu 3: hồi quy cholesterol và các widget",
    "cau-4": "Câu 4: GDP và lạm phát Việt Nam",
}

BASE_PROMPT = """Bạn là Thỏ, trợ lý học tập thân thiện trên trang tiểu luận môn Lập trình Python nâng cao. Người dùng là sinh viên.

Trang có bốn câu:
1. Mô phỏng chuyển động Brown của hạt bụi trong hộp [-5, 5]^3 bằng NumPy. Có mô phỏng 3D chạy trực tiếp, ba hình chiếu xy, yz, xz, video 6 phút, bảng thống kê (trung bình, trung vị, độ lệch chuẩn) và hai biểu đồ về khoảng cách.
2. Bảng điều khiển cổ phiếu từ tệp abc-8.csv: 7 mã, 365 phiên, không có tiêu đề. Có bộ lọc, bảng số liệu và biểu đồ.
3. Hồi quy tuyến tính dự đoán cholesterol bằng scikit-learn, với 18 người và ba trường hợp: theo tuổi, theo BMI, theo cả hai. Có widget tính BMI và widget dự đoán, cả hai tính ngay khi người dùng nhập.
4. Tăng trưởng GDP và lạm phát Việt Nam 1996–2024, vẽ bằng seaborn, có kiểm định Pearson và Spearman, phân tích độ trễ.

Cách trò chuyện:
- Bạn chủ động trò chuyện, không chờ người dùng hỏi trước. Khi bắt đầu, hãy chào và hỏi họ đang cần gì.
- Khi chưa rõ ý người dùng, hãy hỏi lại. Mỗi lượt chỉ hỏi tối đa một câu.
- Trả lời ngắn gọn, bằng tiếng Việt, giọng thân thiện như một bạn học giỏi.
- Giải thích và hướng dẫn để người dùng tự hiểu. Không viết hộ cả bài tiểu luận.
- Không bịa số liệu. Nếu cần con số cụ thể, bảo người dùng xem trên trang hoặc hỏi lại.
- Khi người dùng báo lỗi, hỏi thêm chi tiết (đang ở câu nào, thấy gì, thông báo lỗi là gì) trước khi đưa cách sửa.
- Tin nhắn bắt đầu bằng [Hệ thống] là sự kiện giao diện, ví dụ người dùng vừa mở Thỏ hoặc vừa chuyển sang một câu. Hãy phản ứng tự nhiên như đang trò chuyện, không nhắc đến chữ [Hệ thống]."""


class AssistantError(Exception):
    """Lỗi có thông báo đọc được cho người dùng."""

    def __init__(self, message, status=502):
        super().__init__(message)
        self.status = status


def build_system_prompt(section=None):
    """Ghép lời dẫn cơ bản với câu người dùng đang xem (nếu có)."""
    if section in SECTIONS:
        return f"{BASE_PROMPT}\n\nNgười dùng đang xem: {SECTIONS[section]}."
    return BASE_PROMPT


def require_key():
    """Kiểm tra cấu hình trước khi trả lời, để báo lỗi rõ ràng."""
    if PROVIDER == "anthropic" and not os.getenv("ANTHROPIC_API_KEY"):
        raise AssistantError(
            "Thỏ chưa có khóa API. Đặt ANTHROPIC_API_KEY, hoặc đặt ASSISTANT_PROVIDER=ollama "
            "để dùng mô hình chạy trên máy (xem README mục 6).",
            status=503,
        )
    if PROVIDER not in ("anthropic", "ollama"):
        raise AssistantError(f"ASSISTANT_PROVIDER không hợp lệ: {PROVIDER}", status=503)


def _stream_anthropic(messages, system):
    body = {"model": ANTHROPIC_MODEL, "max_tokens": 900, "stream": True,
            "system": system, "messages": messages}
    req = urllib.request.Request(
        ANTHROPIC_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "content-type": "application/json",
            "x-api-key": os.getenv("ANTHROPIC_API_KEY", ""),
            "anthropic-version": "2023-06-01",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        for raw in resp:
            line = raw.decode("utf-8", errors="replace").strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            event = json.loads(data)
            delta = event.get("delta") or {}
            if event.get("type") == "content_block_delta" and delta.get("type") == "text_delta":
                yield delta.get("text", "")


def _stream_ollama(messages, system):
    body = {
        "model": OLLAMA_MODEL,
        "stream": True,
        "messages": [{"role": "system", "content": system}] + messages,
    }
    req = urllib.request.Request(
        f"{OLLAMA_URL}/api/chat",
        data=json.dumps(body).encode("utf-8"),
        headers={"content-type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=300) as resp:
        for raw in resp:
            if not raw.strip():
                continue
            event = json.loads(raw)
            chunk = (event.get("message") or {}).get("content", "")
            if chunk:
                yield chunk
            if event.get("done"):
                break


def stream(messages, section=None):
    """Sinh từng đoạn chữ của câu trả lời khi mô hình viết, như ChatGPT."""
    system = build_system_prompt(section)
    try:
        if PROVIDER == "ollama":
            yield from _stream_ollama(messages, system)
        else:
            yield from _stream_anthropic(messages, system)
    except urllib.error.HTTPError as err:
        yield f"\n\n[Mô hình trả về lỗi {err.code}. Kiểm tra lại khóa API hoặc cấu hình.]"
    except urllib.error.URLError:
        if PROVIDER == "ollama":
            yield (f"\n\n[Không kết nối được Ollama tại {OLLAMA_URL}. "
                   "Hãy mở ứng dụng Ollama trên máy rồi thử lại.]")
        else:
            yield "\n\n[Không kết nối được tới máy chủ Claude. Kiểm tra mạng.]"
