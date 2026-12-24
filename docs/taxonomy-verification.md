# التحقق من الأسماء العلمية (مُوَلَّد آلياً من `data/knowledge/taxonomy_verification.json`)

تاريخ التحقق: 2026-12-24T13:00:06+00:00  
المصادر: GBIF Backbone Taxonomy (https://www.gbif.org) · iNaturalist taxa API (https://api.inaturalist.org) · PubChem PUG REST (https://pubchem.ncbi.nlm.nih.gov)

> **ماذا يثبت هذا التحقق؟** يثبت أن الاسم اللاتيني/الكيميائي المستخدم في المعجم موجود في قواعد تصنيفية/كيميائية مفتوحة، وما اسمه المقبول ورتبته وعائلته. **لا يثبت** أن الاسم العربي التاريخي في الكتاب يعادل هذا النوع بعينه؛ ذلك تقدير علمي مسجل في `scientific_name_status` في المعجم (commonly_identified / genus_level / uncertain).

## الملخص

| حالة التحقق | العدد | المعنى |
|---|---|---|
| `verified_accepted` | 70 | اسم مقبول مطابق (GBIF + iNaturalist) |
| `verified_genus` | 15 | جنس متحقق منه (استخدام على مستوى الجنس) |
| `verified_chemical_identity` | 5 | هوية كيميائية/معدنية متحققة (PubChem) |
| `verified_synonym` | 3 | اسم مرادف وله اسم مقبول مسجل |
| `verified_multi_candidate` | 3 | عدة أسماء مرشحة لكلٍ منها تحقق |
| `verified_name_in_use` | 2 | الاسم مستخدم وفعال (تحفظ على وسم GBIF) |
| **الإجمالي** | **98** | كل العناصر التي لها اسم علمي في المعجم |

## النتائج التفصيلية

| العنصر | الاسم في المعجم | حالة التعريف | الاسم المقبول / المتحقق | الرتبة | العائلة | حالة التحقق | GBIF | iNaturalist | PubChem |
|---|---|---|---|---|---|---|---|---|---|
| `black_seed` — الحبة السوداء | Nigella sativa | commonly_identified | Nigella sativa L. | SPECIES | Ranunculaceae | `verified_accepted` | EXACT / ACCEPTED (100) | [Nigella sativa](https://www.inaturalist.org/taxa/122834) (active) | — |
| `fenugreek` — الحلبة | Trigonella foenum-graecum | commonly_identified | Trigonella foenum-graecum L. | SPECIES | Fabaceae | `verified_accepted` | EXACT / ACCEPTED (99) | [Trigonella foenum-graecum](https://www.inaturalist.org/taxa/122771) (active) | — |
| `senna` — السنا | Senna alexandrina | commonly_identified | Senna alexandrina Mill. | SPECIES | Fabaceae | `verified_accepted` | EXACT / ACCEPTED (99) | [Senna alexandrina](https://www.inaturalist.org/taxa/52349) (active) | — |
| `miswak` — السواك | Salvadora persica | commonly_identified | Salvadora persica L. | SPECIES | Salvadoraceae | `verified_accepted` | EXACT / ACCEPTED (99) | [Salvadora persica](https://www.inaturalist.org/taxa/197082) (active) | — |
| `henna` — الحناء | Lawsonia inermis | commonly_identified | Lawsonia inermis L. | SPECIES | Lythraceae | `verified_accepted` | EXACT / ACCEPTED (100) | [Lawsonia inermis](https://www.inaturalist.org/taxa/285378) (active) | — |
| `ginger` — الزنجبيل | Zingiber officinale | commonly_identified | Zingiber officinale Roscoe | SPECIES | Zingiberaceae | `verified_accepted` | EXACT / ACCEPTED (100) | [Zingiber officinale](https://www.inaturalist.org/taxa/122971) (active) | — |
| `garlic` — الثوم | Allium sativum | commonly_identified | Allium sativum L. | SPECIES | Amaryllidaceae | `verified_accepted` | EXACT / ACCEPTED (100) | [Allium sativum](https://www.inaturalist.org/taxa/75363) (active) | — |
| `onion` — البصل | Allium cepa | commonly_identified | Allium cepa L. | SPECIES | Amaryllidaceae | `verified_accepted` | EXACT / ACCEPTED (100) | [Allium cepa](https://www.inaturalist.org/taxa/48592) (active) | — |
| `costus` — القسط | Saussurea costus | commonly_identified | Dolomiaea costus (Falc.) Kasana & A.K.Pandey | SPECIES | Asteraceae | `verified_synonym` | EXACT / SYNONYM (100) | [Dolomiaea costus](https://www.inaturalist.org/taxa/1420140) (active) | — |
| `aloe` — الصبر | Aloe spp. | genus_level | Aloe L. | GENUS | Asphodelaceae | `verified_genus` | EXACT / ACCEPTED (96) | [Aloe](https://www.inaturalist.org/taxa/71956) (active) | — |
| `colocynth` — الحنظل | Citrullus colocynthis | commonly_identified | Citrullus colocynthis (L.) Schrad. | SPECIES | Cucurbitaceae | `verified_accepted` | EXACT / ACCEPTED (100) | [Citrullus colocynthis](https://www.inaturalist.org/taxa/160657) (active) | — |
| `wormwood` — الشيح | Artemisia spp. | genus_level | Artemisia L. | GENUS | Asteraceae | `verified_name_in_use` | EXACT / DOUBTFUL (96) | [Artemisia](https://www.inaturalist.org/taxa/52855) (active) | — |
| `saffron` — الزعفران | Crocus sativus | commonly_identified | Crocus sativus L. | SPECIES | Iridaceae | `verified_accepted` | EXACT / ACCEPTED (99) | [Crocus sativus](https://www.inaturalist.org/taxa/118933) (active) | — |
| `rose` — الورد | Rosa spp. | genus_level | Rosa L. | GENUS | Rosaceae | `verified_genus` | EXACT / ACCEPTED (98) | [Rosa](https://www.inaturalist.org/taxa/53438) (active) | — |
| `camphor` — الكافور | Cinnamomum camphora | commonly_identified | Cinnamomum camphora (L.) J.Presl | SPECIES | Lauraceae | `verified_accepted` | EXACT / ACCEPTED (99) | [Camphora officinarum](https://www.inaturalist.org/taxa/1591063) (active) | — |
| `clove` — القرنفل | Syzygium aromaticum | commonly_identified | Syzygium aromaticum (L.) Merr. & L.M.Perry | SPECIES | Myrtaceae | `verified_accepted` | EXACT / ACCEPTED (100) | [Syzygium aromaticum](https://www.inaturalist.org/taxa/122770) (active) | — |
| `mint` — النعناع | Mentha spp. | genus_level | Mentha L. | GENUS | Lamiaceae | `verified_genus` | EXACT / ACCEPTED (98) | [Mentha](https://www.inaturalist.org/taxa/54570) (active) | — |
| `marjoram` — المرزنجوش | Origanum majorana | commonly_identified | Origanum majorana L. | SPECIES | Lamiaceae | `verified_accepted` | EXACT / ACCEPTED (100) | [Origanum majorana](https://www.inaturalist.org/taxa/165925) (active) | — |
| `basil` — الريحان | Ocimum spp. | genus_level | Ocimum L. | GENUS | Lamiaceae | `verified_genus` | EXACT / ACCEPTED (98) | [Ocimum](https://www.inaturalist.org/taxa/61399) (active) | — |
| `chicory` — الهندبا | Cichorium intybus | commonly_identified | Cichorium intybus L. | SPECIES | Asteraceae | `verified_accepted` | EXACT / ACCEPTED (100) | [Cichorium intybus](https://www.inaturalist.org/taxa/52913) (active) | — |
| `narcissus` — النرجس | Narcissus spp. | genus_level | Narcissus L. | GENUS | Amaryllidaceae | `verified_genus` | EXACT / ACCEPTED (98) | [Narcissus](https://www.inaturalist.org/taxa/53597) (active) | — |
| `idhkhir` — الإذخر | Cymbopogon spp. | genus_level | Cymbopogon Spreng. | GENUS | Poaceae | `verified_genus` | EXACT / ACCEPTED (98) | [Cymbopogon](https://www.inaturalist.org/taxa/54494) (active) | — |
| `wars` — الورس | Flemingia grahamiana | commonly_identified | Flemingia grahamiana Wight & Arn. | SPECIES | Fabaceae | `verified_accepted` | EXACT / ACCEPTED (100) | [Flemingia grahamiana](https://www.inaturalist.org/taxa/585990) (active) | — |
| `wasma` — الوسمة | Indigofera tinctoria | commonly_identified | Indigofera tinctoria L. | SPECIES | Fabaceae | `verified_accepted` | EXACT / ACCEPTED (99) | [Indigofera tinctoria](https://www.inaturalist.org/taxa/164065) (active) | — |
| `shabram` — الشبرم | Euphorbia spp. | uncertain | Euphorbia L. | GENUS | Euphorbiaceae | `verified_name_in_use` | EXACT / DOUBTFUL (96) | [Euphorbia](https://www.inaturalist.org/taxa/51822) (active) | — |
| `anzarot` — العنزروت | Astragalus sarcocolla | commonly_identified | Astragalus sarcocolla Dymock | SPECIES | Fabaceae | `verified_accepted` | EXACT / ACCEPTED (100) | [Astragalus sarcocolla](https://www.inaturalist.org/taxa/1145557) (active) | — |
| `myrrh` — المر | Commiphora spp. | genus_level | Commiphora Jacq. | GENUS | Burseraceae | `verified_genus` | EXACT / ACCEPTED (98) | [Commiphora](https://www.inaturalist.org/taxa/184094) (active) | — |
| `asafoetida` — الحلتيت | Ferula spp. | genus_level | Ferula L. | GENUS | Apiaceae | `verified_genus` | EXACT / ACCEPTED (98) | [Ferula](https://www.inaturalist.org/taxa/82618) (active) | — |
| `harmal` — الحرمل | Peganum harmala | commonly_identified | Peganum harmala L. | SPECIES | Tetradiclidaceae | `verified_accepted` | EXACT / ACCEPTED (100) | [Peganum harmala](https://www.inaturalist.org/taxa/78374) (active) | — |
| `safflower` — العصفر | Carthamus tinctorius | commonly_identified | Carthamus tinctorius L. | SPECIES | Asteraceae | `verified_accepted` | EXACT / ACCEPTED (100) | [Carthamus tinctorius](https://www.inaturalist.org/taxa/76135) (active) | — |
| `lupin` — الترمس | Lupinus spp. | genus_level | Lupinus L. | GENUS | Fabaceae | `verified_genus` | EXACT / ACCEPTED (98) | [Lupinus](https://www.inaturalist.org/taxa/47121) (active) | — |
| `mustard` — الخردل | Sinapis/Brassica spp. | genus_level | Sinapis L. / Brassica L. | MULTI | Brassicaceae / Brassicaceae | `verified_multi_candidate` | — | — | — |
| `flax` — الكتان | Linum usitatissimum | commonly_identified | Linum usitatissimum L. | SPECIES | Linaceae | `verified_accepted` | EXACT / ACCEPTED (99) | [Linum usitatissimum](https://www.inaturalist.org/taxa/51306) (active) | — |
| `black_myrobalan` — الأهليلج | Terminalia chebula | commonly_identified | Terminalia chebula Retz. | SPECIES | Combretaceae | `verified_accepted` | EXACT / ACCEPTED (99) | [Terminalia chebula](https://www.inaturalist.org/taxa/68671) (active) | — |
| `date_palm` — النخل | Phoenix dactylifera | commonly_identified | Phoenix dactylifera L. | SPECIES | Arecaceae | `verified_accepted` | EXACT / ACCEPTED (100) | [Phoenix dactylifera](https://www.inaturalist.org/taxa/78555) (active) | — |
| `date_fruit` — التمر | Phoenix dactylifera | commonly_identified | Phoenix dactylifera L. | SPECIES | Arecaceae | `verified_accepted` | EXACT / ACCEPTED (100) | [Phoenix dactylifera](https://www.inaturalist.org/taxa/78555) (active) | — |
| `ajwa` — العجوة | Phoenix dactylifera (Ajwa cultivar) | commonly_identified | Phoenix dactylifera L. | SPECIES | Arecaceae | `verified_accepted` | EXACT / ACCEPTED (100) | [Phoenix dactylifera](https://www.inaturalist.org/taxa/78555) (active) | — |
| `rutab` — الرطب | Phoenix dactylifera | commonly_identified | Phoenix dactylifera L. | SPECIES | Arecaceae | `verified_accepted` | EXACT / ACCEPTED (100) | [Phoenix dactylifera](https://www.inaturalist.org/taxa/78555) (active) | — |
| `khalal` — البلح | Phoenix dactylifera | commonly_identified | Phoenix dactylifera L. | SPECIES | Arecaceae | `verified_accepted` | EXACT / ACCEPTED (100) | [Phoenix dactylifera](https://www.inaturalist.org/taxa/78555) (active) | — |
| `bisr` — البسر | Phoenix dactylifera | commonly_identified | Phoenix dactylifera L. | SPECIES | Arecaceae | `verified_accepted` | EXACT / ACCEPTED (100) | [Phoenix dactylifera](https://www.inaturalist.org/taxa/78555) (active) | — |
| `palm_pollen` — الطلع | Phoenix dactylifera | commonly_identified | Phoenix dactylifera L. | SPECIES | Arecaceae | `verified_accepted` | EXACT / ACCEPTED (100) | [Phoenix dactylifera](https://www.inaturalist.org/taxa/78555) (active) | — |
| `faghiyah` — الفاغية | Phoenix dactylifera | commonly_identified | Phoenix dactylifera L. | SPECIES | Arecaceae | `verified_accepted` | EXACT / ACCEPTED (100) | [Phoenix dactylifera](https://www.inaturalist.org/taxa/78555) (active) | — |
| `jammar` — الجمار | Phoenix dactylifera | commonly_identified | Phoenix dactylifera L. | SPECIES | Arecaceae | `verified_accepted` | EXACT / ACCEPTED (100) | [Phoenix dactylifera](https://www.inaturalist.org/taxa/78555) (active) | — |
| `fig` — التين | Ficus carica | commonly_identified | Ficus carica L. | SPECIES | Moraceae | `verified_accepted` | EXACT / ACCEPTED (100) | [Ficus carica](https://www.inaturalist.org/taxa/60218) (active) | — |
| `olive` — الزيتون | Olea europaea | commonly_identified | Olea europaea L. | SPECIES | Oleaceae | `verified_accepted` | EXACT / ACCEPTED (99) | [Olea europaea](https://www.inaturalist.org/taxa/57140) (active) | — |
| `olive_oil` — زيت الزيتون | Olea europaea | commonly_identified | Olea europaea L. | SPECIES | Oleaceae | `verified_accepted` | EXACT / ACCEPTED (99) | [Olea europaea](https://www.inaturalist.org/taxa/57140) (active) | — |
| `pomegranate` — الرمان | Punica granatum | commonly_identified | Punica granatum L. | SPECIES | Lythraceae | `verified_accepted` | EXACT / ACCEPTED (100) | [Punica granatum](https://www.inaturalist.org/taxa/58300) (active) | — |
| `quince` — السفرجل | Cydonia oblonga | commonly_identified | Cydonia oblonga Mill. | SPECIES | Rosaceae | `verified_accepted` | EXACT / ACCEPTED (99) | [Cydonia oblonga](https://www.inaturalist.org/taxa/82853) (active) | — |
| `grape` — العنب | Vitis vinifera | commonly_identified | Vitis vinifera L. | SPECIES | Vitaceae | `verified_accepted` | EXACT / ACCEPTED (99) | [Vitis vinifera](https://www.inaturalist.org/taxa/79519) (active) | — |
| `raisin` — الزبيب | Vitis vinifera | commonly_identified | Vitis vinifera L. | SPECIES | Vitaceae | `verified_accepted` | EXACT / ACCEPTED (99) | [Vitis vinifera](https://www.inaturalist.org/taxa/79519) (active) | — |
| `citron` — الأترج | Citrus medica | commonly_identified | Citrus medica L. | SPECIES | Rutaceae | `verified_accepted` | EXACT / ACCEPTED (99) | [Citrus medica](https://www.inaturalist.org/taxa/123356) (active) | — |
| `watermelon` — البطيخ | Citrullus lanatus | commonly_identified | Citrullus lanatus (Thunb.) Matsum. & Nakai | SPECIES | Cucurbitaceae | `verified_accepted` | EXACT / ACCEPTED (99) | [Citrullus lanatus](https://www.inaturalist.org/taxa/70054) (active) | — |
| `cucumber` — القثاء | Cucumis sativus | commonly_identified | Cucumis sativus L. | SPECIES | Cucurbitaceae | `verified_accepted` | EXACT / ACCEPTED (100) | [Cucumis sativus](https://www.inaturalist.org/taxa/54919) (active) | — |
| `pumpkin` — اليقطين | Lagenaria siceraria / Cucurbita pepo | uncertain | Lagenaria siceraria (Molina) Standl. / Cucurbita pepo L. | MULTI | Cucurbitaceae / Cucurbitaceae | `verified_multi_candidate` | — | — | — |
| `eggplant` — الباذنجان | Solanum melongena | commonly_identified | Solanum melongena L. | SPECIES | Solanaceae | `verified_accepted` | EXACT / ACCEPTED (99) | [Solanum melongena](https://www.inaturalist.org/taxa/63190) (active) | — |
| `chard` — السلق | Beta vulgaris | commonly_identified | Beta vulgaris L. | SPECIES | Amaranthaceae | `verified_accepted` | EXACT / ACCEPTED (100) | [Beta vulgaris](https://www.inaturalist.org/taxa/54498) (active) | — |
| `leek` — الكراث | Allium ampeloprasum | commonly_identified | Allium ampeloprasum L. | SPECIES | Amaryllidaceae | `verified_accepted` | EXACT / ACCEPTED (99) | [Allium ampeloprasum](https://www.inaturalist.org/taxa/122912) (active) | — |
| `celery` — الكرفس | Apium graveolens | commonly_identified | Apium graveolens L. | SPECIES | Apiaceae | `verified_accepted` | EXACT / ACCEPTED (99) | [Apium graveolens](https://www.inaturalist.org/taxa/58788) (active) | — |
| `truffle` — الكمأة | Terfezia spp. | genus_level | Terfezia (Tul. & C.Tul.) Tul. & C.Tul. | GENUS | Pezizaceae | `verified_genus` | EXACT / ACCEPTED (98) | [Terfezia](https://www.inaturalist.org/taxa/637214) (active) | — |
| `nabq` — النبق | Ziziphus spina-christi | commonly_identified | Ziziphus spina-christi (L.) Desf. | SPECIES | Rhamnaceae | `verified_accepted` | EXACT / ACCEPTED (99) | [Ziziphus spina-christi](https://www.inaturalist.org/taxa/322319) (active) | — |
| `talh` — الطلح | Vachellia spp. (Acacia) | genus_level | Vachellia Wight & Arn. | GENUS | Fabaceae | `verified_genus` | EXACT / ACCEPTED (98) | [Vachellia](https://www.inaturalist.org/taxa/72418) (active) | — |
| `kabath` — الكباث | Salvadora persica | commonly_identified | Salvadora persica L. | SPECIES | Salvadoraceae | `verified_accepted` | EXACT / ACCEPTED (99) | [Salvadora persica](https://www.inaturalist.org/taxa/197082) (active) | — |
| `sugar_cane` — قصب السكر | Saccharum officinarum | commonly_identified | Saccharum officinarum L. | SPECIES | Poaceae | `verified_accepted` | EXACT / ACCEPTED (100) | [Saccharum officinarum](https://www.inaturalist.org/taxa/128270) (active) | — |
| `apple` — التفاح | Malus domestica | commonly_identified | Malus domestica (Suckow) Borkh. | SPECIES | Rosaceae | `verified_accepted` | EXACT / ACCEPTED (99) | [Malus domestica](https://www.inaturalist.org/taxa/469472) (active) | — |
| `banana` — الموز | Musa spp. | genus_level | Musa L. | GENUS | Musaceae | `verified_genus` | EXACT / ACCEPTED (98) | [Musa](https://www.inaturalist.org/taxa/62911) (active) | — |
| `almond` — اللوز | Prunus dulcis | commonly_identified | Prunus amygdalus Batsch | SPECIES | Rosaceae | `verified_synonym` | HIGHERRANK / ACCEPTED (99) | [Prunus amygdalus](https://www.inaturalist.org/taxa/69936) (active) | — |
| `sesame` — السمسم | Sesamum indicum | commonly_identified | Sesamum indicum L. | SPECIES | Pedaliaceae | `verified_accepted` | EXACT / ACCEPTED (100) | [Sesamum indicum](https://www.inaturalist.org/taxa/285850) (active) | — |
| `sesame_oil` — زيت السمسم | Sesamum indicum | commonly_identified | Sesamum indicum L. | SPECIES | Pedaliaceae | `verified_accepted` | EXACT / ACCEPTED (100) | [Sesamum indicum](https://www.inaturalist.org/taxa/285850) (active) | — |
| `walnut` — الجوز | Juglans regia | commonly_identified | Juglans regia L. | SPECIES | Juglandaceae | `verified_accepted` | EXACT / ACCEPTED (100) | [Juglans regia](https://www.inaturalist.org/taxa/63935) (active) | — |
| `wheat` — القمح | Triticum aestivum | commonly_identified | Triticum aestivum L. | SPECIES | Poaceae | `verified_accepted` | EXACT / ACCEPTED (99) | [Triticum aestivum](https://www.inaturalist.org/taxa/64161) (active) | — |
| `barley` — الشعير | Hordeum vulgare | commonly_identified | Hordeum vulgare L. | SPECIES | Poaceae | `verified_accepted` | EXACT / ACCEPTED (100) | [Hordeum vulgare](https://www.inaturalist.org/taxa/57182) (active) | — |
| `rice` — الأرز | Oryza sativa | commonly_identified | Oryza sativa L. | SPECIES | Poaceae | `verified_accepted` | EXACT / ACCEPTED (99) | [Oryza sativa](https://www.inaturalist.org/taxa/61381) (active) | — |
| `lentil` — العدس | Lens culinaris | commonly_identified | Vicia lens (L.) Coss. & Germ. | SPECIES | Fabaceae | `verified_synonym` | EXACT / SYNONYM (99) | [Vicia lens](https://www.inaturalist.org/taxa/1375470) (active) | — |
| `chickpea` — الحمص | Cicer arietinum | commonly_identified | Cicer arietinum L. | SPECIES | Fabaceae | `verified_accepted` | EXACT / ACCEPTED (100) | [Cicer arietinum](https://www.inaturalist.org/taxa/122854) (active) | — |
| `fava_bean` — الفول | Vicia faba | commonly_identified | Vicia faba L. | SPECIES | Fabaceae | `verified_accepted` | EXACT / ACCEPTED (100) | [Vicia faba](https://www.inaturalist.org/taxa/57309) (active) | — |
| `talbinah` — التلبينة | Hordeum vulgare | commonly_identified | Hordeum vulgare L. | SPECIES | Poaceae | `verified_accepted` | EXACT / ACCEPTED (100) | [Hordeum vulgare](https://www.inaturalist.org/taxa/57182) (active) | — |
| `mutton` — لحم الضأن | Ovis aries | commonly_identified | Ovis aries Linnaeus, 1758 | SPECIES | Bovidae | `verified_accepted` | EXACT / ACCEPTED (99) | [Ovis aries](https://www.inaturalist.org/taxa/121578) (active) | — |
| `goat_meat` — لحم المعز | Capra hircus | commonly_identified | Capra hircus Linnaeus, 1758 | SPECIES | Bovidae | `verified_accepted` | EXACT / ACCEPTED (100) | [Capra hircus](https://www.inaturalist.org/taxa/123070) (active) | — |
| `beef` — لحم البقر | Bos taurus | commonly_identified | Bos taurus Linnaeus, 1758 | SPECIES | Bovidae | `verified_accepted` | EXACT / ACCEPTED (100) | [Bos taurus](https://www.inaturalist.org/taxa/74113) (active) | — |
| `camel_meat` — لحم الإبل | Camelus dromedarius | commonly_identified | Camelus dromedarius Linnaeus, 1758 | SPECIES | Camelidae | `verified_accepted` | EXACT / ACCEPTED (100) | [Camelus dromedarius](https://www.inaturalist.org/taxa/81542) (active) | — |
| `chicken` — لحم الدجاج | Gallus gallus domesticus | commonly_identified | Gallus gallus f. domesticus | FORM | Phasianidae | `verified_accepted` | EXACT / ACCEPTED (99) | [Gallus gallus domesticus](https://www.inaturalist.org/taxa/505478) (active) | — |
| `pigeon` — لحم الحمام | Columba livia | commonly_identified | Columba livia J.F.Gmelin, 1789 | SPECIES | Columbidae | `verified_accepted` | EXACT / ACCEPTED (100) | [Columba livia](https://www.inaturalist.org/taxa/3017) (active) | — |
| `locust` — الجراد | Schistocerca gregaria | commonly_identified | Schistocerca gregaria (Forskål, 1775) | SPECIES | Acrididae | `verified_accepted` | EXACT / ACCEPTED (100) | [Schistocerca gregaria](https://www.inaturalist.org/taxa/198928) (active) | — |
| `egg` — البيض | Gallus gallus domesticus | commonly_identified | Gallus gallus f. domesticus | FORM | Phasianidae | `verified_accepted` | EXACT / ACCEPTED (99) | [Gallus gallus domesticus](https://www.inaturalist.org/taxa/505478) (active) | — |
| `camel_milk` — لبن الإبل | Camelus dromedarius | commonly_identified | Camelus dromedarius Linnaeus, 1758 | SPECIES | Camelidae | `verified_accepted` | EXACT / ACCEPTED (100) | [Camelus dromedarius](https://www.inaturalist.org/taxa/81542) (active) | — |
| `honey` — العسل | Apis mellifera | commonly_identified | Apis mellifera Linnaeus, 1758 | SPECIES | Apidae | `verified_accepted` | EXACT / ACCEPTED (100) | [Apis mellifera](https://www.inaturalist.org/taxa/47219) (active) | — |
| `barley_water` — ماء الشعير | Hordeum vulgare | commonly_identified | Hordeum vulgare L. | SPECIES | Poaceae | `verified_accepted` | EXACT / ACCEPTED (100) | [Hordeum vulgare](https://www.inaturalist.org/taxa/57182) (active) | — |
| `antimony` — الإثمد | Antimony trisulfide (stibnite) | commonly_identified | Antimony sulfide (Sb2S3) | chemical | — | `verified_chemical_identity` | — | — | CID [16685273](https://pubchem.ncbi.nlm.nih.gov/compound/16685273) · S3Sb2 |
| `salt` — الملح | Sodium chloride | commonly_identified | Sodium Chloride | chemical | — | `verified_chemical_identity` | — | — | CID [5234](https://pubchem.ncbi.nlm.nih.gov/compound/5234) · ClNa |
| `silver` — الفضة | Silver (Ag) | commonly_identified | Silver | chemical | — | `verified_chemical_identity` | — | — | CID [23954](https://pubchem.ncbi.nlm.nih.gov/compound/23954) · Ag |
| `gold` — الذهب | Gold (Au) | commonly_identified | Gold | chemical | — | `verified_chemical_identity` | — | — | CID [23985](https://pubchem.ncbi.nlm.nih.gov/compound/23985) · Au |
| `lime` — النورة | Calcium hydroxide | commonly_identified | Calcium Hydroxide | chemical | — | `verified_chemical_identity` | — | — | CID [6093208](https://pubchem.ncbi.nlm.nih.gov/compound/6093208) · CaH2O2 |
| `agarwood` — العود | Aquilaria spp. | genus_level | Aquilaria Lam. | GENUS | Thymelaeaceae | `verified_genus` | EXACT / ACCEPTED (98) | [Aquilaria](https://www.inaturalist.org/taxa/184168) (active) | — |
| `frankincense` — اللبان | Boswellia spp. | genus_level | Boswellia Roxb. ex Colebr. | GENUS | Burseraceae | `verified_genus` | EXACT / ACCEPTED (97) | [Boswellia](https://www.inaturalist.org/taxa/184575) (active) | — |
| `fly` — الذباب | Musca domestica | commonly_identified | Musca domestica Linnaeus, 1758 | SPECIES | Muscidae | `verified_accepted` | EXACT / ACCEPTED (99) | [Musca domestica](https://www.inaturalist.org/taxa/120156) (active) | — |
| `dabb` — الضب | Uromastyx spp. | genus_level | Uromastyx Merrem, 1820 | GENUS | Agamidae | `verified_genus` | EXACT / ACCEPTED (98) | [Uromastyx](https://www.inaturalist.org/taxa/31313) (active) | — |
| `camel_animal` — الإبل | Camelus dromedarius | commonly_identified | Camelus dromedarius Linnaeus, 1758 | SPECIES | Camelidae | `verified_accepted` | EXACT / ACCEPTED (100) | [Camelus dromedarius](https://www.inaturalist.org/taxa/81542) (active) | — |
| `sheep` — الغنم | Ovis aries / Capra hircus | genus_level | Ovis aries Linnaeus, 1758 / Capra hircus Linnaeus, 1758 | MULTI | Bovidae / Bovidae | `verified_multi_candidate` | — | — | — |

## ملاحظات وحدود

- `scientific_name_status` في المعجم = درجة ثقة المشروع في أن الاسم العربي التاريخي يدل على هذا النوع؛ أما `verification_status` هنا = هل الاسم اللاتيني/الكيميائي نفسه صحيح ومسجل خارجياً. لا يلزم من صحة الاسم اللاتيني صحة التعيين التاريخي (مثال: «الشبرم» و«الخردل» و«القرع»).
- الاختلافات التصنيفية بين GBIF وiNaturalist (مثل اعتبار GBIF لـ Prunus dulcis مرادفاً لـ Prunus amygdalus أو وسم جنس Euphorbia/Artemisia بـ DOUBTFUL) مسجلة في `notes` لكل عنصر ولا تُخفى.
- الأسماء المستخرجة من الفهرس/المعجم ولم ترد في متن الكتاب (lexicon_only) مشمولة أيضاً في التحقق؛ في القاعدة العامة تظهر فقط العناصر العامة (status != lexicon_only).
- المصادر جميعها مجانية وبلا مفاتيح؛ لا تُستدعى أي خدمة مدفوعة. النتائج قابلة لإعادة التوليد عبر `python scripts/verify_taxonomy.py`.
