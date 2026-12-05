# LSB Steganography App

A small web app that hides a text message inside an image and extracts it again, using **1-bit or 2-bit LSB (least significant bit) steganography**. It runs in your browser through [Gradio](https://www.gradio.app/).

Developed with Şevval Naz Özkaraca and Sıla Özer as a team project for the COM0418 Image Processing course at Istanbul Kültür University.

> **Note:** The app interface (buttons and messages) is in Turkish. The two tabs are *Encode (Mesaj Gizle)* to hide a message and *Decode (Mesajı Çöz)* to read it back.

## What it does

- **Encode:** upload a cover image, type a message, choose 1-bit or 2-bit, and download the result as a PNG.
- **Decode:** upload that PNG, choose the same method, and read the hidden message.
- Checks that the message fits in the image and tells you the capacity, the PSNR (a measure of how much the image changed), and how many values were modified.
- After encoding, it reopens the saved PNG and confirms the message can be recovered exactly.

## How it works

The message is converted to UTF-8 bytes, a 32-bit length header is added, and the bits are written into the lowest bit (1-bit mode) or the two lowest bits (2-bit mode) of each red, green and blue value, row by row. The decoder reads the same bits back, reads the length header, and rebuilds the text.

Capacity is about `3 × width × height × k / 8` bytes minus a 4-byte header, where `k` is 1 or 2. A 512 × 512 image holds roughly 98 KB in 1-bit mode and 196 KB in 2-bit mode.

## Run it on your computer

You do not need to know Python. Follow these steps once.

### 1. Install Python (skip if you already have it)

1. Download Python from [python.org/downloads](https://www.python.org/downloads/).
2. Run the installer. **On Windows, tick "Add Python to PATH"** at the bottom of the first screen, then click *Install Now*.

To check, open a terminal (Windows: press the Windows key, type `cmd`, press Enter) and run `python --version`. If it prints a version number, you are ready. On Windows, if `python` is not recognized, try `py --version` and use `py` instead of `python` below. On macOS or Linux, use `python3`.

### 2. Get the code

On this page, click the green **Code** button, then **Download ZIP**. Right-click the downloaded file and choose *Extract All* (or double-click it on macOS). You will get a folder containing `lsb_stego_app.py` and `requirements.txt`.

### 3. Open a terminal in that folder

- **Windows:** open the folder, click the address bar at the top, type `cmd`, and press Enter.
- **macOS:** right-click the folder and choose *New Terminal at Folder*.

### 4. Install the requirements

```
pip install -r requirements.txt
```

### 5. Start the app

```
python lsb_stego_app.py
```

After a few seconds, the terminal shows a line like `Running on local URL: http://127.0.0.1:7860`. Open that address in your browser. The app is now running.

To stop it, go back to the terminal and press `Ctrl + C`.

## Run it without installing anything (Google Colab)

1. Go to [colab.research.google.com](https://colab.research.google.com) and create a new notebook.
2. Upload `lsb_stego_app.py` using the folder icon on the left.
3. Run this in a cell:

```
!pip install -q gradio
!python lsb_stego_app.py --share
```

4. Open the public link that appears in the output. It works while the notebook is running and stops afterwards.

## How to use it

**Hide a message**
1. Open the *Encode (Mesaj Gizle)* tab.
2. Upload a photo and type your message.
3. Choose **1-bit** or **2-bit**.
4. Click *Encode* and download the PNG it creates.

**Read a message**
1. Open the *Decode (Mesajı Çöz)* tab.
2. Upload the PNG you downloaded.
3. Choose **the same method** you used to encode.
4. Click *Decode*.

## Things to know

- **Use the downloaded PNG itself.** A screenshot, a photo of the screen, or a re-saved JPEG will lose the hidden message, because the message lives in the exact pixel values.
- **Choose the same method to decode.** A 1-bit message cannot be read in 2-bit mode, and the other way round.
- **Empty messages are not accepted** in the app.
- This is a learning project. It does not encrypt the message and is not meant for real security.

## What we found

In our study on 32 images, 1-bit and 2-bit embedding recovered every message exactly when the image was not processed afterwards. At a 50 KiB message, 1-bit gave a PSNR of 64.17 dB and 2-bit gave 60.44 dB. 2-bit offers about twice the capacity, but changes pixel values more. After JPEG compression, resizing, screenshots, noise or filtering, the message was recovered exactly in only 19 of 232 test cases. Looking identical to the eye does not mean the hidden message survives.

## Requirements

Python 3.9 or newer, with `gradio`, `numpy` and `pillow` (installed by `requirements.txt`).
