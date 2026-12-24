# أدوات محلية (غير مرفوعة إلى Git)

هذه المجلدات يحتاجها إعادةُ توليد OCR من PDF فقط؛ **المخرجات الجاهزة في `data/` لا تحتاجها**.

| الأداة | المسار | الحجم التقريبي | الترخيص | كيف أُعدّت |
|---|---|---|---|---|
| llama.cpp b13682 (Windows x64 CUDA 12.4) | `tools/llama.cpp/` | ~550MB | MIT | `https://github.com/ggml-org/llama.cpp/releases/tag/b13682` — `llama-b13682-bin-win-cuda-12.4-x64.zip` + `cudart-llama-bin-win-cuda-12.4-x64.zip` |
| Nuqta-Arabic-OCR 0.8B GGUF Q8_0 | `tools/models/nuqta/nuqta-ocr-0.8b-Q8_0.gguf` | 873MB | Apache-2.0 | `https://huggingface.co/SalahALHaismawi/Nuqta-Arabic-OCR-0.8B-GGUF` |
| Nuqta vision projector | `tools/models/nuqta/nuqta-ocr-0.8b-mmproj-f16.gguf` | 205MB | Apache-2.0 | نفس المستودع |
| Tesseract 5.4 (بديل مُقيَّم) | `C:\Program Files\Tesseract-OCR\tesseract.exe` | — | Apache-2.0 | مثبت على الجهاز؛ `ara.traineddata` (tessdata_best) في `tools/tessdata/` |
| PaddleOCR 2.10 / PaddlePaddle 3.0 (بديل مُقيَّم) | `tools/venv312/` | ~1GB | Apache-2.0 | بيئة Python 3.12 منفصلة |

## تشغيل خادم Nuqta يدوياً
```powershell
tools\llama.cpp\llama-server.exe -m tools\models\nuqta\nuqta-ocr-0.8b-Q8_0.gguf `
  --mmproj tools\models\nuqta\nuqta-ocr-0.8b-mmproj-f16.gguf `
  -c 32768 --parallel 4 --image-max-tokens 4096 --temp 0 -ngl 99 --port 8091
```
أو دعه لـ `python -m pmkb ocr` (يبدأ الخادم ويوقفه تلقائياً).

## سحب الملفات من جديد
```powershell
# llama.cpp
Invoke-WebRequest "https://github.com/ggml-org/llama.cpp/releases/download/b13682/llama-b13682-bin-win-cuda-12.4-x64.zip" -OutFile llama.zip
Invoke-WebRequest "https://github.com/ggml-org/llama.cpp/releases/download/b13682/cudart-llama-bin-win-cuda-12.4-x64.zip" -OutFile cudart.zip
# Nuqta GGUF
Invoke-WebRequest "https://huggingface.co/SalahALHaismawi/Nuqta-Arabic-OCR-0.8B-GGUF/resolve/main/nuqta-ocr-0.8b-Q8_0.gguf" -OutFile nuqta-ocr-0.8b-Q8_0.gguf
Invoke-WebRequest "https://huggingface.co/SalahALHaismawi/Nuqta-Arabic-OCR-0.8B-GGUF/resolve/main/nuqta-ocr-0.8b-mmproj-f16.gguf" -OutFile nuqta-ocr-0.8b-mmproj-f16.gguf
```
لجهاز بلا GPU: احذف/صفّر `ocr.nuqta.gpu_layers` في `config/pipeline/pipeline.json` (سيعمل على CPU أبطأ) أو استخدم `--engine tesseract` (جودة أقل).

> هذه المجلدات في `.gitignore` ولا تُرفع إلى GitHub. راجع `THIRD_PARTY_NOTICES.md`.
