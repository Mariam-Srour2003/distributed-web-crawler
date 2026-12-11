# Hand check of 3 answers

For each answer put an `x` in one box per line:

- **Verdict**: the same scale as the judge, whose verdict is not shown
  here. For a refusal: correct if refusing was right.
- **Period**: are the periods of the prices (per month, per year) as in
  the cited listings? The figure check does not see a changed period.
- **Cited sources**: does the quoted passage hold what the answer cites
  it for?

The passages are the text given to the model, as stored (contact
details removed).

### H01 (Multi-hop, en)

**Question:** Which apartments are for rent near Notre Dame University (NDU), and what are their rents?

**Expected:** Both in Zouk Mosbeh: iSOLD 300 sqm, 3 bedrooms, 750 USD; Confidence 3 bedrooms, 500$ a month (3 months in advance + 1 month deposit + 1 month commission).

**Answer:** Two apartments are for rent near Notre Dame University (NDU). The first is an apartment in Zouk Mosbeh, Keserwan, with a rent of 750 USD per month [1]. The second is also in Zouk Mosbeh, Keserwan, with a rent of 500 USD per month [2].

Verdict: [ ] correct   [ ] partly_correct   [ ] wrong

Period: [ ] right   [ ] wrong   [ ] no period in the answer

Cited sources:

- [1] document 2193 (isold) <https://www.isoldrealestate.com/real-estate/property/48510-apartment-for-rent-zouk-mosbeh> holds it: [ ] yes   [ ] no
  > Apartment for rent in Zouk Mosbeh, Keserwan About this apartment _ This apartment nestled in a well maintained building with easy access to the highway , schools , NDU UNIVERSITY , supermarkets , and major amenities , making it ideal for families , university students, or professionals seeking comfort & convenience . • Method of payment : Each 6 months upfront payment + 1000 USD refundable Guarantee + 1 month brokerage fee # LOCATION : Zouk Mosbeh . _ For further info's or to schedule a visit kindly contact the following number
- [2] document 13684 (confidence) <https://confidencerealestate.com/property/29862> holds it: [ ] yes   [ ] no
  > Apartment for Rent – Zouk Mosbeh REF#BM124374 Rooms and area: bedrooms icon: 3 bathroom icon: 3 area icon: 180 Apartment for Rent – Zouk Mosbeh REF#BM124374 Details: Type: Apartment Listed: 04/08/2025 Condition: Ready Payment Type: Cash Ownership: Private Reference: #BM124374 Amenities Description Apartment for Rent – Zouk Mosbeh!! ‎ ‎ This home is located in - Zouk Mosbeh, it consist of: ‎ 3 bedrooms (1 master, 2 regular) ‎3 bathrooms ‎ parking ‎Kitchen ‎Living room ‎Dining room ‎ ‎Additional amenities: ‎Maid room ‎4 Balconies ‎Calm neighborhood ‎2 Minutes away from NDU college ‎ ‎Rent: 500$/month ( 3 months in advance) + 1 month deposit + 1 month commission fee ‎For more information, contact us at: ‎[removed] BM124374 ‎ ‎شقة للإيجار في زوق مصبح ‎ ‎ميزات العقار: ‎ ‎ جاهزة للسكن ‎3 نوم ‎3 حمام ‎صالون ‎غرفة جلوس ‎مطبخ ‎غرفة مائدة ‎غرفة عاملة ‎تبعد دقيقتين عن ال NDU ‎. ‎ ‎الإيجار: 500 دولار أمريكي شهريًا (3 أشهر مقدمًا) + ‎مطلوب وديعة شهر + ‎عمولة شهر ‎ ‎للتواصل: [removed] BM124374 J

### H04 (Multi-hop, ar)

**Question:** ما هي الشقق المعروضة للإيجار قرب جامعة الروح القدس (USEK) في الكسليك، وكم إيجارها؟

**Expected:** iSOLD: 160 m², 3 bedrooms, $1,500 a month (long term 1300$). Confidence: 330 sqm furnished, 1,750$ a month + commission.

**Answer:** الشقق المعروضة للإيجار قرب جامعة الروح القدس (USEK) في الكسليك هي شقة بمساحة 330 متر مربع بسعر 1,750 دولارًا شهريًا [1]، وشقة بمساحة 160 متر مربع بسعر 1,500 دولارًا شهريًا [2].

Verdict: [ ] correct   [ ] partly_correct   [ ] wrong

Period: [ ] right   [ ] wrong   [ ] no period in the answer

Cited sources:

- [1] document 4806 (confidence) <https://confidencerealestate.com/property/49729> holds it: [ ] yes   [ ] no
  > RENT/FURNISHED AND EQUIPPED/Walking Distance from USEK/KASLIK,KESEROUAN/كسليك/REF#FS141129 ! Rooms and area: bedrooms icon: 3 bathroom icon: 4 area icon: 330 RENT/FURNISHED AND EQUIPPED/Walking Distance from USEK/KASLIK,KESEROUAN/كسليك/REF#FS141129 ! Details: Type: Apartment Listed: 29/09/2026 Condition: Ready Payment Type: Cash Furnished: Fully Furnished Reference: #FS141129 Amenities Indoor Parking Storage Room Maid's Room Description Spacious 330 SQM Furnished Apartment for Rent in Kaslik | Walking Distance from USEK Apartment’s highlights: 1 Master Bedroom 2 Regular Bedrooms Helper’s Room 4 Bathrooms 2 Salons Dining Room Reception Area Kitchen Storage Room Cave 2 Underground Parkings Rental price: 1,750$/Month + 1 Month of agency commission. For more information, contact us on: [removed] FS141129 شقة واسعة مفروشة بمساحة 330 متر مربع للإيجار في كسليك | على مسافة قريبة سيرًا من USEK مواصفات الشقة: ? غرفة نوم رئيسية واحدة (Master Bedroom) ? غرفتا نوم عادية ? غرفة للخادمة ? 4 حمامات ? صالونان ? غرفة طعام ? غرفة استقبال ? مطبخ ? غرفة تخزين ? قبو (Cave) ? موقفان للسيارات في الطابق السفلي بدل الإيجار: 1,750$ شهريًا + عمولة مكتب عقاري تعادل إيجار شهر واحد. لمزيد من المعلومات، يرجى التواصل معنا على: [removed] FS141129 R
- [2] document 245 (isold) <https://www.isoldrealestate.com/real-estate/property/53367-apartment-for-rent-kaslik> holds it: [ ] yes   [ ] no
  > Apartment for rent in Kaslik, Keserwan Key facts: Size: 160 m² Bedrooms: 3 Bathrooms: 4 Parking: 2 Type: Apartment About this apartment APARTMENT FOR RENT | KASLIK – NEAR USEK 🔥 Modern apartment in a brand-new building, ideally located in Kaslik, near USEK University. ✨ Property Details * 160 m² * Middle floor * 3 bedrooms * 4 bathrooms * Living room + dining room * Fully equipped kitchen * Brand-new building * 2 parking space 💰 Rent: $1,500/month 📌 Rental Terms * 6 months in advance * 1 month security deposit Long Term Rent: 1300$

### H02 (Multi-hop, en)

**Question:** Which fully furnished places to live are offered within reach of AUB, and what is the monthly rent?

**Expected:** Confidence: a fully furnished 50 sqm dorm in Bliss, 900$ a month, all expenses included; a 125 sqm fully furnished apartment in Hamra/Bliss with 2 bedrooms, 2100 USD.

**Answer:** Fully furnished places to live near AUB include a 50 m² apartment in Hamra, Beirut, with a monthly rent of 900 USD [1], a 125 m² apartment in Hamra, Beirut, with a monthly rent of 2,100 USD [3], and a 160 m² apartment in Manara, Beirut, with a monthly rent of 2,000 USD [4].

Verdict: [ ] correct   [ ] partly_correct   [ ] wrong

Period: [ ] right   [ ] wrong   [ ] no period in the answer

Cited sources:

- [1] document 4353 (confidence) <https://confidencerealestate.com/property/52549> holds it: [ ] yes   [ ] no
  > fully furnished dorm / fully equipped/easy access to AUB/Bliss,beirut/بليس /REF#TD143539 Description Ideally located in the heart of Beirut – Bliss, just minutes away from AUB and AUB Medical Center, this fully furnished 50 sqm dorm offers comfortable and convenient living. The property consists of 1 bedroom, 1 bathroom, and a fully equipped living space, making it an ideal choice for AUB students, university staff, or AUBMC employees. All expenses are included in the rent, offering a hassle-free living experience in one of Beirut’s most sought-after student areas. This dorm consists of: 1 Bedroom 1 Bathroom 1 Living area 1 Kitchen Elevator Full amenities included Fully furnished apartment Several options available Price: 900$ per month + 1 month of commission FOR MORE INFORMATION DON'T HESITATE TO CONTACT US ON: [removed] TD143539 يقع هذا السكن الطلابي في موقع استراتيجي في قلب منطقة بليس – بيروت، على بُعد دقائق من الجامعة الأميركية في بيروت (AUB) والمركز الطبي للجامعة الأميركية (AUBMC). يمتد على مساحة 50 مترًا مربعًا، ويتألف من غرفة نوم واحدة وحمام، وهو مفروش بالكامل ومجهّز لتوفير إقامة مريحة وعملية. يشمل الإيجار جميع المصاريف، مما يجعله خيارًا مثاليًا لطلاب الجامعة الأميركية، والموظفين، والعاملين في المركز الطبي (AUBMC)، ويوفّر لهم تجربة سكن مريحة وخالية من أي أعباء إضافية
- [3] document 13669 (confidence) <https://confidencerealestate.com/property/32248> holds it: [ ] yes   [ ] no
  > Hamra/ Bliss Newly Fully Furnished REF#HB126506 Description Hamra/ Bliss Newly Fully Furnished A 125 SQM apartment for rent in Hamra/bliss. A decorated and modern luxurious new apartment for rent next to AUB/IC ready to move on. The apartment is completely furnished from smallest kitchen utensils to wardrobes. You just need to move in with your belongings. Walking distance from AUB. Apartment layout 2 regular bedrooms 2 bathrooms Kitchenette Big living area More features A/C installation system 2 parking spots Generator 24/7 2 elevators Price: 2,100$ + 1 month brokerage fees For more info do not hesitate to contact us [removed] HB126506 الحمرا/بليس مفروشة بالكامل شقة للإيجار في الحمرا/بليس، بمساحة 125 مترًا مربعًا. شقة جديدة فاخرة بديكور عصري، للإيجار بجوار الجامعة الأمريكية في بيروت/المعهد الدولي، جاهزة للسكن. الشقة مفروشة بالكامل، من أصغر أدوات المطبخ إلى خزائن الملابس. ما عليك سوى الانتقال إليها مع أغراضك. على بُعد خطوات من الجامعة الأمريكية في بيروت. تصميم الشقة غرفتا نوم عاديتان حمامان مطبخ صغير مساحة معيشة واسعة ميزات إضافية نظام تكييف موقفان للسيارات السعر: 2100 دولار أمريكي + رسوم وساطة شهرية للمزيد من المعلومات، تواصل معنا [removed] HB126506 m
- [4] document 5004 (confidence) <https://confidencerealestate.com/property/48416> holds it: [ ] yes   [ ] no
  > Partial Sea View/Brand New Building/Beirut/Manara-المنارة/REF#WS140030 Description - غرفة خادمة - شرفة صغيرة - إطلالة جزئية على البحر - موقف سيارة واحد الموقع - قريبة من الجامعة الأميركية في بيروت (AUB) - قريبة من مدرسة الـ ACS — American Community School - على مسافة Walking Distance من الكورنيش البحري - موقع مميز مع سهولة الوصول إلى الجامعات والمدارس وكافة الخدمات والمرافق المحيطة مواصفات البناء - بناية جديدة بالكامل - مصعد يعمل 24/7 - مولد كهرباء للبناية - مساحات مشتركة حديثة ومحافظة عليها بشكل ممتاز فرصة مميزة لاستئجار شقة جديدة بالكامل في المنارة، تجمع بين التقسيم العملي، الموقع الممتاز، موقف السيارة، والإطلالة الجزئية على البحر. الإيجار: 2,000$ شهرياً + عمولة شهر واحد للمزيد من المعلومات أو لحجز موعد للمعاينة، لا تترددوا في التواصل [removed] WS140030 A
