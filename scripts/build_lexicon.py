#!/usr/bin/env python3
"""Builds config/taxonomy/lexicon.json from a curated, versioned table.

The lexicon is a seed dictionary used for entity recognition and knowledge-card
generation. Scientific names are *candidate identifications* curated by the
project team; `scientific_name_status` records how firm each identification is:

  commonly_identified     : widely accepted classical-to-modern plant identification
  genus_level             : only the genus (or broader group) is reasonably certain
  uncertain               : several candidate plants are possible; do not treat as resolved

Nothing in this file is presented as verified against an external taxonomic
database unless `verification.external_source` is filled later.
"""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "config" / "taxonomy" / "lexicon.json"

# (id, name_ar, type, category, aliases (|-separated), scientific_name, sci_status, note)
E = [
    # ------------------------------------------------------------------ plants
    ("black_seed", "الحبة السوداء", "plant", "medicinal_herbs", "حبة البركة|الشونيز|شونيز|كمون أسود|الحبة السوداء", "Nigella sativa", "commonly_identified", "تعددت أسماؤها في كتب الطب القديم؛ الشونيز اسم فارسي شائع لها."),
    ("fenugreek", "الحلبة", "plant", "medicinal_herbs", "الحلبة|حلبة|بزر الحلبة", "Trigonella foenum-graecum", "commonly_identified", ""),
    ("senna", "السنا", "plant", "medicinal_herbs", "السنا|السنامكي|سنامكي|السنا المكي", "Senna alexandrina", "commonly_identified", "يُعرف أيضاً بالسنامكي؛ يشمل الجنس أنواعاً عدة."),
    ("miswak", "السواك", "plant", "medicinal_herbs", "السواك|المسواك|أراك|عصا الأراك|عود الأراك", "Salvadora persica", "commonly_identified", "السواك في النص هو عود الأراك غالباً؛ الاسم العلمي يخص الأراك."),
    ("henna", "الحناء", "plant", "medicinal_herbs", "الحناء|حناء|الحناء", "Lawsonia inermis", "commonly_identified", ""),
    ("ginger", "الزنجبيل", "plant", "medicinal_herbs", "الزنجبيل|زنجبيل", "Zingiber officinale", "commonly_identified", ""),
    ("garlic", "الثوم", "plant", "medicinal_herbs", "الثوم|ثوم", "Allium sativum", "commonly_identified", ""),
    ("onion", "البصل", "plant", "medicinal_herbs", "البصل|بصل", "Allium cepa", "commonly_identified", ""),
    ("costus", "القسط", "plant", "medicinal_herbs", "القسط|الكست|قسط بحري|قسط هندي|الكست البحري|قسط وكست", "Saussurea costus", "commonly_identified", "القسط أنواع (بحري/هندي)؛ التعيين العلمي المذكور للقسط الهندي الشائع."),
    ("aloe", "الصبر", "plant", "medicinal_herbs", "الصبر|الصبار|العود الصبر|الألوة", "Aloe spp.", "genus_level", "«الصبر» في النص قد يعني نبات الصبار/or الصبر بمعنى الاحتمال؛ يحتاج السياق للتمييز."),
    ("colocynth", "الحنظل", "plant", "medicinal_herbs", "الحنظل|حنظل|الحدج", "Citrullus colocynthis", "commonly_identified", "نبات سام؛ التحذيرات المتعلقة به مهمة."),
    ("wormwood", "الشيح", "plant", "medicinal_herbs", "الشيح|شيح|الأفسنتين", "Artemisia spp.", "genus_level", ""),
    ("saffron", "الزعفران", "plant", "aromatic_plants", "الزعفران|زعفران", "Crocus sativus", "commonly_identified", ""),
    ("rose", "الورد", "plant", "aromatic_plants", "الورد|ورد|الورد الطائفي", "Rosa spp.", "genus_level", ""),
    ("camphor", "الكافور", "plant", "aromatic_plants", "الكافور|كافور", "Cinnamomum camphora", "commonly_identified", "الكافور مادة بلورية عطرية تُستخرج من شجر الكافور."),
    ("clove", "القرنفل", "plant", "aromatic_plants", "القرنفل|قرنفل", "Syzygium aromaticum", "commonly_identified", ""),
    ("mint", "النعناع", "plant", "aromatic_plants", "النعناع|نعناع", "Mentha spp.", "genus_level", ""),
    ("marjoram", "المرزنجوش", "plant", "aromatic_plants", "المرزنجوش|مرزنجوش|المردقوش", "Origanum majorana", "commonly_identified", ""),
    ("basil", "الريحان", "plant", "aromatic_plants", "الريحان|ريحان|الحبق", "Ocimum spp.", "genus_level", ""),
    ("chicory", "الهندبا", "plant", "medicinal_herbs", "الهندبا|هندبا|الهندباء|هندباء|الهندب", "Cichorium intybus", "commonly_identified", ""),
    ("narcissus", "النرجس", "plant", "aromatic_plants", "النرجس|نرجس", "Narcissus spp.", "genus_level", ""),
    ("idhkhir", "الإذخر", "plant", "aromatic_plants", "الإذخر|إذخر|الأذخر", "Cymbopogon spp.", "genus_level", "نبات عشبي عطري يُشبه الإذخر في الجزيرة العربية."),
    ("wars", "الورس", "plant", "medicinal_herbs", "الورس|ورس", "Flemingia grahamiana", "commonly_identified", "نبات صبغي أصفر يُستعمل في الطب القديم."),
    ("wasma", "الوسمة", "plant", "medicinal_herbs", "الوسمة|وسمة|الوسمة", "Indigofera tinctoria", "commonly_identified", "تُستعمل صبغاً؛ التعيين العلمي شائع ويُحتمل Isatis tinctoria."),
    ("katam", "الكتم", "plant", "medicinal_herbs", "الكتم|كتم", "", "uncertain", "نبات صبغي لم يُحسم تعيينه العلمي؛ لا يُنسب إلى نوع محدد."),
    ("shabram", "الشبرم", "plant", "medicinal_herbs", "الشبرم|شبرم", "Euphorbia spp.", "uncertain", "نبات مسهل قوي/سام؛ التعيين العلمي غير محسوم."),
    ("anzarot", "العنزروت", "plant", "medicinal_herbs", "العنزروت|عنزروت|الأنزروت", "Astragalus sarcocolla", "commonly_identified", ""),
    ("myrrh", "المر", "plant", "medicinal_herbs", "المر|صمغ المر", "Commiphora spp.", "genus_level", "التمييز بين «المُرّ» (صمغ المر) و«المَرء» (الشخص) و«المرّ» (الطعم) يحتاج سياقاً؛ لا تُطابق إلا قرائن الصمغ/الدهن الطبي."),
    ("asafoetida", "الحلتيت", "plant", "medicinal_herbs", "الحلتيت|حلتيت|الأنجذان", "Ferula spp.", "genus_level", ""),
    ("harmal", "الحرمل", "plant", "medicinal_herbs", "الحرمل|حرمل|السذاب البري", "Peganum harmala", "commonly_identified", "نبات سام عند سوء الاستعمال."),
    ("safflower", "العصفر", "plant", "medicinal_herbs", "العصفر|عصفر", "Carthamus tinctorius", "commonly_identified", ""),
    ("lupin", "الترمس", "plant", "medicinal_herbs", "الترمس|ترمس", "Lupinus spp.", "genus_level", ""),
    ("mustard", "الخردل", "plant", "condiments_spices", "الخردل|خردل|بزر الخردل", "Sinapis/Brassica spp.", "genus_level", ""),
    ("flax", "الكتان", "plant", "medicinal_herbs", "الكتان|كتان|بزر الكتان|زيت الكتان", "Linum usitatissimum", "commonly_identified", ""),
    ("black_myrobalan", "الأهليلج", "plant", "medicinal_herbs", "الأهليلج|اهليلج|الهليلج|هليلج|الكابلي", "Terminalia chebula", "commonly_identified", ""),
    ("terminalia", "البليلة", "plant", "medicinal_herbs", "البليلة|بليلة", "", "uncertain", ""),

    # --------------------------------------------------------- trees & fruits
    ("date_palm", "النخل", "plant", "trees_plants_parts", "النخل|نخل|النخلة|شجر النخل|نخيل", "Phoenix dactylifera", "commonly_identified", ""),
    ("date_fruit", "التمر", "food", "fruits", "التمر|تمر|تمور", "Phoenix dactylifera", "commonly_identified", ""),
    ("ajwa", "العجوة", "food", "fruits", "العجوة|عجوة|عجوة المدينة", "Phoenix dactylifera (Ajwa cultivar)", "commonly_identified", "صنف من تمر المدينة المنورة."),
    ("rutab", "الرطب", "food", "fruits", "الرطب|رطب", "Phoenix dactylifera", "commonly_identified", "التمر الطري الناضج."),
    ("khalal", "البلح", "food", "fruits", "البلح|بلح", "Phoenix dactylifera", "commonly_identified", "التمر في طور الخلال."),
    ("bisr", "البسر", "food", "fruits", "البسر|بسر", "Phoenix dactylifera", "commonly_identified", "التمر قبل نضجه."),
    ("palm_pollen", "الطلع", "plant", "trees_plants_parts", "الطلع|طلع|طلع النخل|لقاح النخل", "Phoenix dactylifera", "commonly_identified", ""),
    ("faghiyah", "الفاغية", "plant", "trees_plants_parts", "الفاغية|فاغية|فاغية النخل", "Phoenix dactylifera", "commonly_identified", "زهر النخل/طلعه عند بعض أهل اللغة."),
    ("jammar", "الجمار", "food", "vegetables", "الجمار|جمار|جذل النخل", "Phoenix dactylifera", "commonly_identified", "قلب النخلة."),
    ("fig", "التين", "plant", "fruits", "التين|تين", "Ficus carica", "commonly_identified", ""),
    ("olive", "الزيتون", "plant", "fruits", "الزيتون|زيتون", "Olea europaea", "commonly_identified", ""),
    ("olive_oil", "زيت الزيتون", "oil", "plant_oils", "زيت الزيتون|زيت زيتون|دهن الزيتون", "Olea europaea", "commonly_identified", ""),    ("pomegranate", "الرمان", "food", "fruits", "الرمان|رمان", "Punica granatum", "commonly_identified", ""),
    ("quince", "السفرجل", "food", "fruits", "السفرجل|سفرجل", "Cydonia oblonga", "commonly_identified", ""),
    ("grape", "العنب", "food", "fruits", "العنب|عنب|الكرم|الكرم", "Vitis vinifera", "commonly_identified", "«الكرم» من أسماء شجر العنب."),
    ("raisin", "الزبيب", "food", "fruits", "الزبيب|زبيب", "Vitis vinifera", "commonly_identified", "العنب المجفف."),
    ("citron", "الأترج", "plant", "fruits", "الأترج|أترج|الأترج|الترنج", "Citrus medica", "commonly_identified", ""),
    ("watermelon", "البطيخ", "food", "fruits", "البطيخ|بطيخ", "Citrullus lanatus", "commonly_identified", "الاسم التاريخي قد يشمل البطيخ والشمام؛ الشائع اليوم البطيخ الأحمر."),
    ("cucumber", "القثاء", "food", "vegetables", "القثاء|قثاء|القثاء", "Cucumis sativus", "commonly_identified", "يُفسر غالباً بالخيار؛ يحتمل Cucumis melo var. flexuosus."),
    ("pumpkin", "اليقطين", "food", "vegetables", "اليقطين|يقطين|القرع|الدباء", "Lagenaria siceraria / Cucurbita pepo", "uncertain", "اليقطين في التفسير يشمل القرع؛ التعيين النوعي غير محسوم."),
    ("eggplant", "الباذنجان", "food", "vegetables", "الباذنجان|باذنجان|الباذنجان", "Solanum melongena", "commonly_identified", ""),
    ("chard", "السلق", "food", "vegetables", "السلق|سلق|السلق", "Beta vulgaris", "commonly_identified", ""),
    ("leek", "الكراث", "food", "vegetables", "الكراث|كراث", "Allium ampeloprasum", "commonly_identified", ""),
    ("celery", "الكرفس", "food", "vegetables", "الكرفس|كرفس", "Apium graveolens", "commonly_identified", ""),
    ("truffle", "الكمأة", "food", "vegetables", "الكمأة|كمأة|الفقع|الكمء", "Terfezia spp.", "genus_level", "فطر صحراوي (كمأة)؛ الأنواع متعددة."),
    ("nabq", "النبق", "plant", "medicinal_herbs", "النبق|نبق|ثمر السدر|السدر", "Ziziphus spina-christi", "commonly_identified", ""),
    ("talh", "الطلح", "plant", "trees_plants_parts", "الطلح|طلح|شجر الطلح|السنط", "Vachellia spp. (Acacia)", "genus_level", ""),
    ("kabath", "الكباث", "plant", "trees_plants_parts", "الكباث|كباث", "Salvadora persica", "commonly_identified", "ثمر الأراك قبل نضجه."),
    ("sugar_cane", "قصب السكر", "plant", "medicinal_herbs", "قصب السكر", "Saccharum officinarum", "commonly_identified", "«القصب» المجرد يطلق في النص على القصب/الأنابيب وغيره؛ يُقصر المطابقة على «قصب السكر»."),
    ("sidr_honey", "عسل السدر", "food", "honey_bee_products", "عسل السدر|عسل سدر", "", "uncertain", "يُنسب إلى رحيق شجر السدر؛ لم يرد كعنصر مستقل بالضرورة."),
    ("apple", "التفاح", "food", "fruits", "التفاح|تفاح", "Malus domestica", "commonly_identified", ""),
    ("banana", "الموز", "food", "fruits", "الموز|موز", "Musa spp.", "genus_level", ""),
    ("almond", "اللوز", "food", "grains_legumes", "اللوز|لوز", "Prunus dulcis", "commonly_identified", ""),
    ("sesame", "السمسم", "food", "grains_legumes", "السمسم|سمسم|الجلجلان", "Sesamum indicum", "commonly_identified", ""),
    ("sesame_oil", "زيت السمسم", "oil", "plant_oils", "زيت السمسم|دهن السمسم|زيت الجلجلان", "Sesamum indicum", "commonly_identified", ""),
    ("walnut", "الجوز", "food", "grains_legumes", "الجوز|جوز", "Juglans regia", "commonly_identified", ""),

    # -------------------------------------------------------- grains & dishes
    ("wheat", "القمح", "plant", "grains_legumes", "القمح|قمح|الحنطة|حنطة|بر", "Triticum aestivum", "commonly_identified", ""),
    ("barley", "الشعير", "plant", "grains_legumes", "الشعير|شعير", "Hordeum vulgare", "commonly_identified", ""),
    ("rice", "الأرز (الصنوبر)", "plant", "trees_plants_parts", "الأرز|أرز|الصنوبر|حب الصنوبر", "Pinus spp.", "genus_level", "«الأرز» في هذا الكتاب (ص 410–411) فسّره المؤلف بأنه الصَّنَوْبَر (pine) لا حب الأرز Oryza sativa الشائع اليوم؛ أُصلح التعيين بعد المراجعة."),
    ("lentil", "العدس", "food", "grains_legumes", "العدس|عدس", "Lens culinaris", "commonly_identified", ""),
    ("chickpea", "الحمص", "food", "grains_legumes", "الحمص|حمص", "Cicer arietinum", "commonly_identified", ""),
    ("fava_bean", "الفول", "food", "grains_legumes", "الفول|فول|الباقلى", "Vicia faba", "commonly_identified", ""),
    ("bread", "الخبز", "food", "grains_legumes", "الخبز|خبز|الخبز", "", "uncertain", "غذاء مركب من دقيق الحبوب (غالباً القمح)."),
    ("tharid", "الثريد", "food", "cooked_dishes", "الثريد|ثريد", "", "uncertain", "طعام من خبز مبلول بمرق اللحم."),
    ("talbinah", "التلبينة", "food", "cooked_dishes", "التلبينة|تلبينة|التلبين", "Hordeum vulgare", "commonly_identified", "حساء/عصيدة من دقيق الشعير."),
    ("sawiq", "السويق", "food", "cooked_dishes", "السويق|سويق", "", "uncertain", "دقيق الحبوب المحمص (غالباً الشعير أو القمح)."),
    ("vinegar", "الخل", "food", "condiments_spices", "الخل|خل", "", "uncertain", "خل العنب أو التمر أو غيرهما."),
    ("meat", "اللحم", "food", "meats_poultry", "اللحم|لحم|اللحوم", "", "uncertain", "لفظ عام يشمل لحوم الأنعام والطيور وغيرها."),
    ("mutton", "لحم الضأن", "food", "meats_poultry", "لحم الضأن|لحم الضان|الضأن|لحم الغنم", "Ovis aries", "commonly_identified", ""),
    ("goat_meat", "لحم المعز", "food", "meats_poultry", "لحم المعز|المعز|لحم الماعز", "Capra hircus", "commonly_identified", ""),
    ("beef", "لحم البقر", "food", "meats_poultry", "لحم البقر|البقر|لحم البقر", "Bos taurus", "commonly_identified", ""),
    ("camel_meat", "لحم الإبل", "food", "meats_poultry", "لحم الإبل|لحم الجمل|لحوم الإبل", "Camelus dromedarius", "commonly_identified", ""),
    ("chicken", "لحم الدجاج", "food", "meats_poultry", "لحم الدجاج|الدجاج|دجاج", "Gallus gallus domesticus", "commonly_identified", ""),
    ("pigeon", "لحم الحمام", "food", "meats_poultry", "لحم الحمام|الحمام|حمام", "Columba livia", "commonly_identified", ""),
    ("fish", "السمك", "food", "meats_poultry", "السمك|سمك|الأسماك|الحوت", "", "uncertain", "لفظ عام للأسماك."),
    ("locust", "الجراد", "food", "meats_poultry", "الجراد|جراد", "Schistocerca gregaria", "commonly_identified", "الجراد الصحراوي الشائع في الجزيرة."),
    ("egg", "البيض", "food", "dairy_eggs", "البيض|بيض|بيض الدجاج", "Gallus gallus domesticus", "commonly_identified", ""),
    ("milk", "اللبن", "food", "dairy_eggs", "اللبن|لبن|الحليب|حليب", "", "uncertain", "لفظ عام؛ يشمل لبن الأنعام والإبل والبقر والغنم."),
    ("camel_milk", "لبن الإبل", "food", "dairy_eggs", "لبن الإبل|لبن اللقاح|ألبان الإبل|لبن النوق", "Camelus dromedarius", "commonly_identified", ""),
    ("cheese", "الجبن", "food", "dairy_eggs", "الجبن|جبن", "", "uncertain", ""),
    ("butter", "الزبد", "food", "dairy_eggs", "الزبد|زبد", "", "uncertain", "زبد اللبن (الزبدة)."),
    ("ghee", "السمن", "food", "dairy_eggs", "السمن|سمن", "", "uncertain", "السمن الحيواني (المطبوخ من الزبد)."),
    ("animal_fat", "الشحم", "oil", "animal_fats", "الشحم|شحم", "", "uncertain", "دهن الحيوان الجامد."),
    ("roasted_meat", "الشواء", "food", "cooked_dishes", "الشواء|شواء|المشوي", "", "uncertain", ""),
    ("honey", "العسل", "food", "honey_bee_products", "العسل|عسل|عسل النحل", "Apis mellifera", "commonly_identified", "النحل منتج العسل لا النبات نفسه."),
    ("royal_jelly", "غذاء الملكات", "food", "honey_bee_products", "غذاء الملكات|غذاء الملكة", "", "uncertain", ""),
    ("silk", "الحرير", "substance", "animal_products", "الحرير|حرير|الإبريسم", "", "uncertain", "خيط تنتجه دودة القز."),

    # -------------------------------------------------------------- beverages
    ("water", "الماء", "beverage", "water", "الماء|ماء|المياه", "", "uncertain", "لفظ عام."),
    ("zamzam", "ماء زمزم", "beverage", "water", "ماء زمزم|زمزم", "", "uncertain", ""),
    ("sea_water", "ماء البحر", "beverage", "water", "ماء البحر|ماء البحر المالح", "", "uncertain", "البحر المجرد يرد في سياقات السفر/العنبر فلا يُعدّ ماء بحر."),
    ("snow_water", "ماء الثلج والبرد", "beverage", "water", "ماء الثلج والبرد|ماء الثلج|ماء البرد|الثلج", "", "uncertain", "«البرد» المجرد يدل غالباً على البرد/البرودة لا ماء البرد."),
    ("well_water", "ماء الآبار والقني", "beverage", "water", "ماء الآبار والقني|ماء البئر|ماء الآبار|ماء القني", "", "uncertain", ""),
    ("rain_water", "الغيث", "beverage", "water", "الغيث|ماء المطر|مطر|ماء الغيث", "", "uncertain", "ماء المطر."),
    ("nile_water", "ماء النيل", "beverage", "water", "ماء النيل|النيل", "", "uncertain", ""),
    ("barley_water", "ماء الشعير", "beverage", "other_drinks", "ماء الشعير|ماء الشعير", "Hordeum vulgare", "commonly_identified", ""),

    # ------------------------------------------------------------------ oils
    ("oil", "الزيت", "oil", "plant_oils", "الزيت|زيت|الزيوت", "", "uncertain", "لفظ عام؛ كثيراً ما يراد به زيت الزيتون في نصوص الطب القديم."),
    ("fat", "الدهن", "oil", "oils_fats", "الدهن|دهن|الأدهان", "", "uncertain", "لفظ عام للدهون والزيوت."),

    # ------------------------------------------------------ natural substances
    ("antimony", "الإثمد", "mineral", "minerals_metals", "الإثمد|إثمد|الكحل|الإثمد", "Antimony trisulfide (stibnite)", "commonly_identified", "معدن يُستعمل في الكحل."),
    ("salt", "الملح", "mineral", "minerals_metals", "الملح|ملح|ملح الطعام", "Sodium chloride", "commonly_identified", ""),
    ("silver", "الفضة", "mineral", "minerals_metals", "الفضة|فضة", "Silver (Ag)", "commonly_identified", ""),
    ("gold", "الذهب", "mineral", "minerals_metals", "الذهب|ذهب", "Gold (Au)", "commonly_identified", ""),
    ("clay", "الطين", "substance", "other_substances", "الطين|طين", "", "uncertain", ""),
    ("armenian_clay", "الطين الأرمني", "substance", "other_substances", "الطين الأرمني|طين أرمني|الأرمني", "", "uncertain", "طين أحمر معروف في الأدوية القديمة (Armenian bole)."),
    ("lime", "النورة", "substance", "minerals_metals", "النورة|نورة|الكلس", "Calcium hydroxide", "commonly_identified", "مادة كاوية لإزالة الشعر؛ تستدعي حذراً."),
    ("musk", "المسك", "substance", "animal_products", "المسك|مسك", "", "uncertain", "مادة عطرية من غدد الحيوان (المسك)."),
    ("ambergris", "العنبر", "substance", "animal_products", "العنبر|عنبر|عنبر أشهب", "", "uncertain", "مادة عطرية تخرج من البحر (العنبر/Ambergris)."),
    ("agarwood", "العود", "substance", "aromatic_substances", "العود|عود|العود الهندي", "Aquilaria spp.", "genus_level", ""),
    ("frankincense", "اللبان", "substance", "aromatic_substances", "اللبان|لبان|اللبان الذكر|اللبان الكندر", "Boswellia spp.", "genus_level", "قد يلتبس لفظ اللبان باللبن في بعض المواضع؛ يُراجع السياق."),
    ("dharira", "الذريرة", "substance", "aromatic_substances", "الذريرة|ذريرة", "", "uncertain", "مسحوق عطري مركب من عدة مواد."),
    ("saffron_subst", "أقراص الذهب", "substance", "other_substances", "", "", "uncertain", "تركيبة دوائية مركبة إن وردت."),

    # --------------------------------------------------------------- diseases
    ("fever", "الحمى", "disease", "fever_infections", "الحمى|حمى|الحميات", "", "uncertain", ""),
    ("plague", "الطاعون", "disease", "fever_infections", "الطاعون|طاعون", "", "uncertain", ""),
    ("smallpox", "الجدري", "disease", "fever_infections", "الجدري|جدري", "", "uncertain", ""),
    ("measles", "الحصبة", "disease", "fever_infections", "الحصبة|حصبة", "", "uncertain", ""),
    ("headache", "الصداع", "symptom", "pain_neuro", "الصداع|صداع|وجع الرأس", "", "uncertain", ""),
    ("migraine", "الشقيقة", "disease", "pain_neuro", "الشقيقة|شقيقة|الصداع النصفي", "", "uncertain", ""),
    ("epilepsy", "الصرع", "disease", "pain_neuro", "الصرع|صرع|صرع الأخلاط", "", "uncertain", ""),
    ("sciatica", "عرق النسا", "disease", "pain_neuro", "عرق النسا|النسا", "", "uncertain", "«النساء» (الجمع) تظهر بعد التطبيع مطابقة لـ«النسا»؛ تُستبعد بعلامة الهمزة من اللفظ الخام."),
    ("stroke", "الفالج", "disease", "pain_neuro", "الفالج|فالج", "", "uncertain", ""),
    ("facial_palsy", "اللقوة", "disease", "pain_neuro", "اللقوة|لقوة", "", "uncertain", ""),
    ("numbness", "الخدران", "symptom", "pain_neuro", "الخدران|خدران|الخدر", "", "uncertain", ""),
    ("gout", "النقرس", "disease", "other_diseases", "النقرس|نقرس", "", "uncertain", ""),
    ("joint_pain", "وجع المفاصل", "symptom", "other_diseases", "وجع المفاصل|ألم المفاصل|أوجاع المفاصل", "", "uncertain", ""),
    ("dropsy", "الاستسقاء", "disease", "other_diseases", "الاستسقاء|استسقاء", "", "uncertain", ""),
    ("scabies", "الجرب", "disease", "skin_diseases", "الجرب|جرب", "", "uncertain", ""),
    ("itching", "الحكة", "symptom", "skin_diseases", "الحكة|حكة|الحك|حكة الجسم", "", "uncertain", ""),
    ("pustule", "البثرة", "symptom", "skin_diseases", "البثرة|بثرة|البثور|بثور", "", "uncertain", ""),
    ("abscess", "الخراج", "disease", "skin_diseases", "الخراج|خراج|الخراجات", "", "uncertain", ""),
    ("tumor", "الأورام", "disease", "other_diseases", "الأورام|أورام|الورم|ورم", "", "uncertain", ""),
    ("wound", "الجرح", "disease", "other_diseases", "الجرح|جرح|الجروح|جراح", "", "uncertain", ""),
    ("ophthalmia", "الرمد", "disease", "eye_ear_diseases", "الرمد|رمد|التهاب العين", "", "uncertain", ""),
    ("udhra", "العذرة", "disease", "other_diseases", "العذرة|عذرة", "", "uncertain", "التهاب الحلق/اللوزتين عند الأطفال في الطب القديم."),
    ("pleurisy", "ذات الجنب", "disease", "respiratory_diseases", "ذات الجنب", "", "uncertain", "«الجنب» المجرد يعني الجانب/الجنب عضواً فلا يُعدّ ذات الجنب."),
    ("cough", "السعال", "symptom", "respiratory_diseases", "السعال|سعال|الكحة", "", "uncertain", ""),
    ("asthma", "الربو", "disease", "respiratory_diseases", "الربو|ربو", "", "uncertain", ""),
    ("tuberculosis", "السل", "disease", "respiratory_diseases", "السل|سل|السل الرئوي", "", "uncertain", ""),
    ("diarrhea", "الإسهال", "disease", "digestive_diseases", "الإسهال|إسهال|استطلاق البطن|الاستطلاق", "", "uncertain", ""),
    ("constipation", "الإمساك", "disease", "digestive_diseases", "الإمساك|إمساك|يبس الطبع|اعتياص البطن", "", "uncertain", ""),
    ("vomiting", "القيء", "symptom", "digestive_diseases", "القيء|قيء|الإقياء", "", "uncertain", ""),
    ("indigestion", "التخمة", "disease", "digestive_diseases", "التخمة|تخمة|التخم|تخم", "", "uncertain", ""),
    ("piles", "البواسير", "disease", "digestive_diseases", "البواسير|بواسير", "", "uncertain", ""),
    ("fistula", "الناسور", "disease", "other_diseases", "الناسور|ناسور", "", "uncertain", ""),
    ("toothache", "وجع الأسنان", "symptom", "other_diseases", "وجع الأسنان|وجع الضرس|ألم الأسنان|الضرس|وجع السن", "", "uncertain", ""),
    ("epistaxis", "الرعاف", "symptom", "other_diseases", "الرعاف|رعاف|نزيف الأنف", "", "uncertain", ""),
    ("herpes", "الحزاز", "disease", "skin_diseases", "الحزاز|حزاز|القوباء", "", "uncertain", "الحزاز/القوباء من الأسماء القديمة للأمراض الجلدية المتنوعة."),
    ("vitiligo", "البرص", "disease", "skin_diseases", "البرص|برص|الوضح", "", "uncertain", "البرص (البهاق) في الطب القديم؛ ليس الجذام."),
    ("leukoderma", "البهق", "disease", "skin_diseases", "البهق|بهق", "", "uncertain", ""),
    ("melasma", "الكلف", "disease", "skin_diseases", "الكلف|كلف", "", "uncertain", ""),
    ("warts", "الثآليل", "disease", "skin_diseases", "الثآليل|ثآليل|الثؤلول|ثؤلول", "", "uncertain", ""),
    ("alopecia", "تساقط الشعر", "symptom", "skin_diseases", "تساقط الشعر|داء الثعلب|الثعلبة|سقوط الشعر", "", "uncertain", ""),
    ("lice", "القمل", "disease", "skin_diseases", "القمل|قمل", "", "uncertain", ""),
    ("obsession", "الوسواس", "disease", "mental_psychological", "الوسواس|وسواس", "", "uncertain", ""),
    ("melancholia", "الماليخوليا", "disease", "mental_psychological", "الماليخوليا|ماليخوليا|المرض الأسود", "", "uncertain", "«السوداء» في النص تعني المِرّة السوداء (أحد الأخلاط) أو اللون، فلا تُطابق كاسم للمرض."),
    ("insomnia", "الأرق", "symptom", "mental_psychological", "الأرق|أرق|السهر", "", "uncertain", ""),
    ("kidney_stones", "حصى الكلى", "disease", "urinary_reproductive", "حصى الكلى|حصى الكلية|الحصى|حصاة", "", "uncertain", ""),
    ("dysuria", "عسر البول", "symptom", "urinary_reproductive", "عسر البول|حبس البول|احتباس البول", "", "uncertain", ""),
    ("incontinence", "سلس البول", "disease", "urinary_reproductive", "سلس البول|سلس البول", "", "uncertain", ""),
    ("diabetes", "السكري", "disease", "urinary_reproductive", "السكري|الذيابيطس|البول السكري|ذوابة", "", "uncertain", "المصطلح القديم قد يختلف عن المفهوم الحديث للسكري."),

    # ------------------------------------------------------------- methods
    ("hijama", "الحجامة", "method", "cupping_hijama", "الحجامة|حجامة|المحاجم|الحجام", "", "uncertain", ""),
    ("cautery", "الكي", "method", "cautery", "الكي|كي|المكواة|كي النار", "", "uncertain", ""),
    ("phlebotomy", "الفصد", "method", "phlebotomy_bloodletting", "الفصد|فصد|فصد العرق|قطع العرق|قطع العروق", "", "uncertain", ""),
    ("ruqyah", "الرقية", "method", "ruqyah_dua", "الرقية|رقية|الرقى|العوذة|التعويذ", "", "uncertain", ""),
    ("dua", "الدعاء", "method", "ruqyah_dua", "الدعاء|دعاء|الابتهال", "", "uncertain", ""),
    ("quran_healing", "العلاج بالقرآن", "method", "ruqyah_dua", "العلاج بالقرآن|التداوي بالقرآن|الاستشفاء بالقرآن", "", "uncertain", ""),
    ("saoot", "السعوط", "method", "other_methods", "السعوط|سعوط|السعوطات|الاستعاط", "", "uncertain", "إدخال الدواء إلى الأنف."),
    ("enema", "الحقنة", "method", "manual_surgical", "الحقنة|حقنة|الحقن|الإحقان", "", "uncertain", ""),
    ("wajoor", "الوجور", "method", "other_methods", "الوجور|وجور", "", "uncertain", "صب الدواء في الفم من جانبه."),
    ("takhmid", "التكميد", "method", "other_methods", "التكميد|تكميد|الكماد|الكمادة", "", "uncertain", "وضع كمادة ساخنة أو دوائية على العضو."),
    ("natul", "النطول", "method", "other_methods", "النطول|نطول|النطولة", "", "uncertain", "صب ماء ساخن/دواء على العضو."),
    ("tahdeein", "التدهين", "method", "other_methods", "التدهين|تدهين|دهن العضو", "", "uncertain", ""),
    ("massage", "التدليك", "method", "other_methods", "التدليك|تدليك|الدلك|دلك", "", "uncertain", ""),
    ("hima", "الحمية", "method", "diet_therapy", "الحمية|حمية|الاحتماء|الحمية الغذائية", "", "uncertain", ""),
    ("fasting", "الصوم", "method", "diet_therapy", "الصوم|صوم|الصيام|صيام", "", "uncertain", ""),
    ("istifragh", "الاستفراغ", "method", "other_methods", "الاستفراغ|استفراغ", "", "uncertain", ""),
    ("exercise", "الرياضة والمشي", "method", "preventive_health", "الرياضة|رياضة|المشي|مشي", "", "uncertain", ""),
    ("tadawi", "التداوي", "method", "other_methods", "التداوي|تداوي|العلاج|المعالجة", "", "uncertain", ""),
    ("health_preservation", "حفظ الصحة", "method", "preventive_health", "حفظ الصحة|حفظ الصحة|الوقاية", "", "uncertain", ""),
    ("sleep", "النوم", "method", "preventive_health", "النوم|نوم|المنام", "", "uncertain", ""),

    # ---------------------------------------------------------- body parts
    ("head", "الرأس", "body_part", "body_parts_anatomy", "الرأس|رأس", "", "uncertain", ""),
    ("eye", "العين", "body_part", "body_parts_anatomy", "العين|عين|العيون", "", "uncertain", ""),
    ("heart", "القلب", "body_part", "body_parts_anatomy", "القلب|قلب|الفواد", "", "uncertain", ""),
    ("liver", "الكبد", "body_part", "body_parts_anatomy", "الكبد|كبد", "", "uncertain", ""),
    ("stomach", "المعدة", "body_part", "body_parts_anatomy", "المعدة|معدة", "", "uncertain", ""),
    ("intestines", "الأمعاء", "body_part", "body_parts_anatomy", "الأمعاء|أمعاء|المعى|الأمعاء", "", "uncertain", ""),
    ("kidney", "الكلى", "body_part", "body_parts_anatomy", "الكلى|كلى|الكلية|كلية", "", "uncertain", ""),
    ("bladder", "المثانة", "body_part", "body_parts_anatomy", "المثانة|مثانة", "", "uncertain", ""),
    ("uterus", "الرحم", "body_part", "body_parts_anatomy", "الرحم|رحم", "", "uncertain", ""),
    ("skin", "الجلد", "body_part", "body_parts_anatomy", "الجلد|جلد|البشرة", "", "uncertain", ""),
    ("teeth", "الأسنان", "body_part", "body_parts_anatomy", "الأسنان|أسنان|السن", "", "uncertain", ""),
    ("bones", "العظام", "body_part", "body_parts_anatomy", "العظام|عظام|العظم|عظم", "", "uncertain", ""),
    ("veins", "العروق", "body_part", "body_parts_anatomy", "العروق|عروق|العرق|الوريد", "", "uncertain", ""),
    ("blood", "الدم", "body_part", "body_parts_anatomy", "الدم|دم", "", "uncertain", ""),
    ("lungs", "الرئة", "body_part", "body_parts_anatomy", "الرئة|رئة|الرئتين", "", "uncertain", ""),
    ("chest", "الصدر", "body_part", "body_parts_anatomy", "الصدر|صدر", "", "uncertain", ""),
    ("nose", "الأنف", "body_part", "body_parts_anatomy", "الأنف|أنف", "", "uncertain", ""),
    ("ear", "الأذن", "body_part", "body_parts_anatomy", "الأذن|أذن|الأذنين", "", "uncertain", ""),
    ("tongue", "اللسان", "body_part", "body_parts_anatomy", "اللسان|لسان", "", "uncertain", ""),
    ("hair", "الشعر", "body_part", "body_parts_anatomy", "الشعر|شعر", "", "uncertain", ""),
    ("joints", "المفاصل", "body_part", "body_parts_anatomy", "المفاصل|مفصل|المفصل", "", "uncertain", ""),
    ("back", "الظهر", "body_part", "body_parts_anatomy", "الظهر|ظهر", "", "uncertain", ""),
    ("spleen", "الطحال", "body_part", "body_parts_anatomy", "الطحال|طحال", "", "uncertain", ""),
    ("brain", "المخ", "body_part", "body_parts_anatomy", "المخ|مخ|الدماغ", "", "uncertain", ""),
    ("throat", "الحلق", "body_part", "body_parts_anatomy", "الحلق|حلق|البلعوم", "", "uncertain", ""),

    # ------------------------------------------------------------- animals
    ("fly", "الذباب", "animal", "animals_living", "الذباب|ذباب|ذبابة", "Musca domestica", "commonly_identified", "ورد في حديث الذباب؛ لا يُستعمل علاجاً بلا ضوابط."),
    ("dabb", "الضب", "animal", "animals_living", "الضب|ضب|الضباب", "Uromastyx spp.", "genus_level", ""),
    ("frog", "الضفدع", "animal", "animals_living", "الضفدع|ضفدع|الضفادع", "", "uncertain", ""),
    ("camel_animal", "الإبل", "animal", "animals_living", "الإبل|الجمال|النوق|الابل", "Camelus dromedarius", "commonly_identified", ""),
    ("sheep", "الغنم", "animal", "animals_living", "الغنم|غنم|الأغنام", "Ovis aries / Capra hircus", "genus_level", ""),

    # ------------------------------------------------------- people/scholars
    ("galen", "جالينوس", "person", "people_scholars", "جالينوس|غالينوس|جالينوس", "", "uncertain", "طبيب يوناني قديم."),
    ("hippocrates", "أبقراط", "person", "people_scholars", "أبقراط|أبقراط|بقراط", "", "uncertain", "طبيب يوناني قديم."),
    ("avicenna", "ابن سينا", "person", "people_scholars", "ابن سينا|الشيخ الرئيس", "", "uncertain", ""),
    ("rhazes", "الرازي", "person", "people_scholars", "الرازي|محمد بن زكريا الرازي", "", "uncertain", ""),
    ("ibn_masawayh", "ابن ماسويه", "person", "people_scholars", "ابن ماسويه|ماسويه|يوحنا بن ماسويه", "", "uncertain", ""),
    ("ibn_bakhtishu", "ابن بختيشوع", "person", "people_scholars", "ابن بختيشوع|بختيشوع", "", "uncertain", ""),
    ("dioscorides", "ديسقوريدس", "person", "people_scholars", "ديسقوريدس|ديوسقوريدس", "", "uncertain", ""),
    ("ibn_albitar", "ابن البيطار", "person", "people_scholars", "ابن البيطار|البيطار", "", "uncertain", ""),
    ("bukhari", "البخاري", "person", "people_scholars", "البخاري|محمد بن إسماعيل البخاري", "", "uncertain", ""),
    ("muslim", "مسلم", "person", "people_scholars", "مسلم|مسلم بن الحجاج", "", "uncertain", ""),
    ("tirmidhi", "الترمذي", "person", "people_scholars", "الترمذي|أبو عيسى الترمذي", "", "uncertain", ""),
    ("abu_dawud", "أبو داود", "person", "people_scholars", "أبو داود|أبو داود السجستاني", "", "uncertain", ""),
    ("nasai", "النسائي", "person", "people_scholars", "النسائي|أحمد بن شعيب النسائي", "", "uncertain", ""),
    ("ibn_majah", "ابن ماجه", "person", "people_scholars", "ابن ماجه|ابن ماجة", "", "uncertain", ""),
    ("ahmad", "الإمام أحمد", "person", "people_scholars", "الإمام أحمد|أحمد بن حنبل|أحمد", "", "uncertain", ""),
    ("malik", "مالك", "person", "people_scholars", "مالك|مالك بن أنس|الإمام مالك", "", "uncertain", ""),
    ("shafii", "الشافعي", "person", "people_scholars", "الشافعي|محمد بن إدريس الشافعي", "", "uncertain", ""),
    ("abu_hanifa", "أبو حنيفة", "person", "people_scholars", "أبو حنيفة|النعمان بن ثابت", "", "uncertain", ""),

    # ----------------------------------------------------------------- books
    ("sahih_bukhari", "صحيح البخاري", "book", "books_sources", "صحيح البخاري|كتاب البخاري", "", "uncertain", ""),
    ("sahih_muslim", "صحيح مسلم", "book", "books_sources", "صحيح مسلم|كتاب مسلم", "", "uncertain", ""),
    ("sunen_abi_dawud", "سنن أبي داود", "book", "books_sources", "سنن أبي داود|سنن أبي داوود", "", "uncertain", ""),
    ("sunan_tirmidhi", "سنن الترمذي", "book", "books_sources", "سنن الترمذي|جامع الترمذي", "", "uncertain", ""),
    ("sunan_nasai", "سنن النسائي", "book", "books_sources", "سنن النسائي|المجتبى", "", "uncertain", ""),
    ("sunan_ibn_majah", "سنن ابن ماجه", "book", "books_sources", "سنن ابن ماجه|سنن ابن ماجة", "", "uncertain", ""),
    ("musnad_ahmad", "مسند أحمد", "book", "books_sources", "مسند أحمد|مسند الإمام أحمد", "", "uncertain", ""),
    ("muwatta", "موطأ مالك", "book", "books_sources", "موطأ مالك|الموطأ", "", "uncertain", ""),
    ("zad_almaad", "زاد المعاد", "book", "books_sources", "زاد المعاد|زاد المعاد في هدي خير العباد", "", "uncertain", "من مؤلفات ابن قيم الجوزية."),
    ("al_qanun", "القانون في الطب", "book", "books_sources", "القانون في الطب|قانون ابن سينا|القانون", "", "uncertain", ""),
    ("al_hawi", "الحاوي", "book", "books_sources", "الحاوي|الحاوي الكبير|حاوي الرازي", "", "uncertain", ""),
]


# ---------------------------------------------------------------------------
# قواعد تمييز السياق للألفاظ المشتركة (homographs)
# ---------------------------------------------------------------------------
# تُطبَّق في src/pmkb/extract.py بعد مطابقة المعجم:
# - context_require / context_exclude: تعابير نمطية على النص المُطبَّع
#   (normalize_arabic_search: بلا همزات/تشكيل، ة→ه، ى→ي، علامات الترقيم مسافات).
#   النافذة تشمل ما قبل اللفظ وبعده.
# - diacritic_require / diacritic_exclude: تعابير على اللفظ الخام المشكول
#   (تُطبَّق فقط إذا كان اللفظ يحمل تشكيلاً) لتمييز مثل: ظَهَرَ (فعل) / ظَهْر (عضو).
# - diacritic_follow_exclude: الحرف الأول بعد اللفظ الخام (لتفريق «النسا» عن «النساء»).
# - page_allow: قائمة نطاقات صفحات [أول، آخر] تُقبل فيها المطابقة فقط (للألفاظ التي
#   تتكرر بمعنى آخر في مواضع أخرى، مثل «الصبر» = نبات الصبار في ص 479–480).
RULES: dict[str, dict] = {
    "back": {
        "diacritic_exclude": [r"ظَهَر"],
        "context_exclude": [r"ظهر\s+(?:القدم|قدمه|الكف|اليد|الراس|راسه|سير)", r"(?:صلاه|صلي|فرض|وقت|يوم)\s+الظهر",
                            r"مصبح\s+علي\s+ظهر", r"الجا\s+الظهر"],
    },
    "eye": {
        "section_title_exclude": [r"العائن|المعيون|المعين|المصاب\s+بالعين|ترد\s+العين|الاصابه\s+بالعين"],
        "context_exclude": [
            r"الحور\s+العين", r"حرف\s+العين", r"العيون\s+والابار", r"مياه\s+العيون", r"ماء\s+العيون",
            r"واقعه\s+عين", r"عين\s+المستنكر", r"عين\s+في\s+البحر", r"تحريم\s+هذه\s+العين", r"عين\s+لامه", r"عين\s+لام",
            r"العائن|المعيون",
            r"(?:اصاب|اصابت|اصابه|اصابته|اصابتها|تصيب|تصيبه|تصيبهم|سبقته|سبق|يخاف\s+عليه|ليرد|ترد|تذهب|يذهب)\s+(?:ال)?عين",
            r"(?:لا\s+رقيه\s+الا\s+(?:من\s+|في\s+)?عين|رقيه\s+من\s+العين|من\s+العين\s+والحمه|الحمه\s+والعين|العين\s+والنمله|العين\s+والحمه)",
            r"العين\s+(?:حق|لتدخل|عينان|التي\s+تصيب|من\s+الجن|او\s+عين)", r"عين\s+تصيب",
            r"(?:عين\s+انسيه|عين\s+جنيه|عين\s+الانسان|عين\s+حاسد|نفس\s+او\s+عين|نفس\s+عين)",
            r"بالعين\s+والحسد|العين\s+والحسد|الاصابه\s+بالعين|اصابه\s+العين|اصابه\s+بالعين",
            r"المصاب\s+بالعين", r"عائن\s+خشيه",
        ],
    },
    "hair": {"diacritic_exclude": [r"شِعْر"]},
    "ear": {"diacritic_require": [r"أُذ"]},
    "throat": {
        "diacritic_exclude": [r"حَلَقَ"],
        "context_exclude": [r"حلق\s+(?:ال)?(?:راس|شعر|روس|رووس)"],
    },
    "veins": {
        "diacritic_exclude": [r"عَرَق"],
        "context_exclude": [r"عرق\s+شجره", r"لها\s+عروق\s+عليها", r"عروق\s+ال[جخ]دام"],
    },
    "kidney": {
        "diacritic_exclude": [r"كُلِّ"],
        "context_exclude": [r"الخدران\s+الكلي", r"الوصايا\s+الكليه"],
    },
    "butter": {"diacritic_exclude": [r"(?:زَّ|زَ)بَد"]},
    "bones": {"diacritic_exclude": [r"عَظُم", r"عِظَم"]},
    "egg": {"diacritic_exclude": [r"بَيَّض"]},
    "fever": {"diacritic_require": [r"حُم"]},
    "ghee": {"diacritic_exclude": [r"سَمِنَ"]},
    "gold": {"diacritic_exclude": [r"ذَهَبَ"]},
    "grape": {"diacritic_exclude": [r"كَرَم"]},
    "date_fruit": {"diacritic_exclude": [r"تُمِر"]},
    "date_palm": {"diacritic_exclude": [r"نُخِل"]},
    "facial_palsy": {"diacritic_exclude": [r"قُو[َُِ]?ّ"]},
    "pumpkin": {"diacritic_exclude": [r"قَرَعَ"], "context_exclude": [r"قرع\s+باب"]},
    "vomiting": {"diacritic_exclude": [r"أُلْق", r"أَلْق"], "context_exclude": [r"اذا\s+القي\s+عجم"]},
    "walnut": {"diacritic_exclude": [r"جَوَّز"]},
    "camel_animal": {"diacritic_exclude": [r"جَمَال"]},
    "costus": {"diacritic_exclude": [r"قِسْط"]},
    "scabies": {"diacritic_exclude": [r"جُرِّب", r"جَرَّب"]},
    "senna": {"diacritic_exclude": [r"سِنّ"], "context_exclude": [r"(?:اصغر|اكبر)\s+القوم\s+سنا"]},
    "rose": {"diacritic_require": [r"وَرْد"]},
    "rutab": {"diacritic_require": [r"رُّ?طَب"]},
    "insomnia": {"diacritic_exclude": [r"رَق[َُِ]?ّ"]},
    "lime": {"diacritic_exclude": [r"نَوْرُه", r"نُورِه"]},
    "katam": {"diacritic_exclude": [r"وَكَتَمَ"]},
    "jammar": {"context_exclude": [r"رمي\s+الجمار", r"يرمي\s+الجمار"]},
    "palm_pollen": {"context_exclude": [r"طلع\s+النجم"]},
    "aloe": {"page_allow": [[479, 480]]},
    "myrrh": {
        "diacritic_follow_exclude": [r"ء"],
        "context_exclude": [r"(?:اللوز|لوز)\s+المر"],
    },
    "sciatica": {"diacritic_follow_exclude": [r"ء"]},
    "muslim": {
        "diacritic_exclude": [r"مُسَلَّم"],
        "context_require": [
            r"(?:روي|رواه|اخرجه|أخرجه|عند|غير|صحيح|عيب\s+علي|زاد\s+غير|الامام|للامام|مع)\s+مسلم(?:\s|$|[،.])",
            r"مسلم\s+(?:في\s+صحيحه|بن\s+الحجاج|روي\s+من\s+حديثه)",
            r"عيب\s+علي\s+مسلم",
        ],
    },
    "malik": {
        "context_require": [
            r"(?:روي|رواه|ذكره|ذكر|وحرمه|حرمه|قال|الامام|للامام|مذهب|عند|عن)\s+(?:الامام\s+|للامام\s+)?مالك(?:\s|$|[،.])",
            r"مالك\s+(?:في\s+موطيه|في\s+الموطا|عن\s+ابن\s+شهاب|ايضا|بن\s+انس)",
            r"مالك\s+بن\s+انس",
        ],
        "context_exclude": [r"(?:انس|كعب|عبد\s+الله)\s+بن\s+مالك"],
    },
    "ahmad": {
        "context_exclude": [
            r"(?:ابو|ابي|بن)\s+احمد(?:\s|$|[،.])",
            r"احمد\s+بن\s+(?:الحسين|الحسن|يحيي|يحي|عدي|عدى)",
            r"احمد\s+(?:الاغذيه|من\s+الاسود|من\s+اسود)",
        ],
    },
    "al_qanun": {
        "context_require": [r"(?:صاحب|كتاب)\s+القانون(?:\s|$|[،.])", r"القانون\s+في\s+الطب", r"قانون\s+ابن\s+سينا"],
    },
}


def build() -> dict:
    taxonomy = json.loads((ROOT / "config" / "taxonomy" / "taxonomy.json").read_text(encoding="utf-8"))
    cats = {c["id"] for c in taxonomy["categories"]}
    types = {t["id"] for t in taxonomy["entity_types"]}
    entities = []
    seen_ids, seen_aliases = set(), {}
    for eid, name, typ, cat, aliases, sci, status, note in E:
        if eid in seen_ids:
            raise SystemExit(f"duplicate entity id: {eid}")
        seen_ids.add(eid)
        if typ not in types:
            raise SystemExit(f"bad type {typ} for {eid}")
        if cat not in cats:
            raise SystemExit(f"bad category {cat} for {eid}")
        al = []
        for a in ([name] + [x.strip() for x in aliases.split("|") if x.strip()]):
            if a and a not in al:
                al.append(a)
        for a in al:
            if len(a) < 3:
                continue
            key = a
            if key in seen_aliases and seen_aliases[key] != eid:
                raise SystemExit(f"alias collision {a}: {seen_aliases[key]} vs {eid}")
            seen_aliases[key] = eid
        entities.append({
            "id": eid,
            "name_ar": name,
            "type": typ,
            "category_id": cat,
            "aliases": al,
            "scientific_name": sci or None,
            "scientific_name_status": status if sci else None,
            "identification_note": note or None,
            "identification_source": "curated_by_project_team" if sci else None,
            "match_rules": RULES.get(eid),
        })
    return {
        "version": "0.1.0",
        "description": "معجم أولي منسق يدوياً لأسماء العناصر الواردة في الطب النبوي لابن القيم؛ الأسماء العلمية ترشيحات تحتاج تحققاً تصنيفياً خارجياً.",
        "entity_count": len(entities),
        "entities": entities,
    }


if __name__ == "__main__":
    data = build()
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"wrote {OUT} ({data['entity_count']} entities)")
