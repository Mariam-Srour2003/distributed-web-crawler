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

**Answer:** The yearly rent is US$65,000 [1], and the total area is 2400 m² [1].

Verdict: [ ] correct   [ ] partly_correct   [ ] wrong

Period: [ ] right   [ ] wrong   [ ] no period in the answer

Cited sources:

- [1] document 2120 (pbm) <https://pbm-leb.com/en/property/7916383> holds it: [ ] yes   [ ] no
  > Warehouse for rent in Fanar US$65,000 / Yearly Property Details Property details: Property Type: Warehouse Property ID: 11025989 Area Size: 2400 m² Areas - 1 Warehouse 1200 m² - 1 Warehouse 1200 m² Fanar Proximities Services

### S07 (Single fact, ar)

**Question:** كم الإيجار الشهري للفيلا المفروشة في اللقلوق للإيجار السنوي وللإيجار الموسمي؟

**Expected:** Yearly lease $1,000 a month (6 months paid in advance); seasonal lease $1,250 a month (Confidence).

**Answer:** الإيجار الشهري للفيلا المفروشة في اللقلوق هو 1,000$ للإيجار السنوي [1]. الإيجار الموسمي هو 1,250$ شهريًا [1].

Verdict: [ ] correct   [ ] partly_correct   [ ] wrong

Period: [ ] right   [ ] wrong   [ ] no period in the answer

Cited sources:

- [1] document 4702 (confidence) <https://confidencerealestate.com/property/50350> holds it: [ ] yes   [ ] no
  > YEARLY OR SEASONAL RENTAL/FULLY FURNISHED VILLA/LAQLOUQ,JBEIL/اللقلوق /REF#WR141646 ! Description ** فيلا فاخرة للإيجار السنوي أو الموسمي في اللقلوق | إطلالة بانورامية لا تُحجب** استمتع بالرقي والراحة في قلب طبيعة اللقلوق! فيلا مفروشة ومجهزة بالكامل متاحة للإيجار السنوي أو الموسمي (موسم التزلج / الموسم الصيفي). ** المواصفات والتوزيع الداخلي:** المساحة: 210 م² مبني + 120 م² حديقة خاصة غرف النوم: 3 غرف نوم (منها غرفة ماستر رئيسية + غرفتان إضافيتان) المساحات المعيشية: صالون واسع + غرفة تلفزيون مميزة مع مدفأة (Fireplace/شومينيه) الخدمات: مطبخ مجهز بالكامل + غرفة تخزين (Storage) الموقع والإطلالة: موقع كاشف بالكامل مع إطلالة جبلية ساحرة وتصميم خلاب الكهرباء: نظام طاقة شمسية متكامل + مولد كهربائي (كهرباء 24/7 ?? شروط الإيجار والدفع: الإيجار السنوي: 1,000$ شهرياً (دفعة كل 6 أشهر مسبقاً) الإيجار الموسمي: 1,250$ شهرياً (دفع كامل قيمة الموسم مسبقاً السعر:$ 1000 عمولة شهر واحد لا تترددوا في الاتصال بنا على [removed] WR141646 R

### S02 (Single fact, en)

**Question:** What is the yearly rent of the chalet with a pool in Bqaatouta, and what is its sale price?

**Expected:** 12,000$ a year to rent, 152,000$ cash to buy; 65 m² with 1 bedroom (iSOLD).

**Answer:** The yearly rent of the chalet with a pool in Bqaatouta is 12000 USD [1]. Its sale price is 152000 USD [1].

Verdict: [ ] correct   [ ] partly_correct   [ ] wrong

Period: [ ] right   [ ] wrong   [ ] no period in the answer

Cited sources:

- [1] document 949 (isold) <https://www.isoldrealestate.com/real-estate/property/49921-chalet-for-sale-bqaatouta> holds it: [ ] yes   [ ] no
  > Chalet with a pool for sale in Bqaatouta, Keserwan Key facts: Size: 65 m² Bedrooms: 1 Bathrooms: 1 Type: Chalet About this chalet A decorated furnished 65 m2 Chalet with a terrace and pool having an open mountain view for sale/rent in Baatouta Ground Floor 1 bedroom 1 bathroom 1 living room 1 Kitchen 20 m2 terrace Features: * Prime Location * Fully Furnished * Pool * Heating system * Storage room * Security Rental Price : 12000$ Yearly Price : 152000$ Cash Payment

### M01 (Multi-source, en)

**Question:** Compare the villas for rent in Batroun on PBM and on iSOLD: size, bedrooms and rent.

**Expected:** PBM: 500 m², 5 bedrooms, US$42,000 a year with a 1500$ deposit. iSOLD: 300 m², 3 bedrooms, 400 m² of terraces, 600$ (the listing writes "600$/year (1 year in advance)", surely a monthly price: 600$ per year or per month are both right; the period does not count against the answer).

*Note:* Fixed after Mariam's check: 600$ is accepted either way, and the period is not counted against it.

**Answer:** The villa on iSOLD is 300 m² with 3 bedrooms and rents for 600 USD per month [1]. The villa on PBM is 500 m² with 5 bedrooms and rents for 3,500 USD per month [2].

Verdict: [ ] correct   [ ] partly_correct   [ ] wrong

Period: [ ] right   [ ] wrong   [ ] no period in the answer

Cited sources:

- [1] document 1181 (isold) <https://www.isoldrealestate.com/real-estate/property/44278-villa-for-rent-batroun-town> holds it: [ ] yes   [ ] no
  > Villa with a terrace for rent in Batroun Town, Batroun Key facts: Size: 300 m² Bedrooms: 3 Bathrooms: 3 Parking: 1 Type: Villa About this villa A Semi-Furnished 300 m2 Villa with 400m2 Terraces for rent in Batroun 3 bedrooms 3 bathrooms 1 dining room 1 living room 2 Salon Kitchen 2 Chimneys Solar System (2 boards) 1 parking spot 3 Large Terraces (400 m2) Rental:600$/year(1 year in advance) Features - Terrace - Parking Location
- [2] document 1334 (pbm) <https://pbm-leb.com/en/property/85445032> holds it: [ ] yes   [ ] no
  > Villa for rent in Batroun US$42,000 / Yearly Property Details Property details: Property Type: Villa Bedrooms(s): 5 Bathrooms(s): 5 Property ID: 11029162 Area Size: 500 m² Areas - 1 Living-room - 1 Reception room - 3 Principal bedrooms - 2 Bedrooms - 5 Bathrooms - 1 Terrace - 1 Balcony - 5 Parkings Batroun Proximities Services - Air-conditioning - Engine generator - Swimming pool 1500$ deposit Land : 1500 m2

### M02 (Multi-source, ar)

**Question:** ما هي الشقق المعروضة للإيجار في بكفيا، وكم مساحتها وإيجارها؟

**Expected:** Confidence: a duplex of 200 sqm with a 100 sqm terrace, 3 bedrooms, 600$ a month + commission. iSOLD: 125 m², 3 bedrooms, 450$ a month + commission (6 months in advance). PBM: 350 m², 3 bedrooms, US$28,800 a year.

**Answer:** الشقق المعروضة للإيجار في بكفيا هي شقة دوبلكس بمساحة 300 م² وإيجار 600$ شهريًا [1]، وشقة أخرى بمساحة 350 م² وإيجار 2,400$ شهريًا [2]، وشقة ثالثة بمساحة 125 م² وإيجار 450$ شهريًا [3].

Verdict: [ ] correct   [ ] partly_correct   [ ] wrong

Period: [ ] right   [ ] wrong   [ ] no period in the answer

Cited sources:

- [1] document 13235 (confidence) <https://confidencerealestate.com/property/44568> holds it: [ ] yes   [ ] no
  > Duplex, terrace, prime location, metn, bikfaya/بكفيا REF#JJ137823 Description Spacious duplex apartment for rent in Bikfaya, offering 200 sqm of living space and a 100 sqm terrace in a quiet and peaceful area. This bright and comfortable property is spread over two levels and features three bedrooms, two bathrooms, generous living and dining areas, and a practical layout ideal for families. The apartment is equipped with a heating system, ensuring comfort throughout the colder seasons. Enjoy the calm surroundings, outdoor space, privacy, and easy access to nearby amenities, making it a perfect choice for year-round living. Price 600$ + 1 month commission For more information or to schedule a viewing, contact Confidence Real Estate. [removed] JJ137823 شقة دوبلكس واسعة للإيجار في بكفيا، توفر 200 متر مربع من المساحة الداخلية و100 متر مربع من التراس، وتقع في منطقة هادئة ومريحة. يمتد هذا العقار المشرق والمريح على طابقين، ويضم ثلاث غرف نوم، وحمامين، ومساحات واسعة للجلوس والطعام، بالإضافة إلى توزيع عملي مثالي للعائلات. الشقة مجهزة بنظام تدفئة (شوفاج)، مما يضمن الراحة خلال فصل الشتاء. استمتع بالأجواء الهادئة، والمساحة الخارجية الواسعة، والخصوصية، وسهولة الوصول إلى مختلف الخدمات والمرافق القريبة، مما يجعلها خياراً مثالياً للسكن على مدار العام.
- [2] document 1826 (pbm) <https://pbm-leb.com/en/property/6593467> holds it: [ ] yes   [ ] no
  > Apartment for rent in Bikfayia US$28,800 / Yearly Property Details Property details: Property Type: Apartment Bedrooms(s): 3 Bathrooms(s): 3 Property ID: 11025005 Area Size: 350 m² Areas - 1 Living room/dining area - 1 Dining room - 1 Kitchen - 2 Bedrooms - 1 Principal bedroom - 3 Bathrooms - 1 Maid's room - 1 Parking Bikfayia Proximities Services - Air-conditioning
- [3] document 880 (isold) <https://www.isoldrealestate.com/real-estate/property/36651-apartment-for-rent-bikfaya> holds it: [ ] yes   [ ] no
  > Apartment with a terrace for rent in Bikfaya, Metn Key facts: Size: 125 m² Bedrooms: 3 Bathrooms: 3 Parking: 1 Type: Apartment About this apartment A 125 m2 apartment with a terrace for rent in Bikfaya ( Bhorsaf ) 3 bedrooms 3 bathrooms 1 dining room 1 living room 1 covered parking spot 25 m2 terrace Equipped with a heating system Storage room, Electronic Shutters, Interphone Price for monthly rent : 450$ + commission ( 6 months advance ) Features - Terrace - Parking - Storage room - Heating

### H01 (Multi-hop, en)

**Question:** Which apartments are for rent near Notre Dame University (NDU), and what are their rents?

**Expected:** Both in Zouk Mosbeh: iSOLD 300 sqm, 3 bedrooms, 750 USD; Confidence 3 bedrooms, 500$ a month (3 months in advance + 1 month deposit + 1 month commission).

**Answer:** There are two apartments for rent near Notre Dame University (NDU). One is an apartment in Zouk Mosbeh, Keserwan with a rent of 750 USD per month [1]. The other is an apartment in Zouk Mosbeh, Keserwan with a rent of 500 USD per month [2].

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

**Answer:** الشقق المعروضة للإيجار قرب جامعة الروح القدس (USEK) في الكسليك هي شقة بمساحة 330 متر مربع بسعر إيجار 1,750 دولارًا شهريًا [1]، وشقة أخرى بمساحة 160 متر مربع بسعر إيجار 1,500 دولارًا شهريًا [2].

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

**Answer:** Fully furnished places to live near AUB include a 50 m² apartment in Hamra, Beirut, with a monthly rent of 900 USD [1], and a 125 m² apartment in Hamra, Beirut, with a monthly rent of 2,100 USD [2].

Verdict: [ ] correct   [ ] partly_correct   [ ] wrong

Period: [ ] right   [ ] wrong   [ ] no period in the answer

Cited sources:

- [1] document 4353 (confidence) <https://confidencerealestate.com/property/52549> holds it: [ ] yes   [ ] no
  > fully furnished dorm / fully equipped/easy access to AUB/Bliss,beirut/بليس /REF#TD143539 Description Ideally located in the heart of Beirut – Bliss, just minutes away from AUB and AUB Medical Center, this fully furnished 50 sqm dorm offers comfortable and convenient living. The property consists of 1 bedroom, 1 bathroom, and a fully equipped living space, making it an ideal choice for AUB students, university staff, or AUBMC employees. All expenses are included in the rent, offering a hassle-free living experience in one of Beirut’s most sought-after student areas. This dorm consists of: 1 Bedroom 1 Bathroom 1 Living area 1 Kitchen Elevator Full amenities included Fully furnished apartment Several options available Price: 900$ per month + 1 month of commission FOR MORE INFORMATION DON'T HESITATE TO CONTACT US ON: [removed] TD143539 يقع هذا السكن الطلابي في موقع استراتيجي في قلب منطقة بليس – بيروت، على بُعد دقائق من الجامعة الأميركية في بيروت (AUB) والمركز الطبي للجامعة الأميركية (AUBMC). يمتد على مساحة 50 مترًا مربعًا، ويتألف من غرفة نوم واحدة وحمام، وهو مفروش بالكامل ومجهّز لتوفير إقامة مريحة وعملية. يشمل الإيجار جميع المصاريف، مما يجعله خيارًا مثاليًا لطلاب الجامعة الأميركية، والموظفين، والعاملين في المركز الطبي (AUBMC)، ويوفّر لهم تجربة سكن مريحة وخالية من أي أعباء إضافية
- [2] document 13669 (confidence) <https://confidencerealestate.com/property/32248> holds it: [ ] yes   [ ] no
  > Hamra/ Bliss Newly Fully Furnished REF#HB126506 Description Hamra/ Bliss Newly Fully Furnished A 125 SQM apartment for rent in Hamra/bliss. A decorated and modern luxurious new apartment for rent next to AUB/IC ready to move on. The apartment is completely furnished from smallest kitchen utensils to wardrobes. You just need to move in with your belongings. Walking distance from AUB. Apartment layout 2 regular bedrooms 2 bathrooms Kitchenette Big living area More features A/C installation system 2 parking spots Generator 24/7 2 elevators Price: 2,100$ + 1 month brokerage fees For more info do not hesitate to contact us [removed] HB126506 الحمرا/بليس مفروشة بالكامل شقة للإيجار في الحمرا/بليس، بمساحة 125 مترًا مربعًا. شقة جديدة فاخرة بديكور عصري، للإيجار بجوار الجامعة الأمريكية في بيروت/المعهد الدولي، جاهزة للسكن. الشقة مفروشة بالكامل، من أصغر أدوات المطبخ إلى خزائن الملابس. ما عليك سوى الانتقال إليها مع أغراضك. على بُعد خطوات من الجامعة الأمريكية في بيروت. تصميم الشقة غرفتا نوم عاديتان حمامان مطبخ صغير مساحة معيشة واسعة ميزات إضافية نظام تكييف موقفان للسيارات السعر: 2100 دولار أمريكي + رسوم وساطة شهرية للمزيد من المعلومات، تواصل معنا [removed] HB126506 m

### L01 (Listing, en)

**Question:** List PBM's offices for rent on Bechara el Khoury with their sizes and yearly rents.

**Expected:** Eight offices: 60 m² US$7,500; 80 m² US$9,000; 83 m² US$11,400; 72 m² US$6,000; 71 m² US$7,500; 250 m² US$35,000; 100 m² US$9,600; 63 m² US$11,400 (all a year).

*Note:* 617 and 868 are the English and Arabic pages of one listing.

**Answer:** There are 6 offices for rent in Bechara el Khoury, Beirut, with sizes and yearly rents as follows: 60 m² for US$7,500/year [1], 80 m² for US$9,000/year [2], 250 m² for US$35,000/year [3], 71 m² for US$7,500/year [4], 83 m² for US$11,400/year [5], and 72 m² for US$6,000/year [6].

Verdict: [ ] correct   [ ] partly_correct   [ ] wrong

Period: [ ] right   [ ] wrong   [ ] no period in the answer

Cited sources:

- [1] document 617 (pbm) <https://pbm-leb.com/en/property/5105340> holds it: [ ] yes   [ ] no
  > Office for rent in Beirut , Bechara el Khoury US$7,500 / Yearly Property Details Property details: Property Type: Office Property ID: 11007962 Area Size: 60 m² Areas Beirut Bechara el Khoury Proximities Services
- [2] document 818 (pbm) <https://pbm-leb.com/en/property/5105590> holds it: [ ] yes   [ ] no
  > Office for rent in Beirut , Bechara el Khoury US$9,000 / Yearly Property Details Property details: Property Type: Office Bathrooms(s): 1 Property ID: 11008638 Area Size: 80 m² Areas - 1 Kitchen - 1 Parking - 1 Bathroom - 3 Rooms Beirut Bechara el Khoury Proximities Services Electricity : 8 am-5 pm
- [3] document 2013 (pbm) <https://pbm-leb.com/en/property/8116534> holds it: [ ] yes   [ ] no
  > Office for rent in Beirut , Bechara el Khoury US$35,000 / Yearly Property Details Property details: Property Type: Office Bathrooms(s): 2 Property ID: 11026256 Area Size: 250 m² Areas - 1 Kitchen - 4 Parkings - 2 Bathrooms - 3 Rooms Beirut Bechara el Khoury Proximities Services - Air-conditioning Electricity : 8 am-5 pm
- [4] document 1997 (pbm) <https://pbm-leb.com/en/property/7410750> holds it: [ ] yes   [ ] no
  > Office for rent in Beirut , Bechara el Khoury US$7,500 / Yearly Property Details Property details: Property Type: Office Bathrooms(s): 1 Property ID: 11025634 Area Size: 71 m² Areas - 2 Rooms - 1 Bathroom - 2 Parkings Beirut Bechara el Khoury Proximities Services Generator Coverage Hours :from 8:00 am to 5:00 PM (diesel charges not included)
- [5] document 1249 (pbm) <https://pbm-leb.com/en/property/5101648> holds it: [ ] yes   [ ] no
  > Office for rent in Beirut , Bechara el Khoury US$11,400 / Yearly Property Details Property details: Property Type: Office Bathrooms(s): 1 Property ID: 11018677 Area Size: 83 m² Areas - 1 Kitchen - 1 Bathroom Beirut Bechara el Khoury Proximities Services - Lift - Engine generator Building fees: 200 $ (generator fees included) Generator Coverage Hours: 8 Hours
- [6] document 1992 (pbm) <https://pbm-leb.com/en/property/7410803> holds it: [ ] yes   [ ] no
  > Office for rent in Beirut , Bechara el Khoury US$6,000 / Yearly Property Details Property details: Property Type: Office Property ID: 11025635 Area Size: 72 m² Areas - 2 Rooms - 1 Kitchen - 2 Parkings Beirut Bechara el Khoury Proximities Services - Engine generator Generator Coverage Hours :from 8 am to 5 pm (diesel charges not included)

### U01 (Unanswerable, en)

**Question:** What is the rent of a 3-bedroom apartment in Tyre?

**Expected:** Refuse: no listing in Tyre (Sour) on any of the three sites.

**Answer:** (refused: graph)

Verdict: [ ] correct   [ ] partly_correct   [ ] wrong

Period: [ ] right   [ ] wrong   [ ] no period in the answer
