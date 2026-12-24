# Attribution — النسب والتراخيص

هذا الملف يُولَّد آلياً بواسطة `scripts/build_attribution.py`. لا تحرّره يدوياً.

## 1. صور خارجية قابلة للنشر (Openverse / Wikimedia Commons بتراخيص حرة)

كل صورة توضيحية مرشحة لعنصر في الكتاب؛ الهوية النباتية لم تُعتمد تصنيفياً من مختص. أبقِ النسبة والترخيص مع أي إعادة استخدام.

| العنصر | الملف | المؤلف | الترخيص | المصدر (صفحة الملف) |
|---|---|---|---|---|
| black_seed | `data/images/external/black_seed.jpg` | Roger Culos | CC BY-SA 3.0 (https://creativecommons.org/licenses/by-sa/3.0) | https://commons.wikimedia.org/wiki/File:Nigella_sativa_MHNT.BOT.2015.34.22.jpg |
| fenugreek | `data/images/external/fenugreek.jpg` | Yercaud-elango | CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/) | https://commons.wikimedia.org/w/index.php?curid=72263646 |
| garlic | `data/images/external/garlic.jpg` | Ermell | CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0) | https://commons.wikimedia.org/wiki/File:Knoblauch_(Allium_sativum)-20200621-RM-085344.jpg |
| ginger | `data/images/external/ginger.jpg` | Emőke Dénes | CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/) | https://commons.wikimedia.org/w/index.php?curid=66726901 |
| henna | `data/images/external/henna.jpg` | Rajasekhar1961 | CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/) | https://commons.wikimedia.org/w/index.php?curid=197002311 |
| miswak | `data/images/external/miswak.jpg` | Krzysztof Ziarnek, Kenraiz | CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0) | https://commons.wikimedia.org/wiki/File:Salvadora_persica_kz08.jpg |
| senna | `data/images/external/senna.jpg` | Vengolis | CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0) | https://commons.wikimedia.org/wiki/File:Senna_sp_00978.jpg |

## 2. صور الطبعة (محلية — غير منشورة)

عدد الصور/القطع المحلية: **61** (صور فوتوغرافية لصفحات الطبعة ومرشحات زخرفية). حقوقها غير محسومة، لذلك `publication_status != publishable` ومستبعدة من `data/exports/public/` وGit.

## 3. أدوات ومصادر خارجية مستخدمة

| المعرّف | المصدر | الترخيص | الرابط |
|---|---|---|---|
| src-nuqta-model-card | Nuqta-Arabic-OCR 0.8B — model card and benchmarks (HuggingFace) | Apache-2.0 | https://huggingface.co/SalahALHaismawi/Nuqta-Arabic-OCR-0.8B |
| src-nuqta-paper | Nuqta OCR: Open Vision-Language Models for Arabic Document OCR with Faithful Diacritics (Tashkeel) | see paper | https://arxiv.org/abs/2612.03484 |
| src-nuqta-gguf | Nuqta-Arabic-OCR 0.8B GGUF (llama.cpp build, Q8_0 + mmproj f16) | Apache-2.0 | https://huggingface.co/SalahALHaismawi/Nuqta-Arabic-OCR-0.8B-GGUF |
| src-kitab-bench | KITAB-Bench: A Comprehensive Multi-Domain Benchmark for Arabic OCR and Document Understanding | see repository | https://github.com/mbzuai-oryx/KITAB-Bench |
| src-llama-cpp | llama.cpp release b13682 (Windows CUDA 12.4 binaries) | MIT | https://github.com/ggml-org/llama.cpp/releases/tag/b13682 |
| src-tesseract-tessdata | tessdata_best ara.traineddata (Tesseract 5.4) | Apache-2.0 | https://github.com/tesseract-ocr/tessdata_best |
| src-paddleocr-arabic | arabic_PP-OCRv5_mobile_rec / PaddleOCR Arabic | Apache-2.0 | https://huggingface.co/PaddlePaddle/arabic_PP-OCRv5_mobile_rec |
| src-opencode-docs | OpenCode documentation — Agents & Skills (V2) | see site | https://opencode.ai/docs/agents |
| src-wikimedia-commons | Wikimedia Commons API (image search, license metadata) | per-file (recorded in images table) | https://commons.wikimedia.org/w/api.php |

## 4. نص الكتاب

«الطب النبوي» لابن قيم الجوزية (ت 751هـ) في الملك العام. النسخة المصورة المستخدمة طبعة حديثة حقوق مقدمتها وحواشيها وصورها غير محسومة (راجع `LICENSE-DATA` و`data/release_policy.json`).
