"""
COM0418 Image Processing – LSB Steganography Encoder / Decoder
Phase 1 notebook'taki 1-bit / 2-bit LSB algoritmasını kullanan arayüz.

Çalıştırma:
    pip install gradio numpy pillow
    python lsb_stego_app.py
Colab'da:
    !pip install -q gradio
    !python lsb_stego_app.py --share
"""
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image
import gradio as gr

# ---------------------------------------------------------------------------
# Algoritma (Phase 1 notebook ile birebir aynı)
# ---------------------------------------------------------------------------
HEADER_BITS = 32


def bytes_to_bits(data_bytes):
    return np.unpackbits(np.frombuffer(data_bytes, dtype=np.uint8))


def bits_to_bytes(bits):
    bits = np.asarray(bits, dtype=np.uint8)
    if len(bits) % 8:
        raise ValueError("Bit count must be divisible by 8.")
    return np.packbits(bits).tobytes()


def capacity_bytes(image, bits_per_channel=1):
    if bits_per_channel not in (1, 2):
        raise ValueError("bits_per_channel must be 1 or 2.")
    return max(0, (image.size * bits_per_channel - HEADER_BITS) // 8)


def embed_message(image, message, bits_per_channel=1):
    if bits_per_channel not in (1, 2):
        raise ValueError("Use 1-bit or 2-bit LSB.")
    if image.dtype != np.uint8 or image.ndim != 3 or image.shape[2] != 3:
        raise ValueError("Expected an RGB uint8 image.")
    payload = message.encode("utf-8")
    if len(payload) > capacity_bytes(image, bits_per_channel):
        raise ValueError("Message exceeds image capacity.")
    stream = np.concatenate([
        bytes_to_bits(len(payload).to_bytes(4, "big")),
        bytes_to_bits(payload),
    ])
    group = bits_per_channel
    stream = np.pad(stream, (0, (-len(stream)) % group))
    chunks = stream.reshape(-1, group)
    weights = 2 ** np.arange(group - 1, -1, -1)
    values = chunks @ weights
    flat = image.reshape(-1).copy()
    mask = (1 << group) - 1
    flat[:len(values)] = (flat[:len(values)] & (255 ^ mask)) | values.astype(np.uint8)
    return flat.reshape(image.shape)


def extract_message(stego_image, bits_per_channel=1):
    if bits_per_channel not in (1, 2):
        raise ValueError("Use 1-bit or 2-bit LSB.")
    if stego_image.dtype != np.uint8 or stego_image.ndim != 3 or stego_image.shape[2] != 3:
        raise ValueError("Expected an RGB uint8 image.")
    flat = stego_image.reshape(-1)
    mask = (1 << bits_per_channel) - 1
    values = flat & mask
    shifts = np.arange(bits_per_channel - 1, -1, -1)
    bits = ((values[:, None] >> shifts) & 1).astype(np.uint8).reshape(-1)
    length = int.from_bytes(bits_to_bytes(bits[:HEADER_BITS]), "big")
    end = HEADER_BITS + length * 8
    if end > len(bits):
        raise ValueError("Invalid or corrupted embedded message header.")
    try:
        return bits_to_bytes(bits[HEADER_BITS:end]).decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("Extracted payload is not valid UTF-8; data may be corrupted.") from exc


# ---------------------------------------------------------------------------
# Yardımcılar
# ---------------------------------------------------------------------------
def load_rgb(path):
    """Her formatı (PNG/JPG/RGBA/gri) RGB uint8 diziye çevirir."""
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.uint8)


def method_to_k(method):
    return 1 if method.startswith("1") else 2


def psnr(a, b):
    mse = np.mean((a.astype(np.float64) - b.astype(np.float64)) ** 2)
    return float("inf") if mse == 0 else 10 * np.log10(255 ** 2 / mse)


# ---------------------------------------------------------------------------
# Arayüz fonksiyonları
# ---------------------------------------------------------------------------
def encode_ui(cover_path, message, method):
    if cover_path is None:
        raise gr.Error("Önce bir fotoğraf yükleyin.")
    if not message:
        raise gr.Error("Gizlenecek mesajı yazın.")
    k = method_to_k(method)
    cover = load_rgb(cover_path)
    cap = capacity_bytes(cover, k)
    size = len(message.encode("utf-8"))
    if size > cap:
        raise gr.Error(f"Mesaj çok uzun: {size} bayt, bu fotoğrafın {k}-bit kapasitesi {cap} bayt.")

    stego = embed_message(cover, message, k)

    # Mutlaka PNG (kayıpsız) kaydedilir; JPEG LSB bitlerini bozar.
    out_dir = Path(tempfile.mkdtemp())
    out_path = out_dir / f"{Path(cover_path).stem}_stego_{k}bit.png"
    Image.fromarray(stego).save(out_path, format="PNG")

    # Kendi kendine doğrulama: kaydedilen PNG'den geri okunabiliyor mu?
    assert extract_message(load_rgb(out_path), k) == message

    info = (
        f"✅ Mesaj {k}-bit LSB ile gizlendi.\n"
        f"Mesaj boyutu: {size} bayt / kapasite: {cap:,} bayt "
        f"(%{100 * size / cap:.2f})\n"
        f"PSNR: {psnr(cover, stego):.2f} dB\n"
        f"Değişen kanal değeri: {int(np.count_nonzero(cover != stego)):,}\n"
        f"⚠️ Dosyayı PNG olarak indirin; WhatsApp/Instagram gibi yerlerden "
        f"gönderilirse sıkıştırılır ve mesaj bozulur."
    )
    return stego, str(out_path), info


def decode_ui(stego_path, method):
    if stego_path is None:
        raise gr.Error("Mesaj gizlenmiş PNG dosyasını yükleyin.")
    k = method_to_k(method)
    try:
        message = extract_message(load_rgb(stego_path), k)
    except ValueError:
        raise gr.Error(
            f"{k}-bit ile mesaj bulunamadı. Diğer yöntemi deneyin ya da dosyanın "
            f"sıkıştırılmamış orijinal PNG olduğundan emin olun."
        )
    return message


def capacity_ui(cover_path):
    if cover_path is None:
        return ""
    img = load_rgb(cover_path)
    return (f"Boyut: {img.shape[1]}×{img.shape[0]} | "
            f"1-bit kapasite: {capacity_bytes(img, 1):,} bayt | "
            f"2-bit kapasite: {capacity_bytes(img, 2):,} bayt")


METHODS = ["1-bit LSB", "2-bit LSB"]

with gr.Blocks(title="LSB Steganografi") as demo:
    gr.Markdown(
        "# 🔐 LSB Steganografi – Encoder / Decoder\n"
        "COM0418 Image Processing · 1-bit ve 2-bit LSB ile fotoğrafa mesaj gizleme"
    )

    with gr.Tab("Encode (Mesaj Gizle)"):
        with gr.Row():
            with gr.Column():
                cover_in = gr.Image(label="Fotoğrafınızı yükleyin", type="filepath")
                cap_info = gr.Markdown()
                msg_in = gr.Textbox(label="Gizlenecek mesaj", lines=4)
                method_enc = gr.Radio(METHODS, value=METHODS[0], label="Yöntem")
                enc_btn = gr.Button("Encode", variant="primary")
            with gr.Column():
                stego_preview = gr.Image(label="Stego görüntü (önizleme)", interactive=False)
                stego_file = gr.File(label="Stego PNG'yi indir")
                enc_info = gr.Textbox(label="Sonuç", lines=6)
        cover_in.change(capacity_ui, cover_in, cap_info)
        enc_btn.click(encode_ui, [cover_in, msg_in, method_enc],
                      [stego_preview, stego_file, enc_info])

    with gr.Tab("Decode (Mesajı Çöz)"):
        with gr.Row():
            with gr.Column():
                # gr.File: dosya hiç yeniden kodlanmadan, byte byte okunur
                stego_in = gr.File(label="Stego PNG dosyasını yükleyin",
                                   file_types=[".png", ".bmp", ".tif", ".tiff"],
                                   type="filepath")
                method_dec = gr.Radio(METHODS, value=METHODS[0], label="Yöntem")
                dec_btn = gr.Button("Decode", variant="primary")
            with gr.Column():
                msg_out = gr.Textbox(label="Çözülen mesaj", lines=6)
        dec_btn.click(decode_ui, [stego_in, method_dec], msg_out)


if __name__ == "__main__":
    demo.launch(share="--share" in sys.argv)
