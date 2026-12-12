import base64
import os
import smtplib
from email.message import EmailMessage
from flask import Flask, jsonify, request, send_from_directory

app = Flask(__name__, static_folder=".", static_url_path="")

# სოფის მიმღები მეილი
RECIPIENT_EMAIL = "sofiamaisuradze13@gmail.com"

# Gmail SMTP პარამეტრები (Render.com-ზე Environment Variables-ში ჩაწერე):
# SENDER_GMAIL = შენი გამგზავნი Gmail მისამართი
# SENDER_APP_PASSWORD = Google Account-ის 16-ნიშნა App Password
SENDER_GMAIL = os.environ.get("SENDER_GMAIL", "")
SENDER_APP_PASSWORD = os.environ.get("SENDER_APP_PASSWORD", "")


@app.route("/")
def serve_index():
    return send_from_directory(".", "index.html")


def decode_data_url(data_url: str) -> bytes:
    if not data_url or "," not in data_url:
        return b""
    _, b64_part = data_url.split(",", 1)
    return base64.b64decode(b64_part)


@app.route("/api/send-card", methods=["POST"])
def send_card():
    data = request.get_json(silent=True) or {}
    sender_name = (data.get("senderName") or "ჯგუფელი").strip()
    message_text = (data.get("messageText") or "").strip()
    sofi_view_url = (data.get("sofiViewUrl") or "").strip()
    card_b64 = data.get("cardImageBase64", "")
    drawing_b64 = data.get("drawingImageBase64", "")

    if not SENDER_GMAIL or not SENDER_APP_PASSWORD:
        return jsonify({
            "ok": False,
            "error": "SMTP credentials (SENDER_GMAIL / SENDER_APP_PASSWORD) not set"
        }), 500

    msg = EmailMessage()
    msg["Subject"] = f"💜 დაბადების დღის მისალოცი ბარათი სოფის — {sender_name}"
    msg["From"] = SENDER_GMAIL
    msg["To"] = RECIPIENT_EMAIL

    plain_body = (
        f"გილოცავ დაბადების დღეს, სოფი! 💜\n\n"
        f"გამგზავნი: {sender_name}\n\n"
        f"მილოცვა:\n{message_text}\n\n"
        f"გახსენი სოფის ინტერაქტიული ხედი (თამაშითა და ბარათით):\n{sofi_view_url}\n"
    )
    msg.set_content(plain_body)

    # HTML ვერსია მეილში პირდაპირ სოფის ხედის ღილაკითა და ბარათის ჩვენებით
    html_body = f"""
    <div style="font-family: sans-serif; background: #120726; color: #f3e8ff; padding: 28px; border-radius: 20px; max-width: 600px; margin: auto;">
        <h2 style="color: #f0abfc; text-align: center;">💜 გილოცავ დაბადების დღეს, სოფი! 💜</h2>
        <p style="font-size: 15px; line-height: 1.6; background: #1e0b3b; padding: 16px; border-radius: 14px;">
            {message_text}
        </p>
        <p style="font-weight: bold; color: #e879f9;">გამგზავნი: {sender_name}</p>
        <div style="text-align: center; margin: 24px 0;">
            <a href="{sofi_view_url}" style="background: linear-gradient(90deg, #9333ea, #db2777); color: #ffffff; padding: 14px 26px; text-decoration: none; border-radius: 999px; font-weight: bold; display: inline-block;">
                🎁 გახსენი სოფის ინტერაქტიული ხედი და ითამაშე!
            </a>
        </div>
        <p style="font-size: 12px; color: #c4b5fd; text-align: center;">
            მისალოცი ბარათი და საჩუქრად დახატული ნახატი ასევე მიმაგრებულია ამ წერილზე (PNG).
        </p>
    </div>
    """
    msg.add_alternative(html_body, subtype="html")

    card_bytes = decode_data_url(card_b64)
    if card_bytes:
        msg.add_attachment(card_bytes, maintype="image", subtype="png", filename="sofi-card.png")

    drawing_bytes = decode_data_url(drawing_b64)
    if drawing_bytes:
        msg.add_attachment(drawing_bytes, maintype="image", subtype="png", filename="sofi-drawing.png")

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
            smtp.login(SENDER_GMAIL, SENDER_APP_PASSWORD)
            smtp.send_message(msg)
        return jsonify({"ok": True})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)