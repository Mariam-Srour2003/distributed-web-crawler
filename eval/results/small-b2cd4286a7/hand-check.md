# Hand check of 10 answers

For each answer put an `x` in one box per line:

- **Verdict**: the same scale as the judge, whose verdict is not shown
  here. For a refusal: correct if refusing was right.
- **Period**: are the periods of the prices (per month, per year) as in
  the cited listings? The figure check does not see a changed period.
- **Cited sources**: does the quoted passage hold what the answer cites
  it for?

The passages are the text given to the model, as stored (contact
details removed).

### S01 (Single fact, en)

**Question:** What is the yearly rent and the total area of the warehouse for rent in Fanar?

**Expected:** US$65,000 a year for 2,400 m² (PBM).

**Answer:** The yearly rent is US$65,000 and the total area is 2400 m² [1].

Verdict: [ ] correct   [ ] partly_correct   [ ] wrong

Period: [ ] right   [ ] wrong   [ ] no period in the answer

Cited sources:

- [1] document 2120 (pbm) <https://pbm-leb.com/en/property/7916383> holds it: [ ] yes   [ ] no
  > Warehouse for rent in Fanar US$65,000 / Yearly Property Details Property details: Property Type: Warehouse Property ID: 11025989 Area Size: 2400 m² Areas - 1 Warehouse 1200 m² - 1 Warehouse 1200 m² Fanar

### S07 (Single fact, ar)

**Question:** كم الإيجار الشهري للفيلا المفروشة في اللقلوق للإيجار السنوي وللإيجار الموسمي؟

**Expected:** Yearly lease $1,000 a month (6 months paid in advance); seasonal lease $1,250 a month (Confidence).

**Answer:** الإيجار السنوي للفيلا المفروشة في اللقلوق هو 8400$ [2]. الإيجار الموسمي هو 700$+ 1 شهر عمولة [2].

Verdict: [ ] correct   [ ] partly_correct   [ ] wrong

Period: [ ] right   [ ] wrong   [ ] no period in the answer

Cited sources:

- [2] document 4532 (confidence) <https://confidencerealestate.com/property/51571> holds it: [ ] yes   [ ] no
  > furnished chalet/well-maintained/minutes from ski slopes/Laklouk,JBEIL/اللقلوق/REF#WR142668 Description The complex offers a shared swimming pool, common areas, and 24/7 security. Yearly rent is $8,400. Seasonal rentals are also available. Price: 700$+ 1 month commission Don't hesitate to contact us on [removed] WR142668 شاليه للإيجار في اللقلوق بمساحة 75 م²، مفروش ومجهّز بالكامل، ضمن مجمّع سكني راقٍ ومرتب. يتميّز بإطلالة جبلية مفتوحة ويقع على بُعد دقيقتين فقط من منحدرات التزلّج.

### S02 (Single fact, en)

**Question:** What is the yearly rent of the chalet with a pool in Bqaatouta, and what is its sale price?

**Expected:** 12,000$ a year to rent, 152,000$ cash to buy; 65 m² with 1 bedroom (iSOLD).

**Answer:** The yearly rent of the chalet with a pool in Bqaatouta is $12,000 [1], and its sale price is $152,000 [1].

Verdict: [ ] correct   [ ] partly_correct   [ ] wrong

Period: [ ] right   [ ] wrong   [ ] no period in the answer

Cited sources:

- [1] document 949 (isold) <https://www.isoldrealestate.com/real-estate/property/49921-chalet-for-sale-bqaatouta> holds it: [ ] yes   [ ] no
  > Chalet with a pool for sale in Bqaatouta, Keserwan About this chalet Rental Price : 12000$ Yearly Price : 152000$ Cash Payment Features - Mountain view - Terrace - Pool - Furnished - Storage room - Heating - Security

### M01 (Multi-source, en)

**Question:** Compare the villas for rent in Batroun on PBM and on iSOLD: size, bedrooms and rent.

**Expected:** PBM: 500 m², 5 bedrooms, US$42,000 a year with a 1500$ deposit. iSOLD: 300 m², 3 bedrooms, 400 m² of terraces, 600$ (the listing writes "600$/year (1 year in advance)", surely a monthly price: 600$ per year or per month are both right; the period does not count against the answer).

*Note:* Fixed after Mariam's check: 600$ is accepted either way, and the period is not counted against it.

**Answer:** On iSOLD, a villa for rent in Batroun has a size of 300 m², 3 bedrooms, and a rent of $600/year [1]. On PBM, a villa for rent in Batroun has a size of 500 m², 5 bedrooms, and a rent of US$42,000/year [2].

Verdict: [ ] correct   [ ] partly_correct   [ ] wrong

Period: [ ] right   [ ] wrong   [ ] no period in the answer

Cited sources:

- [1] document 1181 (isold) <https://www.isoldrealestate.com/real-estate/property/44278-villa-for-rent-batroun-town> holds it: [ ] yes   [ ] no
  > Villa with a terrace for rent in Batroun Town, Batroun Key facts: Size: 300 m² Bedrooms: 3 Bathrooms: 3 Parking: 1 Type: Villa About this villa A Semi-Furnished 300 m2 Villa with 400m2 Terraces for rent in Batroun 3 bedrooms 3 bathrooms 1 dining room 1 living room 2 Salon Kitchen 2 Chimneys Solar System (2 boards) 1 parking spot 3 Large Terraces (400 m2) Rental:600$/year(1 year in advance)
- [2] document 1334 (pbm) <https://pbm-leb.com/en/property/85445032> holds it: [ ] yes   [ ] no
  > Villa for rent in Batroun US$42,000 / Yearly Property Details Property details: Property Type: Villa Bedrooms(s): 5 Bathrooms(s): 5 Property ID: 11029162 Area Size: 500 m²

### M02 (Multi-source, ar)

**Question:** ما هي الشقق المعروضة للإيجار في بكفيا، وكم مساحتها وإيجارها؟

**Expected:** Confidence: a duplex of 200 sqm with a 100 sqm terrace, 3 bedrooms, 600$ a month + commission. iSOLD: 125 m², 3 bedrooms, 450$ a month + commission (6 months in advance). PBM: 350 m², 3 bedrooms, US$28,800 a year.

**Answer:** الشقق المعروضة للإيجار في بكفيا هي شقة دوبلكس بمساحة 200 متر مربع وإيجار غير محدد [1]، ومحل تجاري بمساحة 100 متر مربع وإيجار غير محدد [3]، وشقة في بناء حديث بمساحة 90 متر مربع وإيجار 1,500 دولار شهريًا [4]، وvilla بمساحة 400 متر مربع وإيجار غير محدد [5]، وشقة بمساحة 350 متر مربع وإيجار 28,800 دولار سنويًا [6]، وعقار تجاري بمساحة 438 متر مربع وإيجار 36,000 دولار سنويًا [7]، وعقار تجاري بمساحة 250 متر مربع وإيجار على الطلب [8].

Verdict: [ ] correct   [ ] partly_correct   [ ] wrong

Period: [ ] right   [ ] wrong   [ ] no period in the answer

Cited sources:

- [1] document 13235 (confidence) <https://confidencerealestate.com/property/44568> holds it: [ ] yes   [ ] no
  > Duplex, terrace, prime location, metn, bikfaya/بكفيا REF#JJ137823 Description شقة دوبلكس واسعة للإيجار في بكفيا، توفر 200 متر مربع من المساحة الداخلية و100 متر مربع من التراس، وتقع في منطقة هادئة ومريحة. يمتد هذا العقار المشرق والمريح على طابقين، ويضم ثلاث غرف نوم، وحمامين، ومساحات واسعة للجلوس والطعام، بالإضافة إلى توزيع عملي مثالي للعائلات. الشقة مجهزة بنظام تدفئة (شوفاج)، مما يضمن الراحة خلال فصل الشتاء.
- [3] document 13205 (confidence) <https://confidencerealestate.com/property/45103> holds it: [ ] yes   [ ] no
  > Commercial shop for rent 100 sqm in a strategic and accessible location in Bikfaya REF#JJ138313 Description محل تجاري للإيجار في بكفيا، بمساحة إجمالية تبلغ 100 متر مربع، ويقع في موقع استراتيجي يسهل الوصول إليه. يتميز العقار بحمام واحد ومساحة مفتوحة واسعة تناسب مختلف الأنشطة التجارية، بالإضافة إلى ثلاثة مواقف سيارات مريحة تقع مباشرة أمام المحل. وبفضل موقعه الواضح وسهولة الوصول إليه وتوافر مواقف كافية للزبائن والموظفين، يشكل هذا المحل فرصة ممتازة لمختلف الأعمال التجارية أو المكاتب أو الأنشطة الخدمية.
- [4] document 4627 (confidence) <https://confidencerealestate.com/property/51000> holds it: [ ] yes   [ ] no
  > high floor/brand-new building/practical layout/Hamra,BEIRUT/الحمرا /REF#HL142193 Description بيروت - الحمرا / شقة في بناء حديث للإيجار - 90 متراً مربعاً - طابق مرتفع - مصعد يعمل 24/7 - موقف سيارات تحت الأرض تفاصيل ومتطلبات العقار المساحة الإجمالية: 90 متراً مربعاً الغرف: غرفتا نوم (واحدة ماستر) | صالون | مطبخ الحمامات: 2 الموقع: الحمرا - بيروت السعر المطلوب: 1,500 دولار / شهرياً (+ عمولة شهر واحد) المميزات: بناء حديث | طابق مرتفع | مصعد يعمل 24/7 | موقف سيارات تحت الأرض الوصف
- [5] document 2263 (isold) <https://www.isoldrealestate.com/real-estate/property/47418-villa-for-rent-bikfaya> holds it: [ ] yes   [ ] no
  > Villa with a garden for rent in Bikfaya, Metn Key facts: Size: 400 m² Bedrooms: 4 Bathrooms: 6 Parking: 1 Type: Villa About this villa Brand New Decorated &Fully Furnished 400 m2 Triplex Villa with Garden for rent in Bikfaya *Surface: - Livable area: 400m² (3 floors with elevator) - Garden :650 m2 4 bedrooms (2 master) 6 bathrooms Family room Kitchen and kitchenette Maids room with bathroom Covered parking spots
- [6] document 1826 (pbm) <https://pbm-leb.com/en/property/6593467> holds it: [ ] yes   [ ] no
  > Apartment for rent in Bikfayia US$28,800 / Yearly Property Details Property details: Property Type: Apartment Bedrooms(s): 3 Bathrooms(s): 3 Property ID: 11025005 Area Size: 350 m²
- [7] document 1338 (pbm) <https://pbm-leb.com/en/property/85447498> holds it: [ ] yes   [ ] no
  > Business for rent in Bikfayia US$36,000 / Yearly Property Details Property details: Property Type: Business Bathrooms(s): 1 Property ID: 11029163 Area Size: 438 m²
- [8] document 1840 (pbm) <https://pbm-leb.com/en/property/82369243> holds it: [ ] yes   [ ] no
  > Business for rent in Bikfayia Price on request Property Details Property details: Property Type: Business Property ID: 11026706 Area Size: 250 m² Areas - 8 Parkings - 1 Shop Bikfayia

### H01 (Multi-hop, en)

**Question:** Which apartments are for rent near Notre Dame University (NDU), and what are their rents?

**Expected:** Both in Zouk Mosbeh: iSOLD 300 sqm, 3 bedrooms, 750 USD; Confidence 3 bedrooms, 500$ a month (3 months in advance + 1 month deposit + 1 month commission).

**Answer:** (refused: retrieval)

Verdict: [ ] correct   [ ] partly_correct   [ ] wrong

Period: [ ] right   [ ] wrong   [ ] no period in the answer

### H04 (Multi-hop, ar)

**Question:** ما هي الشقق المعروضة للإيجار قرب جامعة الروح القدس (USEK) في الكسليك، وكم إيجارها؟

**Expected:** iSOLD: 160 m², 3 bedrooms, $1,500 a month (long term 1300$). Confidence: 330 sqm furnished, 1,750$ a month + commission.

**Answer:** الشقق المعروضة للإيجار قرب جامعة الروح القدس (USEK) في الكسليك هي شقة مفروشة ومزودة بالكامل بمساحة 330 مترًا مربعًا بسعر 1750 دولارًا شهريًا [4]، وأرض بمساحة 980 مترًا مربعًا بسعر 5000 دولار شهريًا [3]، وأرض بمساحة 1200 مترًا مربعًا بسعر 50000 دولار أمريكي سنويًا [2]، وأرض بمساحة 28 مترًا مربعًا بسعر 450 دولارًا شهريًا [6].

Verdict: [ ] correct   [ ] partly_correct   [ ] wrong

Period: [ ] right   [ ] wrong   [ ] no period in the answer

Cited sources:

- [4] document 4806 (confidence) <https://confidencerealestate.com/property/49729> holds it: [ ] yes   [ ] no
  > RENT/FURNISHED AND EQUIPPED/Walking Distance from USEK/KASLIK,KESEROUAN/كسليك/REF#FS141129 ! Description Spacious 330 SQM Furnished Apartment for Rent in Kaslik | Walking Distance from USEK Apartment’s highlights: 1 Master Bedroom 2 Regular Bedrooms Helper’s Room 4 Bathrooms 2 Salons Dining Room Reception Area Kitchen Storage Room Cave 2 Underground Parkings Rental price: 1,750$/Month + 1 Month of agency commission. For more information, contact us on: [removed] FS141129
- [3] document 13464 (confidence) <https://confidencerealestate.com/property/40203> holds it: [ ] yes   [ ] no
  > prime location, directly on the main road, Kaslik/كسليك REF#KI133716 Description A land in kaslik near usek university , in a very prime location directly on the main kaslik road is for rent with confidence real estate: -980 sqm - direct lon the main road -50/150 zoning PRICE : 5,000$ per month + 1 month commission For more info dm us or contact us on [removed] KI133716 أرض في كسليك بالقرب من جامعة USEK، في موقع مميز جدًا مباشرةً على الطريق الرئيسي في
- [2] document 13674 (confidence) <https://confidencerealestate.com/property/31626> holds it: [ ] yes   [ ] no
  > ‎Land for Rent – Prime Location in Kaslik! REF#BM125936 Description ‎أرض للإيجار - موقع مميز بالقرب من جامعة الروح القدس كسليك! ‎ ‎الموقع: كسليك. ‎ ‎المساحة: 1،200 متر مربع (أرض مستوية وسهلة الوصول إليها عبر الطريق) الإيجار: 50،000 دولار أمريكي سنويًا + عمولة شهرية ‎ ‎مثالية لـ: ‎ ‎ملعب كرة سلة ‎ ‎ساحة طعام ‎ ‎صالة ألعاب رياضية خارجية / مركز لياقة بدنية ‎ ‎مساحة للفعاليات أو السوق ‎ ‎For more information, contact us at: ‎[removed] BM125936 M
- [6] document 1138 (isold) <https://www.isoldrealestate.com/real-estate/property/49662-store-for-rent-kaslik> holds it: [ ] yes   [ ] no
  > Store for rent in Kaslik, Keserwan Key facts: Size: 28 m² Type: Store About this store A 28 m2 store for rent in Kaslik near USEK Features: * Two floors * Water tank with pump * Two hot water tanks * AC * 18,000 BTU Sanyo * Vacuum cleaner * All utilities and supplies are ready * Electricity * Shower * Internet * Generator * Ready for immediate use Rental Price: $450 Monthly

### H02 (Multi-hop, en)

**Question:** Which fully furnished places to live are offered within reach of AUB, and what is the monthly rent?

**Expected:** Confidence: a fully furnished 50 sqm dorm in Bliss, 900$ a month, all expenses included; a 125 sqm fully furnished apartment in Hamra/Bliss with 2 bedrooms, 2100 USD.

**Answer:** Fully furnished places to live near AUB include a 125 SQM apartment in Hamra/Bliss for $1200/month [2], a 120 SQM apartment in Msaytbeh for $1200/month [4], and a 61 sqm studio in Blat for $500/month [7].

Verdict: [ ] correct   [ ] partly_correct   [ ] wrong

Period: [ ] right   [ ] wrong   [ ] no period in the answer

Cited sources:

- [2] document 13669 (confidence) <https://confidencerealestate.com/property/32248> holds it: [ ] yes   [ ] no
  > Hamra/ Bliss Newly Fully Furnished REF#HB126506 Description Hamra/ Bliss Newly Fully Furnished A 125 SQM apartment for rent in Hamra/bliss. A decorated and modern luxurious new apartment for rent next to AUB/IC ready to move on. The apartment is completely furnished from smallest kitchen utensils to wardrobes. You just need to move in with your belongings. Walking distance from AUB. Apartment layout 2 regular bedrooms 2 bathrooms Kitchenette
- [4] document 4940 (confidence) <https://confidencerealestate.com/property/48931> holds it: [ ] yes   [ ] no
  > Fully Furnished/Walking distance from LIU/MSAYTBEH-BEIRUT/مصيطبه/REF#HL140475 Description PRICE: $1200/month + 1 month commission For Rent – Fully Furnished 120 SQM Apartment in Msaytbeh | $1200 / month Located in an excellent spot within walking distance from the Lebanese International University (LIU) in Beirut, this distinct apartment is very suitable for student accommodation, offering a comfortable living space with a balcony, parking, and all essential services included.
- [7] document 10364 (isold) <https://www.isoldrealestate.com/real-estate/property/53689-apartment-for-rent-blat> holds it: [ ] yes   [ ] no
  > Furnished apartment for rent in Blat, Jbeil About this apartment Fully Furnished & Decorated Studio for Rent Near LAU -City: Blat -Floor: GF -Surface area : 61 sqm -Price: 500$/month (cash) - Bedrooms: 1 - Bathrooms: 1 - Living rooms: 1 - Balcony: 2 - Parking spots: 1 - Features : *Mountain View *One Minute From LAU *High-end Finishing *Close To All Amenities *Prime Location *Calm Area *Double Wall *Double Glass *Electric Gate *Fully Furnished *Fully Decorated

### L01 (Listing, en)

**Question:** List PBM's offices for rent on Bechara el Khoury with their sizes and yearly rents.

**Expected:** Eight offices: 60 m² US$7,500; 80 m² US$9,000; 83 m² US$11,400; 72 m² US$6,000; 71 m² US$7,500; 250 m² US$35,000; 100 m² US$9,600; 63 m² US$11,400 (all a year).

*Note:* 617 and 868 are the English and Arabic pages of one listing.

**Answer:** PBM has 4 offices for rent in Bechara el Khoury with sizes and yearly rents: 60 m² for US$7,500/year [1], 83 m² for US$11,400/year [2], 250 m² for US$35,000/year [3], and 80 m² for US$9,000/year [4].

Verdict: [ ] correct   [ ] partly_correct   [ ] wrong

Period: [ ] right   [ ] wrong   [ ] no period in the answer

Cited sources:

- [1] document 617 (pbm) <https://pbm-leb.com/en/property/5105340> holds it: [ ] yes   [ ] no
  > Office for rent in Beirut , Bechara el Khoury US$7,500 / Yearly Property Details Property details: Property Type: Office Property ID: 11007962 Area Size: 60 m² Areas Beirut Bechara el Khoury
- [2] document 1249 (pbm) <https://pbm-leb.com/en/property/5101648> holds it: [ ] yes   [ ] no
  > Office for rent in Beirut , Bechara el Khoury US$11,400 / Yearly Property Details Property details: Property Type: Office Bathrooms(s): 1 Property ID: 11018677 Area Size: 83 m² Areas - 1 Kitchen - 1 Bathroom Beirut Bechara el Khoury
- [3] document 2013 (pbm) <https://pbm-leb.com/en/property/8116534> holds it: [ ] yes   [ ] no
  > Office for rent in Beirut , Bechara el Khoury US$35,000 / Yearly Property Details Property details: Property Type: Office Bathrooms(s): 2 Property ID: 11026256 Area Size: 250 m² Areas - 1 Kitchen - 4 Parkings - 2 Bathrooms - 3 Rooms Beirut Bechara el Khoury
- [4] document 818 (pbm) <https://pbm-leb.com/en/property/5105590> holds it: [ ] yes   [ ] no
  > Office for rent in Beirut , Bechara el Khoury US$9,000 / Yearly Property Details Property details: Property Type: Office Bathrooms(s): 1 Property ID: 11008638 Area Size: 80 m² Areas - 1 Kitchen - 1 Parking - 1 Bathroom - 3 Rooms Beirut Bechara el Khoury

### U01 (Unanswerable, en)

**Question:** What is the rent of a 3-bedroom apartment in Tyre?

**Expected:** Refuse: no listing in Tyre (Sour) on any of the three sites.

**Answer:** (refused: retrieval)

Verdict: [ ] correct   [ ] partly_correct   [ ] wrong

Period: [ ] right   [ ] wrong   [ ] no period in the answer
